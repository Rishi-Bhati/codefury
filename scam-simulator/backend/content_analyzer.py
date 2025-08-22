import google.generativeai as genai
import requests
import base64
import json
import asyncio
from typing import Dict, Any, Optional
from PIL import Image
import io
import re
from urllib.parse import urlparse

class ContentAuthenticityAnalyzer:
    def __init__(self, api_key: str):
        """Initialize the Content Authenticity Analyzer with Gemini API"""
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Define analysis prompts
        self.text_analysis_prompt = """
        Analyze the following content for signs of misinformation, scams, or deceptive practices.
        Consider the following factors:
        1. Sensational or emotionally manipulative language
        2. Logical fallacies or misleading claims
        3. Grammar and spelling errors typical of scams
        4. Urgency tactics or pressure techniques
        5. Requests for personal information or money
        6. Unrealistic promises or claims
        7. Impersonation attempts
        8. Phishing indicators
        
        Content to analyze:
        {content}
        
        Provide a detailed analysis in JSON format with:
        - authenticity_score (0-100, where 100 is completely authentic)
        - risk_indicators (list of specific red flags found)
        - content_type (article, email, sms, social_media, etc.)
        - manipulation_techniques (list of techniques detected)
        - recommendations (list of safety recommendations)
        - summary (brief explanation of the analysis)
        """
        
        self.image_analysis_prompt = """
        Analyze this image for signs of manipulation, deepfakes, or misleading content.
        Consider:
        1. Visual inconsistencies or artifacts
        2. Unnatural lighting or shadows
        3. Facial or body distortions
        4. Background anomalies
        5. Signs of digital editing or AI generation
        6. Contextual inconsistencies
        
        Provide analysis in JSON format with:
        - authenticity_score (0-100, where 100 is completely authentic)
        - manipulation_indicators (list of detected issues)
        - deepfake_probability (low, medium, high)
        - visual_anomalies (list of specific anomalies)
        - confidence_level (low, medium, high)
        - summary (brief explanation)
        """

    async def analyze_text(self, text: str) -> Dict[str, Any]:
        """Analyze text content for authenticity"""
        try:
            prompt = self.text_analysis_prompt.format(content=text)
            response = self.model.generate_content(prompt)
            
            # Parse the response
            result = self._parse_gemini_response(response.text)
            
            # Add additional analysis
            result['text_length'] = len(text)
            result['contains_urls'] = bool(re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text))
            result['contains_email'] = bool(re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text))
            result['contains_phone'] = bool(re.findall(r'[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}', text))
            
            # Check for common scam keywords
            scam_keywords = ['urgent', 'act now', 'limited time', 'congratulations', 'winner', 
                           'claim', 'verify account', 'suspended', 'click here', 'free', 
                           'guarantee', 'no risk', 'bitcoin', 'cryptocurrency', 'investment opportunity']
            
            keyword_count = sum(1 for keyword in scam_keywords if keyword.lower() in text.lower())
            if keyword_count > 3:
                result['risk_indicators'] = result.get('risk_indicators', [])
                result['risk_indicators'].append(f"High concentration of scam keywords ({keyword_count} found)")
            
            return result
            
        except Exception as e:
            return {
                'error': str(e),
                'authenticity_score': 0,
                'risk_indicators': ['Analysis failed'],
                'summary': f'Error during text analysis: {str(e)}'
            }

    async def analyze_image(self, image_data: bytes) -> Dict[str, Any]:
        """Analyze image for deepfakes and manipulation"""
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_data))
            
            # Generate content with image
            response = self.model.generate_content([self.image_analysis_prompt, image])
            
            # Parse the response
            result = self._parse_gemini_response(response.text)
            
            # Add image metadata
            result['image_metadata'] = {
                'format': image.format,
                'size': image.size,
                'mode': image.mode
            }
            
            # Check for EXIF data manipulation
            exif_data = image.getexif() if hasattr(image, 'getexif') else None
            if exif_data:
                result['has_exif'] = True
                # Check for suspicious EXIF patterns
                if self._check_suspicious_exif(exif_data):
                    result['manipulation_indicators'] = result.get('manipulation_indicators', [])
                    result['manipulation_indicators'].append('Suspicious EXIF data patterns detected')
            else:
                result['has_exif'] = False
            
            return result
            
        except Exception as e:
            return {
                'error': str(e),
                'authenticity_score': 0,
                'manipulation_indicators': ['Analysis failed'],
                'summary': f'Error during image analysis: {str(e)}'
            }

    async def analyze_url(self, url: str) -> Dict[str, Any]:
        """Analyze URL and its content"""
        try:
            # Basic URL analysis
            url_analysis = {
                'url': url,
                'risk_score': 0,
                'warnings': [],
                'ssl_info': {'valid': url.startswith('https://')},
                'domain_age': None
            }
            
            # Check for suspicious patterns
            suspicious_patterns = [
                ('bit.ly', 'URL shortener detected'),
                ('tinyurl', 'URL shortener detected'),
                ('goo.gl', 'URL shortener detected'),
                ('@', 'URL contains @ symbol (potential phishing)'),
            ]
            
            for pattern, warning in suspicious_patterns:
                if pattern in url.lower():
                    url_analysis['warnings'].append(warning)
                    url_analysis['risk_score'] += 30
            
            if not url.startswith('https://'):
                url_analysis['warnings'].append('Not using HTTPS')
                url_analysis['risk_score'] += 20
            
            # Check for homograph attacks
            if any(char in url for char in ['а', 'е', 'о', 'р', 'с', 'у', 'х']):  # Cyrillic
                url_analysis['warnings'].append('Possible homograph attack')
                url_analysis['risk_score'] += 40
            
            # Determine risk level
            if url_analysis['risk_score'] >= 70:
                url_analysis['risk_level'] = 'High'
            elif url_analysis['risk_score'] >= 40:
                url_analysis['risk_level'] = 'Medium'
            else:
                url_analysis['risk_level'] = 'Low'
            
            # Try to fetch the content
            content_analysis = {}
            try:
                response = requests.get(url, timeout=10, headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                })
                
                if response.status_code == 200:
                    # Analyze the text content
                    if 'text' in response.headers.get('Content-Type', ''):
                        content_analysis = await self.analyze_text(response.text[:10000])  # Limit to 10k chars
                    
                    # Check for common phishing patterns in HTML
                    if 'html' in response.headers.get('Content-Type', ''):
                        phishing_indicators = self._check_phishing_patterns(response.text)
                        if phishing_indicators:
                            content_analysis['phishing_indicators'] = phishing_indicators
                
            except Exception as e:
                content_analysis['fetch_error'] = str(e)
            
            # Combine analyses
            combined_result = {
                'url': url,
                'link_analysis': url_analysis,
                'content_analysis': content_analysis,
                'overall_authenticity_score': self._calculate_combined_score(url_analysis, content_analysis),
                'risk_level': url_analysis.get('risk_level', 'Unknown'),
                'recommendations': self._generate_recommendations(url_analysis, content_analysis)
            }
            
            return combined_result
            
        except Exception as e:
            return {
                'error': str(e),
                'url': url,
                'overall_authenticity_score': 0,
                'risk_level': 'High',
                'recommendations': ['Unable to analyze URL. Exercise extreme caution.']
            }

    async def analyze_combined(self, text: Optional[str] = None, 
                              image_data: Optional[bytes] = None,
                              url: Optional[str] = None) -> Dict[str, Any]:
        """Perform combined analysis on multiple content types"""
        results = {
            'analyses': {},
            'overall_authenticity_score': 100,
            'combined_risk_indicators': [],
            'final_verdict': '',
            'confidence_level': 'high'
        }
        
        scores = []
        
        # Analyze each component
        if text:
            text_result = await self.analyze_text(text)
            results['analyses']['text'] = text_result
            scores.append(text_result.get('authenticity_score', 50))
            results['combined_risk_indicators'].extend(text_result.get('risk_indicators', []))
        
        if image_data:
            image_result = await self.analyze_image(image_data)
            results['analyses']['image'] = image_result
            scores.append(image_result.get('authenticity_score', 50))
            results['combined_risk_indicators'].extend(image_result.get('manipulation_indicators', []))
        
        if url:
            url_result = await self.analyze_url(url)
            results['analyses']['url'] = url_result
            scores.append(url_result.get('overall_authenticity_score', 50))
            if url_result.get('link_analysis', {}).get('warnings'):
                results['combined_risk_indicators'].extend(url_result['link_analysis']['warnings'])
        
        # Calculate overall score
        if scores:
            results['overall_authenticity_score'] = sum(scores) / len(scores)
        
        # Determine final verdict
        if results['overall_authenticity_score'] >= 80:
            results['final_verdict'] = 'Likely Authentic'
            results['verdict_color'] = 'green'
        elif results['overall_authenticity_score'] >= 60:
            results['final_verdict'] = 'Questionable - Verify Independently'
            results['verdict_color'] = 'yellow'
        elif results['overall_authenticity_score'] >= 40:
            results['final_verdict'] = 'Suspicious - High Risk'
            results['verdict_color'] = 'orange'
        else:
            results['final_verdict'] = 'Likely Fraudulent/Manipulated'
            results['verdict_color'] = 'red'
        
        # Adjust confidence based on available data
        data_points = sum([1 for x in [text, image_data, url] if x])
        if data_points == 1:
            results['confidence_level'] = 'medium'
        elif data_points == 2:
            results['confidence_level'] = 'high'
        else:
            results['confidence_level'] = 'very high'
        
        return results

    def _parse_gemini_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's response, handling both JSON and text formats"""
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            
            # If no JSON found, parse the text response
            result = {
                'authenticity_score': 50,  # Default score
                'risk_indicators': [],
                'summary': response_text
            }
            
            # Try to extract score from text
            score_match = re.search(r'(?:authenticity[_ ]score|score)[:\s]*(\d+)', response_text, re.IGNORECASE)
            if score_match:
                result['authenticity_score'] = int(score_match.group(1))
            
            # Extract risk indicators
            if 'risk' in response_text.lower() or 'warning' in response_text.lower():
                lines = response_text.split('\n')
                for line in lines:
                    if any(word in line.lower() for word in ['risk', 'warning', 'suspicious', 'flag']):
                        result['risk_indicators'].append(line.strip())
            
            return result
            
        except Exception as e:
            return {
                'authenticity_score': 50,
                'risk_indicators': ['Unable to parse response'],
                'summary': response_text[:500] if response_text else 'No response',
                'parse_error': str(e)
            }

    def _check_suspicious_exif(self, exif_data) -> bool:
        """Check for suspicious EXIF data patterns"""
        suspicious_patterns = [
            'PhotoshopSaveForWeb',
            'GIMP',
            'FaceApp',
            'Photoshop'
        ]
        
        exif_str = str(exif_data)
        return any(pattern in exif_str for pattern in suspicious_patterns)

    def _check_phishing_patterns(self, html_content: str) -> list:
        """Check for common phishing patterns in HTML"""
        indicators = []
        
        # Check for hidden forms
        if re.search(r'<form[^>]*style=["\'].*display:\s*none', html_content, re.IGNORECASE):
            indicators.append('Hidden forms detected')
        
        # Check for misleading URLs
        if re.search(r'href=["\'][^"\']*@[^"\']*["\']', html_content):
            indicators.append('Potentially misleading URLs with @ symbol')
        
        # Check for data URIs (often used to hide malicious content)
        if 'data:text/html' in html_content:
            indicators.append('Data URIs detected (potential obfuscation)')
        
        # Check for suspicious JavaScript
        if re.search(r'eval\s*\(|document\.write\s*\(|innerHTML\s*=', html_content):
            indicators.append('Potentially malicious JavaScript patterns')
        
        # Check for fake login forms
        if all(x in html_content.lower() for x in ['password', 'username', 'login']) and \
           'https' not in html_content[:1000]:  # Check if form action is not HTTPS
            indicators.append('Unsecured login form detected')
        
        return indicators

    def _calculate_combined_score(self, link_analysis: Dict, content_analysis: Dict) -> float:
        """Calculate combined authenticity score from link and content analysis"""
        scores = []
        weights = []
        
        # Link analysis score (based on risk score)
        if link_analysis.get('risk_score') is not None:
            link_score = max(0, 100 - link_analysis['risk_score'])
            scores.append(link_score)
            weights.append(0.4)  # 40% weight for link analysis
        
        # Content analysis score
        if content_analysis.get('authenticity_score') is not None:
            scores.append(content_analysis['authenticity_score'])
            weights.append(0.6)  # 60% weight for content analysis
        
        if not scores:
            return 0
        
        # Weighted average
        total_weight = sum(weights)
        weighted_score = sum(s * w for s, w in zip(scores, weights)) / total_weight
        
        return round(weighted_score, 2)

    def _generate_recommendations(self, link_analysis: Dict, content_analysis: Dict) -> list:
        """Generate safety recommendations based on analysis"""
        recommendations = []
        
        # Based on link analysis
        if link_analysis.get('risk_level') == 'High':
            recommendations.append('⚠️ This URL shows high-risk indicators. Avoid clicking or providing any information.')
        elif link_analysis.get('risk_level') == 'Medium':
            recommendations.append('⚡ Exercise caution with this URL. Verify the source independently.')
        
        if not link_analysis.get('ssl_info', {}).get('valid'):
            recommendations.append('🔒 No valid SSL certificate. Never enter sensitive information.')
        
        if link_analysis.get('domain_age') and link_analysis['domain_age'] < 30:
            recommendations.append('📅 Very new domain. Be extra cautious as scammers often use new domains.')
        
        # Based on content analysis
        if content_analysis.get('phishing_indicators'):
            recommendations.append('🎣 Phishing indicators detected. Do not enter any personal information.')
        
        if content_analysis.get('authenticity_score', 100) < 50:
            recommendations.append('📝 Content shows signs of manipulation or deception.')
        
        # General recommendations
        if not recommendations:
            recommendations.append('✅ No immediate threats detected, but always verify important information independently.')
        
        recommendations.append('💡 When in doubt, contact the organization directly through official channels.')
        
        return recommendations
