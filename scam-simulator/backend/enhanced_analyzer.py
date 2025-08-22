import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'Link-Sentinel', 'backend'))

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
from utils.link_analyzer import LinkAnalyzer
import validators
import whois
from datetime import datetime

class EnhancedContentAnalyzer:
    def __init__(self, api_key: str):
        """Initialize the Enhanced Content Analyzer with Gemini API and Link Sentinel"""
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        self.link_analyzer = LinkAnalyzer()
        
        # Enhanced prompts for better analysis
        self.text_analysis_prompt = """
        You are an expert in detecting misinformation, scams, and fraudulent content.
        Analyze the following content for authenticity and potential threats.
        
        Consider these factors:
        1. Sensational or emotionally manipulative language
        2. Logical fallacies or misleading claims
        3. Grammar and spelling errors typical of scams
        4. Urgency tactics or pressure techniques
        5. Requests for personal information or money
        6. Unrealistic promises or claims
        7. Impersonation attempts
        8. Phishing indicators
        9. Factual accuracy (if verifiable)
        10. Source credibility indicators
        
        Content to analyze:
        {content}
        
        Provide a detailed analysis in JSON format with:
        {{
            "authenticity_score": (0-100, where 100 is completely authentic),
            "risk_indicators": [list of specific red flags found],
            "content_type": "article/email/sms/social_media/etc",
            "manipulation_techniques": [list of techniques detected],
            "factual_issues": [list of factual inaccuracies if found],
            "recommendations": [list of safety recommendations],
            "summary": "brief explanation of the analysis",
            "confidence": "high/medium/low"
        }}
        """
        
        self.image_analysis_prompt = """
        You are an expert in digital forensics and deepfake detection.
        Analyze this image for signs of manipulation, deepfakes, or misleading content.
        
        Consider:
        1. Visual inconsistencies or artifacts
        2. Unnatural lighting or shadows
        3. Facial or body distortions
        4. Background anomalies
        5. Signs of digital editing or AI generation
        6. Contextual inconsistencies
        7. Compression artifacts suggesting manipulation
        8. Metadata anomalies
        
        Provide analysis in JSON format with:
        {{
            "authenticity_score": (0-100, where 100 is completely authentic),
            "manipulation_indicators": [list of detected issues],
            "deepfake_probability": "none/low/medium/high",
            "visual_anomalies": [list of specific anomalies],
            "ai_generation_signs": [list of AI generation indicators],
            "confidence_level": "high/medium/low",
            "summary": "brief explanation"
        }}
        """

    async def analyze_text(self, text: str) -> Dict[str, Any]:
        """Enhanced text analysis with Gemini and automatic URL detection"""
        try:
            # Use Gemini for deep analysis
            prompt = self.text_analysis_prompt.format(content=text)
            response = self.model.generate_content(prompt)
            
            # Parse the response
            result = self._parse_gemini_response(response.text)
            
            # Add additional pattern-based analysis
            result['text_metrics'] = {
                'length': len(text),
                'word_count': len(text.split()),
                'contains_urls': bool(re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)),
                'contains_email': bool(re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)),
                'contains_phone': bool(re.findall(r'[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}', text)),
                'uppercase_ratio': sum(1 for c in text if c.isupper()) / max(len(text), 1)
            }
            
            # Enhanced scam keyword detection
            scam_patterns = {
                'urgency': ['urgent', 'act now', 'limited time', 'expires', 'hurry', 'immediate'],
                'money': ['free money', 'cash prize', 'lottery', 'inheritance', 'million dollars'],
                'threats': ['suspended', 'blocked', 'legal action', 'arrest', 'lawsuit'],
                'phishing': ['verify account', 'confirm identity', 'update payment', 'click here'],
                'too_good': ['guaranteed', 'no risk', '100% free', 'miracle', 'secret']
            }
            
            detected_patterns = {}
            for category, keywords in scam_patterns.items():
                found = [kw for kw in keywords if kw.lower() in text.lower()]
                if found:
                    detected_patterns[category] = found
            
            if detected_patterns:
                result['scam_patterns'] = detected_patterns
                # Adjust score based on patterns
                pattern_penalty = min(len(detected_patterns) * 10, 30)
                result['authenticity_score'] = max(0, result.get('authenticity_score', 70) - pattern_penalty)

            # Automatically detect and analyze URLs in the text
            urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)
            if urls:
                url_analysis_results = await asyncio.gather(*[self.analyze_url(url) for url in urls])
                result['url_analysis'] = url_analysis_results
            
            return result
            
        except Exception as e:
            return {
                'error': str(e),
                'authenticity_score': 50,
                'risk_indicators': ['Analysis error occurred'],
                'summary': f'Error during text analysis: {str(e)}',
                'confidence': 'low'
            }

    async def analyze_image(self, image_data: bytes) -> Dict[str, Any]:
        """Enhanced image analysis for deepfakes and manipulation"""
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_data))
            
            # Use Gemini for visual analysis
            response = self.model.generate_content([self.image_analysis_prompt, image])
            
            # Parse the response
            result = self._parse_gemini_response(response.text)
            
            # Add technical image analysis
            result['image_metadata'] = {
                'format': image.format,
                'size': image.size,
                'mode': image.mode,
                'has_transparency': image.mode in ('RGBA', 'LA', 'PA'),
            }
            
            # Check for EXIF data manipulation
            try:
                exif_data = image.getexif()
                if exif_data:
                    result['has_exif'] = True
                    # Check for suspicious EXIF patterns
                    suspicious_software = ['Photoshop', 'GIMP', 'FaceApp', 'DeepFaceLab']
                    exif_str = str(exif_data)
                    for software in suspicious_software:
                        if software.lower() in exif_str.lower():
                            result['manipulation_indicators'] = result.get('manipulation_indicators', [])
                            result['manipulation_indicators'].append(f'Edited with {software}')
                            result['authenticity_score'] = max(0, result.get('authenticity_score', 70) - 20)
                else:
                    result['has_exif'] = False
            except:
                result['has_exif'] = False
            
            # Analyze image statistics for anomalies
            img_array = np.array(image)
            result['image_statistics'] = {
                'mean_brightness': float(np.mean(img_array)),
                'std_deviation': float(np.std(img_array)),
                'histogram_anomaly': self._check_histogram_anomaly(img_array)
            }
            
            return result
            
        except Exception as e:
            return {
                'error': str(e),
                'authenticity_score': 50,
                'manipulation_indicators': ['Analysis error occurred'],
                'summary': f'Error during image analysis: {str(e)}',
                'confidence': 'low'
            }

    async def analyze_url(self, url: str) -> Dict[str, Any]:
        """Enhanced URL analysis using Link Sentinel and Gemini"""
        try:
            # Use Link Sentinel for comprehensive URL analysis
            link_result = await self.link_analyzer.analyze(url)
            
            # Fetch and analyze page content
            content_analysis = {}
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
                response = requests.get(url, timeout=10, headers=headers, verify=True)
                
                if response.status_code == 200:
                    # Extract text content for analysis
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Remove script and style elements
                    for script in soup(["script", "style"]):
                        script.decompose()
                    
                    # Get text content
                    text_content = soup.get_text()
                    lines = (line.strip() for line in text_content.splitlines())
                    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                    text_content = ' '.join(chunk for chunk in chunks if chunk)
                    
                    # Analyze the text content with Gemini
                    if text_content:
                        prompt = self.text_analysis_prompt.format(content=text_content[:5000])
                        gemini_response = self.model.generate_content(prompt)
                        content_analysis = self._parse_gemini_response(gemini_response.text)
                    
                    # Check for phishing indicators in HTML
                    phishing_indicators = []
                    
                    # Check for fake login forms
                    forms = soup.find_all('form')
                    for form in forms:
                        action = form.get('action', '')
                        if not action.startswith('https://'):
                            phishing_indicators.append('Insecure form submission')
                        
                        # Check for password fields
                        if form.find('input', {'type': 'password'}):
                            if not url.startswith('https://'):
                                phishing_indicators.append('Password field on non-HTTPS page')
                    
                    # Check for suspicious iframes
                    iframes = soup.find_all('iframe')
                    if iframes:
                        phishing_indicators.append(f'{len(iframes)} iframe(s) detected')
                    
                    # Check for hidden elements
                    hidden_elements = soup.find_all(style=re.compile('display:\s*none'))
                    if len(hidden_elements) > 5:
                        phishing_indicators.append('Multiple hidden elements detected')
                    
                    if phishing_indicators:
                        content_analysis['phishing_indicators'] = phishing_indicators
                
            except Exception as e:
                content_analysis['fetch_error'] = str(e)
            
            # Calculate combined authenticity score
            scores = []
            weights = []
            
            # Link analysis score
            if link_result.get('risk_score') is not None:
                link_score = max(0, 100 - link_result['risk_score'])
                scores.append(link_score)
                weights.append(0.4)
            
            # Content analysis score
            if content_analysis.get('authenticity_score') is not None:
                scores.append(content_analysis['authenticity_score'])
                weights.append(0.6)
            
            if scores:
                overall_score = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
            else:
                overall_score = 50
            
            # Combine results
            result = {
                'url': url,
                'overall_authenticity_score': round(overall_score, 2),
                'link_analysis': link_result,
                'content_analysis': content_analysis,
                'risk_level': link_result.get('risk_level', 'Unknown'),
                'recommendations': self._generate_url_recommendations(link_result, content_analysis)
            }
            
            return result
            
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
            'timestamp': datetime.now().isoformat(),
            'analyses': {},
            'overall_authenticity_score': 100,
            'combined_risk_indicators': [],
            'final_verdict': '',
            'verdict_color': '',
            'confidence_level': 'high',
            'recommendations': []
        }
        
        scores = []
        weights = []
        
        # Analyze each component
        if text:
            text_result = await self.analyze_text(text)
            results['analyses']['text'] = text_result
            scores.append(text_result.get('authenticity_score', 50))
            weights.append(0.35)
            if text_result.get('risk_indicators'):
                results['combined_risk_indicators'].extend(text_result['risk_indicators'])
        
        if image_data:
            image_result = await self.analyze_image(image_data)
            results['analyses']['image'] = image_result
            scores.append(image_result.get('authenticity_score', 50))
            weights.append(0.35)
            if image_result.get('manipulation_indicators'):
                results['combined_risk_indicators'].extend(image_result['manipulation_indicators'])
        
        if url:
            url_result = await self.analyze_url(url)
            results['analyses']['url'] = url_result
            scores.append(url_result.get('overall_authenticity_score', 50))
            weights.append(0.3)
            if url_result.get('link_analysis', {}).get('warnings'):
                results['combined_risk_indicators'].extend(url_result['link_analysis']['warnings'])
        
        # Calculate weighted overall score
        if scores:
            results['overall_authenticity_score'] = round(
                sum(s * w for s, w in zip(scores, weights)) / sum(weights), 2
            )
        
        # Determine final verdict with color coding
        score = results['overall_authenticity_score']
        if score >= 80:
            results['final_verdict'] = '✅ Likely Authentic'
            results['verdict_color'] = '#4CAF50'  # Green
            results['recommendations'].append('Content appears to be authentic, but always verify important information.')
        elif score >= 60:
            results['final_verdict'] = '⚠️ Questionable - Verify Independently'
            results['verdict_color'] = '#FF9800'  # Orange
            results['recommendations'].append('Content shows some concerning signs. Verify through official sources.')
        elif score >= 40:
            results['final_verdict'] = '⚡ Suspicious - High Risk'
            results['verdict_color'] = '#FF5722'  # Deep Orange
            results['recommendations'].append('Multiple red flags detected. Do not trust this content without verification.')
        else:
            results['final_verdict'] = '❌ Likely Fraudulent/Manipulated'
            results['verdict_color'] = '#F44336'  # Red
            results['recommendations'].append('Strong indicators of fraud or manipulation. Avoid interaction with this content.')
        
        # Add specific recommendations based on findings
        if 'deepfake' in str(results.get('analyses', {}).get('image', {})).lower():
            results['recommendations'].append('Possible deepfake detected. Verify the source of this image.')
        
        if 'phishing' in str(results.get('analyses', {})).lower():
            results['recommendations'].append('Phishing indicators detected. Do not enter any personal information.')
        
        # Adjust confidence based on available data points
        data_points = sum([1 for x in [text, image_data, url] if x])
        if data_points == 1:
            results['confidence_level'] = 'medium'
        elif data_points >= 2:
            results['confidence_level'] = 'high'
        
        return results

    def _parse_gemini_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's response, handling both JSON and text formats"""
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            
            # If no JSON found, create structured response from text
            result = {
                'authenticity_score': 50,
                'risk_indicators': [],
                'summary': response_text[:500] if response_text else 'No response',
                'confidence': 'medium'
            }
            
            # Try to extract score from text
            score_match = re.search(r'(?:authenticity[_ ]score|score)[:\s]*(\d+)', response_text, re.IGNORECASE)
            if score_match:
                result['authenticity_score'] = int(score_match.group(1))
            
            # Extract risk indicators from text
            if 'risk' in response_text.lower() or 'warning' in response_text.lower():
                lines = response_text.split('\n')
                for line in lines:
                    if any(word in line.lower() for word in ['risk', 'warning', 'suspicious', 'flag', 'concern']):
                        cleaned_line = line.strip().strip('-*•')
                        if cleaned_line and len(cleaned_line) < 200:
                            result['risk_indicators'].append(cleaned_line)
            
            return result
            
        except Exception as e:
            return {
                'authenticity_score': 50,
                'risk_indicators': ['Unable to parse response'],
                'summary': response_text[:500] if response_text else 'No response',
                'parse_error': str(e),
                'confidence': 'low'
            }

    def _check_histogram_anomaly(self, img_array):
        """Check for histogram anomalies that might indicate manipulation"""
        try:
            import numpy as np
            hist, _ = np.histogram(img_array.flatten(), bins=256, range=(0, 256))
            
            # Check for unnatural spikes or gaps
            mean_count = np.mean(hist)
            std_count = np.std(hist)
            anomalies = []
            
            for i, count in enumerate(hist):
                if count > mean_count + 3 * std_count:
                    anomalies.append(f'Spike at intensity {i}')
                elif i > 0 and i < 255 and count == 0 and hist[i-1] > 0 and hist[i+1] > 0:
                    anomalies.append(f'Gap at intensity {i}')
            
            return anomalies[:3] if anomalies else None
        except:
            return None

    def _generate_url_recommendations(self, link_analysis: Dict, content_analysis: Dict) -> list:
        """Generate comprehensive recommendations based on URL analysis"""
        recommendations = []
        
        # Based on link analysis
        risk_level = link_analysis.get('risk_level', 'Unknown')
        if risk_level == 'High':
            recommendations.append('🚨 HIGH RISK: This URL shows multiple security concerns. Avoid clicking or providing any information.')
        elif risk_level == 'Medium':
            recommendations.append('⚠️ CAUTION: This URL has some concerning indicators. Verify the source before proceeding.')
        
        # SSL recommendations
        if not link_analysis.get('ssl_info', {}).get('valid'):
            recommendations.append('🔒 No valid SSL certificate. Never enter passwords or personal information.')
        
        # Domain age recommendations
        domain_age = link_analysis.get('domain_age')
        if domain_age and domain_age < 30:
            recommendations.append('📅 Very new domain (less than 30 days old). Be extra cautious.')
        elif domain_age and domain_age < 180:
            recommendations.append('📅 Relatively new domain. Verify legitimacy before trusting.')
        
        # Content-based recommendations
        if content_analysis.get('phishing_indicators'):
            recommendations.append('🎣 Phishing indicators detected in page content. Do not enter any information.')
        
        if content_analysis.get('authenticity_score', 100) < 50:
            recommendations.append('📝 Page content shows signs of deception or manipulation.')
        
        # Redirect warnings
        if link_analysis.get('redirect_chain') and len(link_analysis['redirect_chain']) > 2:
            recommendations.append('↪️ Multiple redirects detected. This could be an attempt to hide the true destination.')
        
        # General safety tips
        if not recommendations:
            recommendations.append('✅ No immediate threats detected, but always verify important information independently.')
        
        recommendations.append('💡 When in doubt, navigate to websites directly by typing the URL rather than clicking links.')
        
        return recommendations

# Import numpy for image analysis
try:
    import numpy as np
except ImportError:
    np = None
