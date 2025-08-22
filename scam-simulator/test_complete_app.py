#!/usr/bin/env python3
"""
Complete Application Test Script
Tests all features: Authentication, Content Analysis, and Training Simulator
"""

import requests
import json
import time
import base64
import random
import string
from datetime import datetime

# Configuration
API_URL = "http://localhost:5000/api"
TEST_USER = {
    "username": f"testuser_{random.randint(1000, 9999)}",
    "email": f"test_{random.randint(1000, 9999)}@example.com",
    "password": "TestPassword123!",
    "full_name": "Test User"
}

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")

def print_test(test_name):
    print(f"\n{Colors.OKCYAN}Testing: {test_name}{Colors.ENDC}")

def print_success(message):
    print(f"{Colors.OKGREEN}✓ {message}{Colors.ENDC}")

def print_error(message):
    print(f"{Colors.FAIL}✗ {message}{Colors.ENDC}")

def print_info(message):
    print(f"{Colors.OKBLUE}ℹ {message}{Colors.ENDC}")

def test_health_check():
    """Test if the server is running"""
    print_test("Server Health Check")
    try:
        response = requests.get(f"{API_URL.replace('/api', '')}/health")
        if response.status_code == 200:
            print_success("Server is running and healthy")
            return True
        else:
            print_error(f"Server returned status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to server. Make sure it's running on port 5000")
        return False

def test_user_registration():
    """Test user registration"""
    print_test("User Registration")
    try:
        response = requests.post(
            f"{API_URL}/auth/register",
            json=TEST_USER
        )
        
        if response.status_code == 201:
            data = response.json()
            if data.get('success'):
                print_success(f"User registered successfully: {TEST_USER['username']}")
                return True
            else:
                print_error(f"Registration failed: {data.get('error')}")
                return False
        elif response.status_code == 400:
            data = response.json()
            if "already exists" in data.get('error', ''):
                print_info("User already exists, continuing with login")
                return True
            else:
                print_error(f"Registration failed: {data.get('error')}")
                return False
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Registration error: {str(e)}")
        return False

