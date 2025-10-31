# Chatbot Setup Guide

## Overview
The chatbot feature helps users create their tennis profile through a conversational interface powered by OpenAI. It appears after login to guide new users through profile creation.

## Setup

### 1. Get OpenAI API Key
1. Go to https://platform.openai.com/api-keys
2. Create a new API key
3. Copy the key

### 2. Set Environment Variable
Add your OpenAI API key to your environment:

**For development (temporary):**
```bash
export OPENAI_API_KEY='your-api-key-here'
```

**For production:**
- Add to your `.env` file or environment configuration
- Or set in Django settings (not recommended for production)

### 3. Install Dependencies
Dependencies are already in `requirements.txt`. If needed:
```bash
pip install -r requirements.txt
```

### 4. Run Migrations
```bash
python manage.py migrate
```

## API Endpoints

### Start Chat Session
**GET/POST** `/api/chatbot/start/`
- **GET**: Retrieve existing active chat session
- **POST**: Start a new chat session (resets if one exists)
- **Authentication**: Required (JWT token)

**Response:**
```json
{
  "id": 1,
  "status": "active",
  "messages": [
    {
      "role": "assistant",
      "content": "Hi! Welcome to RallyUp! I'm here to help you set up your tennis profile..."
    }
  ],
  "extracted_data": {},
  "created_at": "2025-10-31T18:00:00Z",
  "updated_at": "2025-10-31T18:00:00Z"
}
```

### Send Message
**POST** `/api/chatbot/message/`
- **Authentication**: Required (JWT token)
- **Body:**
```json
{
  "message": "My name is John and I've been playing for 5 years"
}
```

**Response:**
```json
{
  "message": "That's great, John! What's your skill level?",
  "session": {
    "id": 1,
    "status": "active",
    "messages": [...],
    ...
  }
}
```

### Complete Chat Session
**POST** `/api/chatbot/complete/`
- Extracts profile data from conversation
- Updates user's profile automatically
- Marks chat session as completed
- **Authentication**: Required (JWT token)

**Response:**
```json
{
  "message": "Profile updated successfully!",
  "extracted_data": {
    "display_name": "John",
    "age": 28,
    "location": "New York",
    "skill_level": 4.0,
    ...
  },
  "profile": {
    "id": 1,
    "username": "john",
    "profile": {...}
  }
}
```

## Frontend Integration

After login, check if user needs to complete profile setup:
1. Check user profile - if it's mostly empty, show chatbot
2. Call `GET /api/chatbot/start/` to get/create session
3. Display messages from `session.messages`
4. On user input, call `POST /api/chatbot/message/`
5. When conversation is complete, call `POST /api/chatbot/complete/`

## Example Flow

1. User logs in
2. Frontend checks profile completeness
3. If incomplete, show chatbot modal/page
4. Display initial message from chatbot
5. User types: "Hi, my name is Sarah"
6. Frontend sends to `/api/chatbot/message/`
7. Display bot response
8. Continue conversation...
9. When done, call `/api/chatbot/complete/`
10. Profile is automatically updated with extracted data

## Model Fields Extracted

The chatbot extracts and maps to these profile fields:
- `display_name` → Profile.display_name
- `age` → Profile.age
- `location` → Profile.location
- `skill_level` → Profile.skill_level (decimal, e.g., 3.5, 4.0)
- `years_playing` → Profile.years_playing
- `dominant_hand` → Profile.dominant_hand ("R" or "L")
- `backhand_type` → Profile.backhand_type ("1H" or "2H")
- `gender` → Profile.gender ("M", "F", or "O")
- `bio` → Profile.bio

## Notes

- The chatbot uses `gpt-4o-mini` model for cost efficiency
- Conversation history is stored in the `ChatSession.messages` JSONField
- Each user has one active chat session at a time
- Completed sessions are preserved for reference

