// API Configuration
const API_URL = 'http://localhost:5000/api';

// Application State
let currentState = {
    sessionId: generateSessionId(),
    selectedPersona: null,
    scenarios: [],
    currentScenarioIndex: 0,
    selectedFlags: new Set(),
    results: []
};

// Generate unique session ID
function generateSessionId() {
    return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

// Screen Management
function showScreen(screenId) {
    document.querySelectorAll('.screen').forEach(screen => {
        screen.classList.remove('active');
    });
    document.getElementById(screenId).classList.add('active');
}

// Loading Management
function showLoading() {
    document.getElementById('loading-overlay').classList.add('active');
}

function hideLoading() {
    document.getElementById('loading-overlay').classList.remove('active');
}

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
    initializePersonaSelection();
    setupEventListeners();
});

// Setup Event Listeners
function setupEventListeners() {
    // Persona Selection
    document.querySelectorAll('.persona-card').forEach(card => {
        card.addEventListener('click', function() {
            const persona = this.dataset.persona;
            selectPersona(persona);
        });
        
        const button = card.querySelector('.btn-select');
        button.addEventListener('click', function(e) {
            e.stopPropagation();
            const persona = card.dataset.persona;
            selectPersona(persona);
        });
    });

    // Submit Flags Button
    document.getElementById('submit-flags').addEventListener('click', submitAnswer);

    // Next Scenario Button
    document.getElementById('next-scenario').addEventListener('click', nextScenario);

    // Restart Button
    document.getElementById('restart-btn').addEventListener('click', restart);

    // Share Button
    document.getElementById('share-btn').addEventListener('click', shareScore);
}

// Initialize Persona Selection
async function initializePersonaSelection() {
    try {
        showLoading();
        const response = await fetch(`${API_URL}/personas`);
        const personas = await response.json();
        hideLoading();
        
        // Personas are already displayed in HTML, but we could update them dynamically here if needed
    } catch (error) {
        console.error('Error loading personas:', error);
        hideLoading();
        alert('Error loading personas. Please make sure the backend server is running.');
    }
}

// Select Persona and Load Scenarios
async function selectPersona(persona) {
    try {
        showLoading();
        currentState.selectedPersona = persona;
        
        // Fetch scenarios for selected persona
        const response = await fetch(`${API_URL}/scenarios/${persona}`);
        if (!response.ok) {
            throw new Error('Failed to load scenarios');
        }
        
        currentState.scenarios = await response.json();
        currentState.currentScenarioIndex = 0;
        currentState.results = [];
        
        hideLoading();
        
        // Load first scenario
        loadScenario(0);
        showScreen('scenario-screen');
    } catch (error) {
        console.error('Error loading scenarios:', error);
        hideLoading();
        alert('Error loading scenarios. Please try again.');
    }
}

// Load Scenario
function loadScenario(index) {
    if (index >= currentState.scenarios.length) {
        showFinalScore();
        return;
    }
    
    const scenario = currentState.scenarios[index];
    currentState.selectedFlags = new Set();
    
    // Update progress bar
    const progress = ((index + 1) / currentState.scenarios.length) * 100;
    document.getElementById('progress-fill').style.width = progress + '%';
    document.getElementById('progress-text').textContent = `Scenario ${index + 1} of ${currentState.scenarios.length}`;
    
    // Update scenario content
    document.getElementById('scenario-title').textContent = scenario.title;
    document.getElementById('scenario-description').textContent = scenario.description;
    document.getElementById('message-body').textContent = scenario.content.message;
    
    // Update scenario type icon
    const typeIcons = {
        'phone_call': '📞',
        'email': '📧',
        'text_message': '💬',
        'social_media': '📱',
        'online_listing': '🌐',
        'voicemail': '📼'
    };
    
    const typeLabels = {
        'phone_call': 'Phone Call',
        'email': 'Email',
        'text_message': 'Text Message',
        'social_media': 'Social Media',
        'online_listing': 'Online Listing',
        'voicemail': 'Voicemail'
    };
    
    document.querySelector('.type-icon').textContent = typeIcons[scenario.type] || '📄';
    document.querySelector('.type-text').textContent = typeLabels[scenario.type] || 'Message';
    document.getElementById('message-type-label').textContent = typeLabels[scenario.type] || 'Message';
    
    // Create red flags and safe elements buttons
    const flagsContainer = document.getElementById('red-flags-container');
    flagsContainer.innerHTML = '';
    
    // Combine red flags and safe elements
    const allElements = [
        ...scenario.content.red_flags.map(flag => ({...flag, isRedFlag: true})),
        ...scenario.content.safe_elements.map(elem => ({...elem, isRedFlag: false, points: 0}))
    ];
    
    // Shuffle elements
    allElements.sort(() => Math.random() - 0.5);
    
    // Create buttons for each element
    allElements.forEach(element => {
        const flagDiv = document.createElement('div');
        flagDiv.className = 'flag-item';
        flagDiv.dataset.flagId = element.id;
        flagDiv.dataset.isRedFlag = element.isRedFlag;
        
        flagDiv.innerHTML = `
            <div class="flag-text">${element.text}</div>
            ${element.isRedFlag ? `<span class="flag-points">${element.points} points</span>` : ''}
        `;
        
        flagDiv.addEventListener('click', function() {
            toggleFlag(element.id, this);
        });
        
        flagsContainer.appendChild(flagDiv);
    });
    
    // Reset submit button
    document.getElementById('submit-flags').disabled = true;
    document.getElementById('selected-count').textContent = '0';
}

