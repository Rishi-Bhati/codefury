// API Configuration
const API_URL = 'http://localhost:5000/api';

// Application State
let currentUser = null;
let authToken = null;
let currentInputType = 'text';
let uploadedImage = null;
let combinedImage = null;

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
    setupEventListeners();
    checkAuthStatus();
});

function initializeApp() {
    // Check for stored auth token
    authToken = localStorage.getItem('authToken');
    if (authToken) {
        validateToken();
    }
}

function setupEventListeners() {
    // Tab Navigation
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.addEventListener('click', () => switchTab(tab.dataset.tab));
    });

    // Input Type Selection
    document.querySelectorAll('.input-type-btn').forEach(btn => {
        btn.addEventListener('click', () => switchInputType(btn.dataset.type));
    });

    // Auth Button
    document.getElementById('auth-btn').addEventListener('click', showAuthModal);
    document.getElementById('logout-btn').addEventListener('click', logout);

    // Analyze Button
    document.getElementById('analyze-btn').addEventListener('click', analyzeContent);

    // Image Upload
    const imageDropZone = document.getElementById('image-drop-zone');
    const imageFile = document.getElementById('image-file');
    
    imageDropZone.addEventListener('click', () => imageFile.click());
    imageFile.addEventListener('change', handleImageUpload);
    
    // Drag and Drop
    imageDropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        imageDropZone.style.borderColor = '#6366f1';
    });
    
    imageDropZone.addEventListener('dragleave', () => {
        imageDropZone.style.borderColor = '#e5e7eb';
    });
    
    imageDropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        imageDropZone.style.borderColor = '#e5e7eb';
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleImageFile(files[0]);
        }
    });

    // Combined Image Upload
    const combinedImageZone = document.getElementById('combined-image-zone');
    const combinedImageFile = document.getElementById('combined-image-file');
    
    combinedImageZone.addEventListener('click', () => combinedImageFile.click());
    combinedImageFile.addEventListener('change', handleCombinedImageUpload);
}

// Tab Switching
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.tab === tabName);
    });
    
    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.toggle('active', content.id === `${tabName}-tab`);
    });
    
    // Load history if switching to history tab
    if (tabName === 'history' && currentUser) {
        loadHistory();
    }
}

// Input Type Switching
function switchInputType(type) {
    currentInputType = type;
    
    // Update buttons
    document.querySelectorAll('.input-type-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.type === type);
    });
    
    // Update input areas
    document.querySelectorAll('.input-area').forEach(area => {
        area.classList.toggle('active', area.id === `${type}-input`);
    });
}

// Authentication Functions
async function checkAuthStatus() {
    if (authToken) {
        try {
            const response = await fetch(`${API_URL}/auth/profile`, {
                headers: {
                    'Authorization': `Bearer ${authToken}`
                }
            });
            
            if (response.ok) {
                const profile = await response.json();
                setCurrentUser(profile);
            } else {
                clearAuth();
            }
        } catch (error) {
            console.error('Auth check failed:', error);
            clearAuth();
        }
    }
}

async function validateToken() {
    try {
        const response = await fetch(`${API_URL}/auth/profile`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (response.ok) {
            const profile = await response.json();
            setCurrentUser(profile);
        } else {
            clearAuth();
        }
    } catch (error) {
        clearAuth();
    }
}

function setCurrentUser(user) {
    currentUser = user;
    document.getElementById('auth-btn').classList.add('hidden');
    document.getElementById('user-menu').classList.remove('hidden');
    document.querySelector('.user-name').textContent = user.username || user.email;
}

function clearAuth() {
    currentUser = null;
    authToken = null;
    localStorage.removeItem('authToken');
    document.getElementById('auth-btn').classList.remove('hidden');
    document.getElementById('user-menu').classList.add('hidden');
}

function showAuthModal() {
    document.getElementById('auth-modal').classList.remove('hidden');
}

function closeAuthModal() {
    document.getElementById('auth-modal').classList.add('hidden');
    clearAuthMessage();
}

function switchToSignUp() {
    document.getElementById('auth-title').textContent = 'Sign Up';
    document.getElementById('signin-form').classList.add('hidden');
    document.getElementById('signup-form').classList.remove('hidden');
    clearAuthMessage();
}

function switchToSignIn() {
    document.getElementById('auth-title').textContent = 'Sign In';
    document.getElementById('signup-form').classList.add('hidden');
    document.getElementById('signin-form').classList.remove('hidden');
    clearAuthMessage();
}

function showAuthMessage(message, isError = false) {
    const messageEl = document.getElementById('auth-message');
    messageEl.textContent = message;
    messageEl.className = `auth-message ${isError ? 'error' : 'success'}`;
}

function clearAuthMessage() {
    const messageEl = document.getElementById('auth-message');
    messageEl.textContent = '';
    messageEl.className = 'auth-message';
}

async function signIn() {
    const username = document.getElementById('signin-username').value;
    const password = document.getElementById('signin-password').value;
    
    if (!username || !password) {
        showAuthMessage('Please fill in all fields', true);
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                username_or_email: username,
                password: password
            })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            authToken = data.token;
            localStorage.setItem('authToken', authToken);
            setCurrentUser(data.user);
            closeAuthModal();
        } else {
            showAuthMessage(data.error || 'Login failed', true);
        }
    } catch (error) {
        showAuthMessage('Network error. Please try again.', true);
    }
}

