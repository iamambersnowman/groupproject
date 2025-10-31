"""
Chatbot utilities for OpenAI integration and profile data extraction
"""
import json
import re
from typing import Dict, List, Optional
from openai import OpenAI
from django.conf import settings

# Initialize OpenAI client (expect OPENAI_API_KEY in environment or settings)
def get_openai_client():
    """Get OpenAI client instance, initialized lazily"""
    api_key = getattr(settings, 'OPENAI_API_KEY', None)
    if not api_key:
        return None
    try:
        return OpenAI(api_key=api_key)
    except Exception as e:
        print(f"Error initializing OpenAI client: {e}")
        return None


def get_system_prompt() -> str:
    """Returns the system prompt for the tennis profile chatbot"""
    return """You are a friendly and conversational tennis coach assistant helping a new player set up their profile on RallyUp, a tennis partner matching platform.

Your goal is to naturally learn about the player through conversation and gather the following information:
- Name or display name
- Age
- Location (city/area where they play tennis)
- Skill level (NTRP rating like 3.0, 3.5, 4.0, 4.5, 5.0, etc., or beginner/intermediate/advanced)
- Years of tennis experience
- Dominant hand (right or left)
- Backhand type (one-handed or two-handed)
- Gender (male, female, or other/prefer not to say)
- Bio (a brief description about themselves and tennis interests)

Be conversational and ask questions naturally. Don't ask all questions at once - have a friendly conversation. 
If the user seems hesitant about certain questions (like gender or age), be understanding and let them know they can skip.

After gathering enough information, you can say something like "Great! I think I have enough information to set up your profile. Would you like to review it?"
"""


def extract_profile_data(messages: List[Dict]) -> Dict:
    """
    Extract structured profile data from conversation using OpenAI.
    Returns a dictionary with profile fields.
    """
    client = get_openai_client()
    if not client:
        return {}
    
    try:
        extraction_prompt = """Extract tennis profile information from the conversation below.
Return a JSON object with the following fields (use null for missing values):
{
  "display_name": "string or null",
  "age": "integer or null",
  "location": "string or null",
  "skill_level": "decimal number (like 3.5) or null",
  "years_playing": "integer or null",
  "dominant_hand": "R or L or null",
  "backhand_type": "1H or 2H or null",
  "gender": "M or F or O or null",
  "bio": "string or null"
}

Conversation:
"""
        # Add conversation context (last 10 messages for context)
        conversation_text = "\n".join([
            f"{msg.get('role', 'user').title()}: {msg.get('content', '')}"
            for msg in messages[-10:]
        ])
        extraction_prompt += conversation_text
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a JSON extraction assistant. Return ONLY valid JSON, no other text."},
                {"role": "user", "content": extraction_prompt}
            ],
            temperature=0.1,
            max_tokens=500
        )
        
        content = response.choices[0].message.content.strip()
        # Remove markdown code blocks if present
        content = re.sub(r'^```json\s*', '', content)
        content = re.sub(r'^```\s*', '', content)
        content = re.sub(r'\s*```$', '', content)
        
        extracted = json.loads(content)
        return extracted
    except Exception as e:
        print(f"Error extracting profile data: {e}")
        return {}


def get_chatbot_response(messages: List[Dict]) -> str:
    """
    Get chatbot response from OpenAI given conversation history.
    Returns the assistant's message content.
    """
    client = get_openai_client()
    if not client:
        return "I'm sorry, the chatbot service is not configured. Please set OPENAI_API_KEY in your settings."
    
    try:
        system_msg = {"role": "system", "content": get_system_prompt()}
        conversation = [system_msg] + messages
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=conversation,
            temperature=0.7,
            max_tokens=300
        )
        
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error getting chatbot response: {e}")
        return "I'm having trouble processing that. Could you rephrase your message?"