// Toggle Flag Selection
function toggleFlag(flagId, element) {
    if (currentState.selectedFlags.has(flagId)) {
        currentState.selectedFlags.delete(flagId);
        element.classList.remove('selected');
    } else {
        currentState.selectedFlags.add(flagId);
        element.classList.add('selected');
    }
    
    // Update selected count
    const count = currentState.selectedFlags.size;
    document.getElementById('selected-count').textContent = count;
    
    // Enable/disable submit button
    document.getElementById('submit-flags').disabled = count === 0;
}

// Submit Answer
async function submitAnswer() {
    try {
        showLoading();
        
        const scenario = currentState.scenarios[currentState.currentScenarioIndex];
        const selectedArray = Array.from(currentState.selectedFlags);
        
        const response = await fetch(`${API_URL}/check-answer`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: currentState.sessionId,
                scenario_id: scenario.id,
                selected_flags: selectedArray
            })
        });
        
        const result = await response.json();
        currentState.results.push(result);
        
        hideLoading();
        showFeedback(result, scenario);
        
    } catch (error) {
        console.error('Error submitting answer:', error);
        hideLoading();
        alert('Error submitting answer. Please try again.');
    }
}

// Show Feedback
function showFeedback(result, scenario) {
    // Update score
    document.getElementById('feedback-score').textContent = result.points_earned;
    document.getElementById('feedback-max').textContent = `/ ${result.total_possible}`;
    
    // Show correct selections
    const correctList = document.getElementById('correct-flags');
    correctList.innerHTML = '';
    result.correct_selections.forEach(flagId => {
        const flag = scenario.content.red_flags.find(f => f.id === flagId);
        if (flag) {
            const li = document.createElement('li');
            li.textContent = `${flag.text} (${flag.points} points)`;
            correctList.appendChild(li);
        }
    });
    
    // Show if no correct selections
    if (result.correct_selections.length === 0) {
        const li = document.createElement('li');
        li.textContent = 'None';
        li.style.color = '#999';
        correctList.appendChild(li);
    }
    
    // Show missed flags
    const missedList = document.getElementById('missed-flags');
    missedList.innerHTML = '';
    result.missed_flags.forEach(flagId => {
        const flag = scenario.content.red_flags.find(f => f.id === flagId);
        if (flag) {
            const li = document.createElement('li');
            li.textContent = `${flag.text} (${flag.points} points)`;
            missedList.appendChild(li);
        }
    });
    
    // Show if no missed flags
    if (result.missed_flags.length === 0) {
        const li = document.createElement('li');
        li.textContent = 'None - Great job!';
        li.style.color = '#4caf50';
        missedList.appendChild(li);
    }
    
    // Show wrong selections
    const wrongList = document.getElementById('wrong-flags');
    wrongList.innerHTML = '';
    result.wrong_selections.forEach(elemId => {
        const elem = scenario.content.safe_elements.find(e => e.id === elemId);
        if (elem) {
            const li = document.createElement('li');
            li.textContent = `${elem.text} (-10 points)`;
            wrongList.appendChild(li);
        }
    });
    
    // Show if no wrong selections
    if (result.wrong_selections.length === 0) {
        const li = document.createElement('li');
        li.textContent = 'None - Good judgment!';
        li.style.color = '#4caf50';
        wrongList.appendChild(li);
    }
    
    // Show education content
    document.getElementById('education-content').textContent = result.education;
    
    // Update button text
    const nextBtn = document.getElementById('next-scenario');
    if (currentState.currentScenarioIndex === currentState.scenarios.length - 1) {
        nextBtn.textContent = 'View Final Score';
    } else {
        nextBtn.textContent = 'Next Scenario';
    }
    
    showScreen('feedback-screen');
}