async function signUp() {
    const username = document.getElementById('signup-username').value;
    const email = document.getElementById('signup-email').value;
    const fullName = document.getElementById('signup-fullname').value;
    const password = document.getElementById('signup-password').value;
    const confirmPassword = document.getElementById('signup-confirm').value;
    
    if (!username || !email || !password) {
        showAuthMessage('Please fill in required fields', true);
        return;
    }
    
    if (password !== confirmPassword) {
        showAuthMessage('Passwords do not match', true);
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/auth/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                username: username,
                email: email,
                full_name: fullName,
                password: password
            })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            showAuthMessage('Registration successful! Please sign in.', false);
            setTimeout(() => switchToSignIn(), 2000);
        } else {
            showAuthMessage(data.error || 'Registration failed', true);
        }
    } catch (error) {
        showAuthMessage('Network error. Please try again.', true);
    }
}

async function logout() {
    try {
        await fetch(`${API_URL}/auth/logout`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
    } catch (error) {
        console.error('Logout error:', error);
    }
    
    clearAuth();
}

// Content Analysis Functions
async function analyzeContent() {
    const loadingOverlay = document.getElementById('loading-overlay');
    loadingOverlay.classList.remove('hidden');
    
    try {
        let result;
        
        switch (currentInputType) {
            case 'text':
                result = await analyzeText();
                break;
            case 'url':
                result = await analyzeURL();
                break;
            case 'image':
                result = await analyzeImage();
                break;
            case 'combined':
                result = await analyzeCombined();
                break;
        }
        
        if (result) {
            displayResults(result);
        }
    } catch (error) {
        console.error('Analysis error:', error);
        alert('Analysis failed. Please try again.');
    } finally {
        loadingOverlay.classList.add('hidden');
    }
}

async function analyzeText() {
    const text = document.getElementById('text-content').value;
    
    if (!text) {
        alert('Please enter text to analyze');
        return null;
    }
    
    const response = await fetch(`${API_URL}/analyze/text`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(authToken && { 'Authorization': `Bearer ${authToken}` })
        },
        body: JSON.stringify({ text })
    });
    
    return await response.json();
}

async function analyzeURL() {
    const url = document.getElementById('url-content').value;
    
    if (!url) {
        alert('Please enter a URL to analyze');
        return null;
    }
    
    const response = await fetch(`${API_URL}/analyze/url`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(authToken && { 'Authorization': `Bearer ${authToken}` })
        },
        body: JSON.stringify({ url })
    });
    
    return await response.json();
}

async function analyzeImage() {
    if (!uploadedImage) {
        alert('Please upload an image to analyze');
        return null;
    }
    
    const response = await fetch(`${API_URL}/analyze/image`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(authToken && { 'Authorization': `Bearer ${authToken}` })
        },
        body: JSON.stringify({ image: uploadedImage })
    });
    
    return await response.json();
}

async function analyzeCombined() {
    const text = document.getElementById('combined-text').value;
    const url = document.getElementById('combined-url').value;
    
    if (!text && !url && !combinedImage) {
        alert('Please provide at least one type of content to analyze');
        return null;
    }
    
    const response = await fetch(`${API_URL}/analyze/combined`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(authToken && { 'Authorization': `Bearer ${authToken}` })
        },
        body: JSON.stringify({
            text: text || null,
            url: url || null,
            image: combinedImage || null
        })
    });
    
    return await response.json();
}

// Image Handling
function handleImageUpload(event) {
    const file = event.target.files[0];
    if (file) {
        handleImageFile(file);
    }
}

function handleImageFile(file) {
    if (file.size > 10 * 1024 * 1024) {
        alert('Image size must be less than 10MB');
        return;
    }
    
    const reader = new FileReader();
    reader.onload = (e) => {
        uploadedImage = e.target.result;
        displayImagePreview(e.target.result);
    };
    reader.readAsDataURL(file);
}

function displayImagePreview(dataUrl) {
    const preview = document.getElementById('image-preview');
    const uploadPrompt = document.querySelector('.upload-prompt');
    
    preview.src = dataUrl;
    preview.classList.remove('hidden');
    uploadPrompt.classList.add('hidden');
}

