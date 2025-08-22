import json
from typing import List, Dict, Any

# Define personas
PERSONAS = {
    "senior_citizen": {
        "id": "senior_citizen",
        "name": "Senior Citizen",
        "description": "Scenarios targeting elderly individuals",
        "icon": "👴"
    },
    "student": {
        "id": "student",
        "name": "Student",
        "description": "Scenarios targeting young students",
        "icon": "🎓"
    },
    "mid_age_parents": {
        "id": "mid_age_parents",
        "name": "Mid-age Parents",
        "description": "Scenarios targeting working parents",
        "icon": "👨‍👩‍👧"
    }
}

# Define scam scenarios for each persona
SCENARIOS = {
    "senior_citizen": [
        {
            "id": "sc_tech_support",
            "title": "Tech Support Scam",
            "type": "phone_call",
            "description": "You receive a phone call from someone claiming to be from Microsoft...",
            "content": {
                "message": "Hello, this is John from Microsoft Technical Support. We've detected a serious virus on your computer that's stealing your personal information. I need to help you fix this immediately.",
                "red_flags": [
                    {"id": "unsolicited", "text": "Unsolicited call claiming urgent computer problems", "points": 20},
                    {"id": "pressure", "text": "Creating urgency and fear about data theft", "points": 20},
                    {"id": "remote_access", "text": "Asking for remote access to your computer", "points": 25},
                    {"id": "payment", "text": "Requesting payment for 'fixing' the issue", "points": 25},
                    {"id": "generic", "text": "Using generic greetings, not knowing your name", "points": 10}
                ],
                "safe_elements": [
                    {"id": "company", "text": "Mentioning a real company (Microsoft)"},
                    {"id": "polite", "text": "Polite tone of voice"}
                ]
            },
            "education": "Microsoft and other tech companies never make unsolicited phone calls about computer problems. Never give remote access to unknown callers."
        },
        {
            "id": "sc_medicare",
            "title": "Medicare Card Scam",
            "type": "email",
            "description": "An email about your Medicare card needing updates...",
            "content": {
                "message": "Dear Medicare Beneficiary,\n\nYour Medicare card needs to be updated immediately to continue receiving benefits. Click here to verify your information and receive your new card. Failure to update within 48 hours will result in loss of coverage.\n\nSincerely,\nMedicare Services",
                "red_flags": [
                    {"id": "generic_greeting", "text": "Generic greeting not using your name", "points": 15},
                    {"id": "urgent_deadline", "text": "48-hour deadline creating false urgency", "points": 20},
                    {"id": "threat", "text": "Threatening loss of benefits", "points": 25},
                    {"id": "suspicious_link", "text": "Suspicious link to 'verify' information", "points": 25},
                    {"id": "personal_info", "text": "Asking to verify personal information online", "points": 15}
                ],
                "safe_elements": [
                    {"id": "medicare_mention", "text": "Mentions Medicare"},
                    {"id": "formal_tone", "text": "Uses formal language"}
                ]
            },
            "education": "Medicare will never threaten to cancel your benefits or ask you to verify information through email. Always contact Medicare directly through official channels."
        },
        {
            "id": "sc_grandparent",
            "title": "Grandparent Scam",
            "type": "phone_call",
            "description": "A call from someone claiming to be your grandchild in trouble...",
            "content": {
                "message": "Grandma? It's me. I'm in trouble and I need your help. I was in a car accident and I'm at the police station. Please don't tell Mom and Dad - they'll be so angry. I need $3,000 for bail money. Can you wire it to me? Please hurry!",
                "red_flags": [
                    {"id": "vague_identity", "text": "Doesn't say their name, just 'It's me'", "points": 20},
                    {"id": "secrecy", "text": "Asking not to tell other family members", "points": 25},
                    {"id": "wire_transfer", "text": "Requesting money via wire transfer", "points": 25},
                    {"id": "emotional_manipulation", "text": "Playing on emotions and fear", "points": 20},
                    {"id": "urgent_money", "text": "Urgent request for large sum of money", "points": 10}
                ],
                "safe_elements": [
                    {"id": "family_reference", "text": "References family relationship"},
                    {"id": "plausible_scenario", "text": "Car accident is a plausible scenario"}
                ]
            },
            "education": "Always verify by calling the grandchild directly at their known number. Scammers use emotional manipulation and urgency to prevent logical thinking."
        }
    ],
    "student": [
        {
            "id": "st_scholarship",
            "title": "Fake Scholarship Offer",
            "type": "email",
            "description": "An email about winning a scholarship you didn't apply for...",
            "content": {
                "message": "Congratulations! You've been selected for the National Student Excellence Scholarship worth $10,000! To claim your scholarship, we need a processing fee of $250. This is a limited time offer - respond within 24 hours or the scholarship will be given to another student. Click here to secure your scholarship now!",
                "red_flags": [
                    {"id": "upfront_fee", "text": "Asking for money to receive a scholarship", "points": 30},
                    {"id": "unsolicited_win", "text": "Won something you didn't apply for", "points": 25},
                    {"id": "time_pressure", "text": "24-hour deadline to create urgency", "points": 15},
                    {"id": "too_good", "text": "Unusually high amount for unknown scholarship", "points": 15},
                    {"id": "vague_organization", "text": "Vague organization name", "points": 15}
                ],
                "safe_elements": [
                    {"id": "congratulations", "text": "Congratulatory tone"},
                    {"id": "scholarship_amount", "text": "Specific scholarship amount mentioned"}
                ]
            },
            "education": "Legitimate scholarships never require upfront payment. Always verify scholarship offers through your school's financial aid office."
        },
        {
            "id": "st_job_scam",
            "title": "Work-from-Home Job Scam",
            "type": "text_message",
            "description": "A text about an amazing job opportunity...",
            "content": {
                "message": "Hi! I saw your resume online. We have an immediate opening for a part-time position: $500/week for just 5 hours of work from home! No experience needed. Just need you to receive and forward packages. Interested? Reply YES to get started immediately!",
                "red_flags": [
                    {"id": "too_good_pay", "text": "$500 for 5 hours is unrealistic pay", "points": 20},
                    {"id": "package_forwarding", "text": "Package forwarding is often illegal reshipping", "points": 30},
                    {"id": "no_experience", "text": "High pay with no experience required", "points": 15},
                    {"id": "unsolicited_text", "text": "Unsolicited job offer via text", "points": 20},
                    {"id": "immediate_start", "text": "Pushing for immediate response", "points": 15}
                ],
                "safe_elements": [
                    {"id": "part_time", "text": "Mentions part-time work"},
                    {"id": "work_from_home", "text": "Remote work option"}
                ]
            },
            "education": "Package forwarding schemes often involve stolen goods. Legitimate employers don't recruit via unsolicited texts or offer high pay for minimal work."
        },
        {
            "id": "st_rental",
            "title": "Rental Property Scam",
            "type": "online_listing",
            "description": "An amazing apartment listing that seems perfect...",
            "content": {
                "message": "Beautiful 2-bedroom apartment near campus - Only $400/month! I'm currently overseas for work, so I can't show the apartment in person. To secure it, send the first month's rent and deposit ($800 total) via Zelle, and I'll mail you the keys. This won't last long at this price!",
                "red_flags": [
                    {"id": "too_cheap", "text": "Price is way below market rate", "points": 20},
                    {"id": "cant_view", "text": "Can't view property in person", "points": 25},
                    {"id": "overseas_owner", "text": "Owner claims to be overseas", "points": 20},
                    {"id": "wire_money", "text": "Asking for money before seeing property", "points": 25},
                    {"id": "mail_keys", "text": "Offering to mail keys", "points": 10}
                ],
                "safe_elements": [
                    {"id": "detailed_description", "text": "Provides apartment details"},
                    {"id": "near_campus", "text": "Mentions proximity to campus"}
                ]
            },
            "education": "Never send money for a rental you haven't seen in person. Legitimate landlords will always allow property viewing before signing anything."
        }
    ],
    "mid_age_parents": [
        {
            "id": "mp_investment",
            "title": "Cryptocurrency Investment Scam",
            "type": "social_media",
            "description": "A social media message about a guaranteed investment opportunity...",
            "content": {
                "message": "Hey! Remember me from the PTA meeting? I wanted to share an amazing opportunity that's been helping me save for my kids' college. I'm making $5,000/month with just a $1,000 investment in cryptocurrency. It's 100% guaranteed returns! My mentor can get you started today. Want me to connect you?",
                "red_flags": [
                    {"id": "guaranteed_returns", "text": "Claims of guaranteed returns", "points": 30},
                    {"id": "high_returns", "text": "Unrealistic monthly returns", "points": 20},
                    {"id": "social_engineering", "text": "Using social connection to build trust", "points": 15},
                    {"id": "mentor_scheme", "text": "Mentions a 'mentor' (pyramid scheme indicator)", "points": 20},
                    {"id": "pressure_today", "text": "Pushing to start 'today'", "points": 15}
                ],
                "safe_elements": [
                    {"id": "pta_reference", "text": "References shared connection"},
                    {"id": "college_savings", "text": "Mentions relatable goal"}
                ]
            },
            "education": "No investment offers guaranteed returns. Be especially wary of investment 'opportunities' from social media contacts or that promise unrealistic returns."
        },
        {
            "id": "mp_charity",
            "title": "Fake Charity Scam",
            "type": "phone_call",
            "description": "A call asking for donations to help children...",
            "content": {
                "message": "Hello, I'm calling from Children's Hope Foundation. We're raising emergency funds for children affected by the recent disaster. Your neighbor Mrs. Johnson just donated $100. Can we count on your support today? We can take your credit card information right now to help these children immediately.",
                "red_flags": [
                    {"id": "pressure_donate", "text": "High-pressure tactics to donate immediately", "points": 20},
                    {"id": "name_dropping", "text": "Claims neighbor donated (social pressure)", "points": 20},
                    {"id": "credit_card_phone", "text": "Asking for credit card over phone", "points": 25},
                    {"id": "vague_disaster", "text": "Vague reference to 'recent disaster'", "points": 15},
                    {"id": "unknown_charity", "text": "Unfamiliar charity name", "points": 20}
                ],
                "safe_elements": [
                    {"id": "children_cause", "text": "Supporting children is a worthy cause"},
                    {"id": "polite_approach", "text": "Polite and professional tone"}
                ]
            },
            "education": "Always verify charities through sites like CharityNavigator.org. Legitimate charities won't pressure you and will provide detailed information about their work."
        },
        {
            "id": "mp_identity",
            "title": "IRS Identity Theft Scam",
            "type": "voicemail",
            "description": "A voicemail claiming to be from the IRS...",
            "content": {
                "message": "This is Officer James from the IRS Criminal Investigation Division. We have filed a lawsuit against you for tax fraud. Your assets will be frozen within 24 hours unless you call us back immediately at 1-800-XXX-XXXX. Failure to respond will result in immediate arrest. Case number: TX2024-8976.",
                "red_flags": [
                    {"id": "arrest_threat", "text": "Threatening immediate arrest", "points": 30},
                    {"id": "asset_freeze", "text": "Claiming assets will be frozen", "points": 20},
                    {"id": "criminal_division", "text": "Claims to be from 'Criminal Division'", "points": 15},
                    {"id": "voicemail_legal", "text": "Legal matters via voicemail", "points": 20},
                    {"id": "callback_pressure", "text": "Urgent callback demanded", "points": 15}
                ],
                "safe_elements": [
                    {"id": "case_number", "text": "Provides a case number"},
                    {"id": "official_title", "text": "Uses official-sounding title"}
                ]
            },
            "education": "The IRS never initiates contact via phone about legal matters. They communicate through official mail. Never call back numbers from threatening voicemails."
        }
    ]
}