def test_user_login():
    """Test user login and get auth token"""
    print_test("User Login")
    try:
        response = requests.post(
            f"{API_URL}/auth/login",
            json={
                "username_or_email": TEST_USER['username'],
                "password": TEST_USER['password']
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                token = data.get('token')
                print_success(f"Login successful, token received")
                print_info(f"Token (first 20 chars): {token[:20]}...")
                return token
            else:
                print_error(f"Login failed: {data.get('error')}")
                return None
        else:
            print_error(f"Login failed with status code: {response.status_code}")
            return None
    except Exception as e:
        print_error(f"Login error: {str(e)}")
        return None

def test_text_analysis(token=None):
    """Test text content analysis"""
    print_test("Text Content Analysis")
    
    suspicious_text = """
    URGENT: You've won $1,000,000!
    
    Click here immediately to claim your prize: http://bit.ly/claim-now
    You must act within 24 hours or lose this opportunity forever!
    Send your bank details to process the transfer.
    """
    
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        response = requests.post(
            f"{API_URL}/analyze/text",
            json={"text": suspicious_text},
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            score = data.get('authenticity_score', 0)
            verdict = data.get('verdict', 'Unknown')
            risks = data.get('risk_indicators', [])
            
            print_success(f"Text analysis completed")
            print_info(f"Authenticity Score: {score}/100")
            print_info(f"Verdict: {verdict}")
            
            if risks:
                print_info("Risk Indicators Found:")
                for risk in risks[:3]:  # Show first 3 risks
                    print(f"  - {risk}")
            
            return True
        else:
            print_error(f"Analysis failed with status code: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Text analysis error: {str(e)}")
        return False

def test_url_analysis(token=None):
    """Test URL analysis"""
    print_test("URL Analysis")
    
    suspicious_url = "http://amaz0n-security.tk/verify-account"
    
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        response = requests.post(
            f"{API_URL}/analyze/url",
            json={"url": suspicious_url},
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            score = data.get('authenticity_score', 0)
            verdict = data.get('verdict', 'Unknown')
            risks = data.get('risk_indicators', [])
            
            print_success(f"URL analysis completed")
            print_info(f"URL: {suspicious_url}")
            print_info(f"Authenticity Score: {score}/100")
            print_info(f"Verdict: {verdict}")
            
            if risks:
                print_info("Risk Indicators Found:")
                for risk in risks[:3]:
                    print(f"  - {risk}")
            
            return True
        else:
            print_error(f"Analysis failed with status code: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"URL analysis error: {str(e)}")
        return False

def test_image_analysis(token=None):
    """Test image analysis with a simple test image"""
    print_test("Image Analysis")
    
    # Create a simple test image (1x1 pixel white image)
    test_image_base64 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
    
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        response = requests.post(
            f"{API_URL}/analyze/image",
            json={"image": test_image_base64},
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            score = data.get('authenticity_score', 0)
            verdict = data.get('verdict', 'Unknown')
            
            print_success(f"Image analysis completed")
            print_info(f"Authenticity Score: {score}/100")
            print_info(f"Verdict: {verdict}")
            
            return True
        else:
            print_error(f"Analysis failed with status code: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Image analysis error: {str(e)}")
        return False

def test_training_simulator():
    """Test training simulator endpoints"""
    print_test("Training Simulator")
    
    try:
        # Test getting personas
        response = requests.get(f"{API_URL}/personas")
        if response.status_code == 200:
            personas = response.json()
            print_success(f"Retrieved {len(personas)} personas")
            
            # Test getting scenarios for first persona
            if personas:
                first_persona = personas[0]['id']
                response = requests.get(f"{API_URL}/scenarios/{first_persona}")
                
                if response.status_code == 200:
                    scenarios = response.json()
                    print_success(f"Retrieved {len(scenarios)} scenarios for {first_persona}")
                    
                    # Test checking an answer
                    if scenarios:
                        first_scenario = scenarios[0]
                        test_flags = [flag['id'] for flag in first_scenario['content']['red_flags'][:2]]
                        
                        response = requests.post(
                            f"{API_URL}/check-answer",
                            json={
                                "session_id": f"test_session_{random.randint(1000, 9999)}",
                                "scenario_id": first_scenario['id'],
                                "selected_flags": test_flags,
                                "persona": first_persona
                            }
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            print_success(f"Answer checked, score: {result.get('points_earned', 0)}/{result.get('total_possible', 100)}")
                            return True
                        else:
                            print_error("Failed to check answer")
                            return False
                else:
                    print_error("Failed to get scenarios")
                    return False
        else:
            print_error("Failed to get personas")
            return False
    except Exception as e:
        print_error(f"Training simulator error: {str(e)}")
        return False

def test_user_history(token):
    """Test retrieving user history"""
    print_test("User History")
    
    if not token:
        print_info("Skipping history test (no auth token)")
        return False
    
    try:
        response = requests.get(
            f"{API_URL}/user/history",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        if response.status_code == 200:
            history = response.json()
            print_success(f"Retrieved history with {len(history)} items")
            return True
        else:
            print_error(f"Failed to get history: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"History error: {str(e)}")
        return False

def main():
    print_header("SCAM SHIELD - COMPLETE APPLICATION TEST")
    print_info(f"Testing API at: {API_URL}")
    print_info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Track test results
    results = {}
    
    # Test 1: Health Check
    results['health'] = test_health_check()
    if not results['health']:
        print_error("\nServer is not running. Please start the backend server first:")
        print_info("cd scam-simulator/backend && python app.py")
        return
    
    # Test 2: User Registration
    results['registration'] = test_user_registration()
    
    # Test 3: User Login
    token = test_user_login()
    results['login'] = token is not None
    
    # Test 4: Text Analysis
    results['text_analysis'] = test_text_analysis(token)
    
    # Test 5: URL Analysis
    results['url_analysis'] = test_url_analysis(token)
    
    # Test 6: Image Analysis
    results['image_analysis'] = test_image_analysis(token)
    
    # Test 7: Training Simulator
    results['training'] = test_training_simulator()
    
    # Test 8: User History
    results['history'] = test_user_history(token)
    
    # Print Summary
    print_header("TEST SUMMARY")
    
    total_tests = len(results)
    passed_tests = sum(1 for v in results.values() if v)
    
    for test_name, passed in results.items():
        status = f"{Colors.OKGREEN}PASSED{Colors.ENDC}" if passed else f"{Colors.FAIL}FAILED{Colors.ENDC}"
        print(f"{test_name.replace('_', ' ').title()}: {status}")
    
    print(f"\n{Colors.BOLD}Total: {passed_tests}/{total_tests} tests passed{Colors.ENDC}")
    
    if passed_tests == total_tests:
        print(f"\n{Colors.OKGREEN}{Colors.BOLD}✓ All tests passed! The application is working correctly.{Colors.ENDC}")
        print_info("\nYou can now:")
        print_info("1. Open frontend/complete-app.html in your browser")
        print_info("2. Create an account and sign in")
        print_info("3. Use the Content Analyzer to detect scams and deepfakes")
        print_info("4. Try the Training Simulator to learn about different scam types")
    else:
        print(f"\n{Colors.WARNING}{Colors.BOLD}⚠ Some tests failed. Please check the errors above.{Colors.ENDC}")

if __name__ == "__main__":
    main()