function handleCombinedImageUpload(event) {
    const file = event.target.files[0];
    if (file) {
        if (file.size > 10 * 1024 * 1024) {
            alert('Image size must be less than 10MB');
            return;
        }
        
        const reader = new FileReader();
        reader.onload = (e) => {
            combinedImage = e.target.result;
            document.querySelector('#combined-image-zone span').textContent = '✓ Image uploaded';
        };
        reader.readAsDataURL(file);
    }
}

// Results Display
function displayResults(result) {
    const resultsSection = document.getElementById('results-section');
    resultsSection.classList.remove('hidden');
    
    // Display score
    const score = result.authenticity_score || result.overall_authenticity_score || 0;
    document.getElementById('score-value').textContent = Math.round(score);
    
    // Display verdict
    const verdictEl = document.getElementById('verdict');
    const verdict = result.verdict || result.final_verdict || 'Analysis Complete';
    verdictEl.textContent = verdict;
    
    // Set verdict color
    if (score >= 70) {
        verdictEl.className = 'verdict authentic';
    } else if (score >= 40) {
        verdictEl.className = 'verdict questionable';
    } else {
        verdictEl.className = 'verdict fraudulent';
    }
    
    // Display risk indicators
    const riskList = document.getElementById('risk-list');
    riskList.innerHTML = '';
    
    const risks = result.risk_indicators || result.combined_risk_indicators || [];
    if (risks.length > 0) {
        risks.forEach(risk => {
            const li = document.createElement('li');
            li.textContent = risk;
            riskList.appendChild(li);
        });
    } else {
        const li = document.createElement('li');
        li.textContent = 'No significant risks detected';
        li.style.borderLeftColor = '#10b981';
        riskList.appendChild(li);
    }
    
    // Display recommendations
    const recommendationsList = document.getElementById('recommendations-list');
    recommendationsList.innerHTML = '';
    
    const recommendations = result.recommendations || [];
    if (recommendations.length > 0) {
        recommendations.forEach(rec => {
            const li = document.createElement('li');
            li.textContent = rec;
            recommendationsList.appendChild(li);
        });
    } else {
        const li = document.createElement('li');
        li.textContent = 'Content appears to be authentic. Always verify important information independently.';
        recommendationsList.appendChild(li);
    }
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

function closeResults() {
    document.getElementById('results-section').classList.add('hidden');
}

// Clear Functions
function clearText() {
    document.getElementById('text-content').value = '';
}

function clearURL() {
    document.getElementById('url-content').value = '';
}

function clearImage() {
    uploadedImage = null;
    document.getElementById('image-file').value = '';
    document.getElementById('image-preview').classList.add('hidden');
    document.querySelector('.upload-prompt').classList.remove('hidden');
}

function clearCombined() {
    document.getElementById('combined-text').value = '';
    document.getElementById('combined-url').value = '';
    document.getElementById('combined-image-file').value = '';
    document.querySelector('#combined-image-zone span').textContent = 'Click to upload image';
    combinedImage = null;
}

// Example Content
function loadTextExample() {
    const exampleText = `URGENT: Your account has been compromised!

Dear Valued Customer,

We have detected suspicious activity on your account. Multiple unauthorized login attempts were made from an unknown location.

To secure your account immediately:
1. Click here to verify your identity
2. Update your password
3. Confirm your payment information

If you don't act within 24 hours, your account will be permanently suspended.

Click this link now: http://bit.ly/secure-account-verify

Thank you for your immediate attention to this matter.

Security Team`;
    
    document.getElementById('text-content').value = exampleText;
}

function loadURLExample() {
    document.getElementById('url-content').value = 'http://amaz0n-security.tk/verify-account';
}

// History Functions
async function loadHistory() {
    if (!authToken) return;
    
    try {
        const response = await fetch(`${API_URL}/user/history`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (response.ok) {
            const history = await response.json();
            displayHistory(history);
        }
    } catch (error) {
        console.error('Failed to load history:', error);
    }
}

function displayHistory(history) {
    const historyList = document.getElementById('history-list');
    
    if (!history || history.length === 0) {
        historyList.innerHTML = '<p class="no-history">No analysis history yet</p>';
        return;
    }
    
    historyList.innerHTML = history.map(item => `
        <div class="history-item">
            <div class="history-header">
                <span class="history-type">${item.analysis_type}</span>
                <span class="history-date">${new Date(item.created_at).toLocaleDateString()}</span>
            </div>
            <div class="history-preview">${item.content_preview}</div>
            <div class="history-score">Score: ${item.result?.authenticity_score || 'N/A'}</div>
        </div>
    `).join('');
}