def get_personas() -> List[Dict[str, Any]]:
    """Return available personas"""
    return list(PERSONAS.values())

def get_scenarios(persona: str) -> List[Dict[str, Any]]:
    """Get scenarios for a specific persona"""
    if persona in SCENARIOS:
        return SCENARIOS[persona]
    return None

def check_red_flags(scenario_id: str, selected_flags: List[str]) -> Dict[str, Any]:
    """Check if selected red flags are correct"""
    # Find the scenario
    scenario = None
    for persona_scenarios in SCENARIOS.values():
        for s in persona_scenarios:
            if s['id'] == scenario_id:
                scenario = s
                break
        if scenario:
            break
    
    if not scenario:
        return {"error": "Scenario not found"}
    
    # Get all red flag IDs for this scenario
    correct_flags = [flag['id'] for flag in scenario['content']['red_flags']]
    safe_elements = [elem['id'] for elem in scenario['content'].get('safe_elements', [])]
    
    # Calculate results
    correct_selections = [flag for flag in selected_flags if flag in correct_flags]
    missed_flags = [flag for flag in correct_flags if flag not in selected_flags]
    wrong_selections = [flag for flag in selected_flags if flag in safe_elements]
    
    # Calculate points
    total_possible = sum(flag['points'] for flag in scenario['content']['red_flags'])
    points_earned = sum(flag['points'] for flag in scenario['content']['red_flags'] 
                       if flag['id'] in correct_selections)
    
    # Deduct points for wrong selections
    points_deducted = len(wrong_selections) * 10
    final_points = max(0, points_earned - points_deducted)
    
    return {
        "scenario_id": scenario_id,
        "correct_selections": correct_selections,
        "missed_flags": missed_flags,
        "wrong_selections": wrong_selections,
        "points_earned": final_points,
        "total_possible": total_possible,
        "education": scenario['education'],
        "red_flags_detail": scenario['content']['red_flags']
    }

def calculate_score(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate final score from all results"""
    if not results:
        return {"total_score": 0, "max_score": 0, "percentage": 0, "grade": "F"}
    
    total_earned = sum(r.get('points_earned', 0) for r in results)
    total_possible = sum(r.get('total_possible', 0) for r in results)
    
    percentage = (total_earned / total_possible * 100) if total_possible > 0 else 0
    
    # Determine grade
    if percentage >= 90:
        grade = "A"
        message = "Excellent! You're highly aware of scam tactics."
    elif percentage >= 80:
        grade = "B"
        message = "Good job! You can spot most scam attempts."
    elif percentage >= 70:
        grade = "C"
        message = "Fair. Consider learning more about scam prevention."
    elif percentage >= 60:
        grade = "D"
        message = "Needs improvement. Review the educational content."
    else:
        grade = "F"
        message = "High risk. Please study scam prevention carefully."
    
    return {
        "total_score": total_earned,
        "max_score": total_possible,
        "percentage": round(percentage, 1),
        "grade": grade,
        "message": message,
        "scenarios_completed": len(results)
    }
