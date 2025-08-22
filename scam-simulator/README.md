# 🛡️ Scam Awareness Platform

A comprehensive educational platform featuring two powerful tools to help users identify and avoid scams, misinformation, and digital manipulation.

## 🎯 Features

### 1. Scam Awareness Simulator
An interactive educational tool where users practice identifying scam red flags through realistic scenarios.

- **Three Personas**: Senior Citizen, Student, and Mid-age Parents
- **Realistic Scam Scenarios**: Each persona has tailored scam scenarios based on common targeting patterns
- **Interactive Learning**: Click on red flags to identify scam indicators
- **Scoring System**: Points awarded for correctly identifying red flags
- **Educational Feedback**: Learn why certain elements are red flags after each scenario
- **Final Grade**: Get a comprehensive score and grade at the end
- **Awareness Tips**: Receive practical tips to stay safe from scams

### 2. Content Authenticity Analyzer 🔍
AI-powered tool to analyze digital content and detect misinformation, scams, and deepfakes.

- **Multi-Modal Analysis**: Analyze text, URLs, images, or combinations
- **Dual AI Engine**: 
  - Text analysis for misinformation and scam patterns
  - Image analysis for deepfake detection and manipulation
- **URL Security Check**: Domain reputation, SSL validation, phishing detection
- **Authenticity Score**: Easy-to-understand 0-100 score
- **Detailed Reports**: Risk indicators, manipulation techniques, recommendations
- **Real-time Analysis**: Powered by Google's Gemini AI

## Personas and Scenarios

### 👴 Senior Citizen
- Tech Support Scams
- Medicare Card Scams
- Grandparent Emergency Scams

### 🎓 Student
- Fake Scholarship Offers
- Work-from-Home Job Scams
- Rental Property Scams

### 👨‍👩‍👧 Mid-age Parents
- Cryptocurrency Investment Scams
- Fake Charity Scams
- IRS Identity Theft Scams

## Installation & Setup

### Prerequisites
- Python 3.7 or higher
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Backend Setup

1. Navigate to the backend directory:
```bash
cd scam-simulator/backend
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
```

3. Activate the virtual environment:
- On Windows:
```bash
venv\Scripts\activate
```
- On macOS/Linux:
```bash
source venv/bin/activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

Note: The requirements include:
- Flask & Flask-CORS for the web server
- Google Generative AI for content analysis
- Pillow for image processing
- python-whois & validators for URL analysis
- Additional security analysis tools

5. Run the Flask server:
```bash
python app.py
```

The backend will start on `http://localhost:5000`

### Frontend Setup

1. Open a new terminal and navigate to the frontend directory:
```bash
cd scam-simulator/frontend
```

2. Open the desired tool in your web browser:
- **Scam Simulator**: Open `index.html`
- **Content Analyzer**: Open `analyzer.html`

You can simply double-click the files, or use a local server (recommended):
```bash
# If you have Python installed:
python -m http.server 8080

# Or if you have Node.js installed:
npx http-server -p 8080
```

Then navigate to:
- Scam Simulator: `http://localhost:8080/index.html`
- Content Analyzer: `http://localhost:8080/analyzer.html`

## How to Use

### Scam Simulator
1. **Select a Persona**: Choose from Senior Citizen, Student, or Mid-age Parents
2. **Read the Scenario**: Each scenario presents a realistic scam attempt
3. **Identify Red Flags**: Click on elements you think are warning signs of a scam
4. **Submit Your Answer**: Click "Submit Answer" when you've selected all red flags
5. **Review Feedback**: Learn which flags you identified correctly and which you missed
6. **Continue**: Move to the next scenario or view your final score
7. **Get Your Grade**: Receive a final grade based on your performance

### Content Analyzer
1. **Choose Analysis Type**: 
   - Text Analysis: Paste articles, emails, SMS messages
   - URL Analysis: Enter suspicious links
   - Image Analysis: Upload images to check for deepfakes
   - Combined Analysis: Analyze multiple inputs together
2. **Input Content**: Provide the content you want to analyze
3. **Run Analysis**: Click the analyze button
4. **Review Results**: 
   - Check the authenticity score (0-100)
   - Read the verdict and confidence level
   - Review detailed risk indicators
   - Follow safety recommendations
5. **Take Action**: Download report, share results, or analyze new content

## Scoring System

- Each red flag has different point values based on importance
- Points are awarded for correctly identified red flags
- Points are deducted for incorrectly selecting safe elements
- Final grade is calculated as a percentage:
  - A: 90-100% - Excellent awareness
  - B: 80-89% - Good understanding
  - C: 70-79% - Fair knowledge
  - D: 60-69% - Needs improvement
  - F: Below 60% - High risk, needs education

## Educational Value

This simulator helps users:
- Recognize common scam patterns
- Understand psychological tactics used by scammers
- Learn specific red flags for different types of scams
- Build confidence in identifying suspicious communications
- Develop a healthy skepticism for unsolicited offers

## Technical Stack

- **Backend**: Python Flask with CORS support
- **AI Integration**: Google Gemini API for content analysis
- **Frontend**: Vanilla HTML, CSS, and JavaScript
- **Styling**: Custom CSS with responsive design
- **Security Analysis**: Link-Sentinel integration for URL checking
- **API**: RESTful API for all functionality

## API Endpoints

### Scam Simulator
- `GET /api/personas` - Get available personas
- `GET /api/scenarios/<persona>` - Get scenarios for a persona
- `POST /api/check-answer` - Validate red flag selections
- `GET /api/score/<session_id>` - Get final score
- `POST /api/reset/<session_id>` - Reset session

### Content Analyzer
- `POST /api/analyze/text` - Analyze text for authenticity
- `POST /api/analyze/image` - Detect deepfakes and image manipulation
- `POST /api/analyze/url` - Check URL security and content
- `POST /api/analyze/combined` - Perform multi-modal analysis

## Future Enhancements

### Scam Simulator
- Add more scenarios for each persona
- Include multimedia content (audio for phone scams)
- Add difficulty levels
- Create a leaderboard system
- Add more personas (teenagers, business owners, etc.)

### Content Analyzer
- Real-time website monitoring
- Browser extension for instant analysis
- Batch processing for multiple files
- Advanced deepfake detection algorithms
- Social media integration
- Blockchain verification for authentic content

### Platform-wide
- User accounts to track progress and history
- Multi-language support
- Mobile applications
- API for third-party integration
- Machine learning model improvements

## Contributing

Feel free to contribute by:
- Adding new scam scenarios
- Improving the UI/UX
- Adding new features
- Reporting bugs
- Suggesting improvements

## License

This educational tool is provided for learning purposes to help people stay safe from scams.

## Disclaimer

This simulator is for educational purposes only. The scenarios presented are fictional but based on real scam patterns. Always verify suspicious communications through official channels.

## Stay Safe!

Remember:
- Never give personal information to unsolicited contacts
- Verify requests independently
- If it seems too good to be true, it probably is
- Trust your instincts
- Report scams to authorities

---

**Built with ❤️ to help people stay safe online**
