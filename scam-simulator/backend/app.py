from flask import Flask, jsonify, request
from flask_cors import CORS
from scam_scenarios import get_personas, get_scenarios, check_red_flags, calculate_score
from enhanced_analyzer import EnhancedContentAnalyzer
from user_management import UserManager
import json
import asyncio
import base64
from functools import wraps
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Get configuration from environment variables
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
DATABASE_URL = os.getenv('DATABASE_URL')
JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'default-secret-key-change-this')
FLASK_SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'default-flask-secret-key')

# Validate required environment variables
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable is required")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required")

app.secret_key = FLASK_SECRET_KEY

# Initialize enhanced content analyzer with Gemini API key
content_analyzer = EnhancedContentAnalyzer(GEMINI_API_KEY)

# Initialize user manager with PostgreSQL
print(f"Attempting to initialize UserManager with DATABASE_URL: {DATABASE_URL}")
user_manager = UserManager(DATABASE_URL, JWT_SECRET_KEY)
print("UserManager initialized.")

# Store user sessions (in production, use proper session management)
user_sessions = {}

# Authentication decorator
def auth_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        # Remove 'Bearer ' prefix if present
        if token.startswith('Bearer '):
            token = token[7:]
        
        user_id = user_manager.verify_token(token)
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Add user_id to request context
        request.user_id = user_id
        return f(*args, **kwargs)
    return decorated_function