// Next Scenario
function nextScenario() {
    currentState.currentScenarioIndex++;
    
    if (currentState.currentScenarioIndex >= currentState.scenarios.length) {
        showFinalScore();
    } else {
        loadScenario(currentState.currentScenarioIndex);
        showScreen('scenario-screen');
    }
}

// Show Final Score
async function showFinalScore() {
    try {
        showLoading();
        
        const response = await fetch(`${API_URL}/score/${currentState.sessionId}`);
        const score = await response.json();
        
        hideLoading();
        
        // Update grade circle
        document.getElementById('grade-letter').textContent = score.grade;
        document.getElementById('grade-percentage').textContent = score.percentage + '%';
        
        // Update grade circle color based on grade
        const gradeCircle = document.getElementById('grade-circle');
        gradeCircle.style.background = getGradeColor(score.grade);
        
        // Update stats
        document.getElementById('total-score').textContent = score.total_score;
        document.getElementById('max-possible').textContent = score.max_score;
        document.getElementById('scenarios-completed').textContent = score.scenarios_completed;
        
        // Update message
        document.getElementById('final-message').textContent = score.message;
        
        showScreen('final-score-screen');
        
    } catch (error) {
        console.error('Error getting final score:', error);
        hideLoading();
        alert('Error calculating final score.');
    }
}

// Get Grade Color
function getGradeColor(grade) {
    const colors = {
        'A': 'linear-gradient(135deg, #4caf50 0%, #45a049 100%)',
        'B': 'linear-gradient(135deg, #2196f3 0%, #1976d2 100%)',
        'C': 'linear-gradient(135deg, #ff9800 0%, #f57c00 100%)',
        'D': 'linear-gradient(135deg, #ff5722 0%, #d84315 100%)',
        'F': 'linear-gradient(135deg, #f44336 0%, #c62828 100%)'
    };
    return colors[grade] || colors['C'];
}

// Restart Application
async function restart() {
    try {
        // Reset session on backend
        await fetch(`${API_URL}/reset/${currentState.sessionId}`, {
            method: 'POST'
        });
        
        // Reset state
        currentState = {
            sessionId: generateSessionId(),
            selectedPersona: null,
            scenarios: [],
            currentScenarioIndex: 0,
            selectedFlags: new Set(),
            results: []
        };
        
        showScreen('persona-selection');
        
    } catch (error) {
        console.error('Error resetting:', error);
        // Continue with reset even if backend fails
        showScreen('persona-selection');
    }
}

// Share Score
function shareScore() {
    const score = document.getElementById('grade-percentage').textContent;
    const grade = document.getElementById('grade-letter').textContent;
    
    const shareText = `I scored ${score} (Grade: ${grade}) on the Scam Awareness Simulator! Test your scam detection skills and stay safe online. 🛡️`;
    
    // Check if Web Share API is available
    if (navigator.share) {
        navigator.share({
            title: 'Scam Awareness Simulator Score',
            text: shareText
        }).catch(err => console.log('Error sharing:', err));
    } else {
        // Fallback: Copy to clipboard
        navigator.clipboard.writeText(shareText).then(() => {
            alert('Score copied to clipboard! You can now paste it to share.');
        }).catch(err => {
            console.error('Error copying to clipboard:', err);
            alert('Unable to share score. Please try again.');
        });
    }
}