# Optional authentication decorator
def auth_optional(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if token:
            if token.startswith('Bearer '):
                token = token[7:]
            request.user_id = user_manager.verify_token(token)
        else:
            request.user_id = None
        return f(*args, **kwargs)
    return decorated_function

# User Management Endpoints
@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    full_name = data.get('full_name')
    
    if not all([username, email, password]):
        return jsonify({'error': 'Username, email, and password are required'}), 400
    
    result = user_manager.register_user(username, email, password, full_name)
    
    if result['success']:
        return jsonify(result), 201
    else:
        return jsonify(result), 400

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user"""
    data = request.json
    username_or_email = data.get('username_or_email')
    password = data.get('password')
    
    if not all([username_or_email, password]):
        return jsonify({'error': 'Username/email and password are required'}), 400
    
    result = user_manager.login_user(username_or_email, password)
    
    if result['success']:
        return jsonify(result), 200
    else:
        return jsonify(result), 401

@app.route('/api/auth/logout', methods=['POST'])
@auth_required
def logout():
    """Logout user"""
    token = request.headers.get('Authorization')
    if token and token.startswith('Bearer '):
        token = token[7:]
    
    success = user_manager.logout_user(token)
    return jsonify({'success': success})

@app.route('/api/auth/profile', methods=['GET'])
@auth_required
def get_profile():
    """Get user profile"""
    profile = user_manager.get_user_profile(request.user_id)
    if profile:
        return jsonify(profile)
    return jsonify({'error': 'Profile not found'}), 404

@app.route('/api/auth/profile', methods=['PUT'])
@auth_required
def update_profile():
    """Update user profile"""
    data = request.json
    success = user_manager.update_user_profile(request.user_id, data)
    return jsonify({'success': success})

@app.route('/api/user/history', methods=['GET'])
@auth_required
def get_history():
    """Get user's analysis history"""
    limit = request.args.get('limit', 50, type=int)
    history = user_manager.get_user_history(request.user_id, limit)
    return jsonify(history)

@app.route('/api/user/training-stats', methods=['GET'])
@auth_required
def get_training_stats():
    """Get user's training statistics"""
    stats = user_manager.get_training_stats(request.user_id)
    return jsonify(stats)

# Original Endpoints (with optional authentication)
@app.route('/api/personas', methods=['GET'])
def get_personas_route():
    """Get available personas"""
    personas = get_personas()
    return jsonify(personas)

@app.route('/api/scenarios/<persona>', methods=['GET'])
def get_scenarios_route(persona):
    """Get scenarios for a specific persona"""
    scenarios = get_scenarios(persona)
    if scenarios:
        return jsonify(scenarios)
    return jsonify({"error": "Invalid persona"}), 404

@app.route('/api/check-answer', methods=['POST'])
@auth_optional
def check_answer():
    """Check if selected red flags are correct"""
    data = request.json
    session_id = data.get('session_id')
    scenario_id = data.get('scenario_id')
    selected_flags = data.get('selected_flags', [])
    persona = data.get('persona', '')
    
    result = check_red_flags(scenario_id, selected_flags)
    
    # Store results in session
    if session_id not in user_sessions:
        user_sessions[session_id] = {'results': []}
    user_sessions[session_id]['results'].append(result)
    
    # Save to database if user is authenticated
    if request.user_id:
        user_manager.save_training_progress(
            request.user_id, 
            persona,
            scenario_id,
            result.get('points_earned', 0),
            result.get('total_possible', 100)
        )
    
    return jsonify(result)

@app.route('/api/score/<session_id>', methods=['GET'])
def get_score(session_id):
    """Calculate and return final score"""
    if session_id in user_sessions:
        results = user_sessions[session_id].get('results', [])
        score = calculate_score(results)
        return jsonify(score)
    return jsonify({"error": "Session not found"}), 404

@app.route('/api/reset/<session_id>', methods=['POST'])
def reset_session(session_id):
    """Reset user session"""
    if session_id in user_sessions:
        del user_sessions[session_id]
    return jsonify({"message": "Session reset"})

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy"})

# Content Analysis Endpoints (with optional authentication and history saving)
@app.route('/api/analyze/text', methods=['POST'])
@auth_optional
def analyze_text():
    """Analyze text content for authenticity"""
    try:
        data = request.json
        text = data.get('text', '')
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(content_analyzer.analyze_text(text))
        loop.close()
        
        # Add verdict based on score
        score = result.get('authenticity_score', 0)
        if score >= 70:
            result['verdict'] = 'Likely Authentic'
            result['risk_level'] = 'Low'
        elif score >= 40:
            result['verdict'] = 'Questionable'
            result['risk_level'] = 'Medium'
        else:
            result['verdict'] = 'Likely Fraudulent'
            result['risk_level'] = 'High'
        
        result['confidence'] = 'Medium'
        
        # Save to history if user is authenticated
        if request.user_id:
            user_manager.save_analysis_history(
                request.user_id,
                'text',
                text[:500],
                result
            )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/analyze/image', methods=['POST'])
@auth_optional
def analyze_image():
    """Analyze image for deepfakes and manipulation"""
    try:
        data = request.json
        image_data = data.get('image', '')
        
        if not image_data:
            return jsonify({"error": "No image provided"}), 400
        
        # Decode base64 image
        try:
            # Remove data URL prefix if present
            if ',' in image_data:
                image_data = image_data.split(',')[1]
            image_bytes = base64.b64decode(image_data)
        except Exception as e:
            return jsonify({"error": f"Invalid image data: {str(e)}"}), 400
        
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(content_analyzer.analyze_image(image_bytes))
        loop.close()
        
        # Add verdict based on score
        score = result.get('authenticity_score', 0)
        if score >= 70:
            result['verdict'] = 'Likely Authentic'
            result['risk_level'] = 'Low'
        elif score >= 40:
            result['verdict'] = 'Possibly Manipulated'
            result['risk_level'] = 'Medium'
        else:
            result['verdict'] = 'Likely Manipulated/Deepfake'
            result['risk_level'] = 'High'
        
        result['confidence'] = result.get('confidence_level', 'Medium')
        
        # Save to history if user is authenticated
        if request.user_id:
            user_manager.save_analysis_history(
                request.user_id,
                'image',
                'Image analysis',
                result
            )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/analyze/url', methods=['POST'])
@auth_optional
def analyze_url():
    """Analyze URL and its content"""
    try:
        data = request.json
        url = data.get('url', '')
        
        if not url:
            return jsonify({"error": "No URL provided"}), 400
        
        # Simple URL analysis without external dependencies
        result = {
            'url': url,
            'authenticity_score': 50,
            'risk_indicators': [],
            'recommendations': []
        }
        
        # Check for suspicious patterns
        suspicious_patterns = [
            'bit.ly', 'tinyurl', 'goo.gl', 'ow.ly', 'is.gd', 'buff.ly'
        ]
        
        for pattern in suspicious_patterns:
            if pattern in url.lower():
                result['risk_indicators'].append(f'URL shortener detected ({pattern})')
                result['authenticity_score'] -= 20
        
        if '@' in url:
            result['risk_indicators'].append('URL contains @ symbol (potential phishing)')
            result['authenticity_score'] -= 30
        
        if not url.startswith('https://'):
            result['risk_indicators'].append('Not using HTTPS')
            result['authenticity_score'] -= 20
        
        # Check for homograph attacks
        if any(char in url for char in ['а', 'е', 'о', 'р', 'с', 'у', 'х']):  # Cyrillic chars that look like Latin
            result['risk_indicators'].append('Possible homograph attack detected')
            result['authenticity_score'] -= 30
        
        # Add verdict
        score = result['authenticity_score']
        if score >= 70:
            result['verdict'] = 'URL appears safe'
            result['risk_level'] = 'Low'
        elif score >= 40:
            result['verdict'] = 'URL is suspicious'
            result['risk_level'] = 'Medium'
        else:
            result['verdict'] = 'URL is highly suspicious'
            result['risk_level'] = 'High'
        
        result['confidence'] = 'Medium'
        
        # Add recommendations
        if result['risk_indicators']:
            result['recommendations'].append('Verify the URL independently before clicking')
            result['recommendations'].append('Check if the domain matches the official website')
        
        if not url.startswith('https://'):
            result['recommendations'].append('Never enter sensitive information on non-HTTPS sites')
        
        # Save to history if user is authenticated
        if request.user_id:
            user_manager.save_analysis_history(
                request.user_id,
                'url',
                url,
                result
            )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/analyze/combined', methods=['POST'])
@auth_optional
def analyze_combined():
    """Perform combined analysis on multiple content types"""
    try:
        data = request.json
        text = data.get('text', None)
        image_data = data.get('image', None)
        url = data.get('url', None)
        
        if not any([text, image_data, url]):
            return jsonify({"error": "No content provided for analysis"}), 400
        
        # Process image if provided
        image_bytes = None
        if image_data:
            try:
                if ',' in image_data:
                    image_data = image_data.split(',')[1]
                image_bytes = base64.b64decode(image_data)
            except Exception as e:
                return jsonify({"error": f"Invalid image data: {str(e)}"}), 400
        
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            content_analyzer.analyze_combined(
                text=text,
                image_data=image_bytes,
                url=url
            )
        )
        loop.close()
        
        # Save to history if user is authenticated
        if request.user_id:
            preview = f"Combined analysis: {bool(text)} text, {bool(image_bytes)} image, {bool(url)} URL"
            user_manager.save_analysis_history(
                request.user_id,
                'combined',
                preview,
                result
            )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5002))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    app.run(debug=debug, port=port)
