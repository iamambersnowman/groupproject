from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth.models import User
from .serializers import (
    UserSerializer, RegisterSerializer, ProfileUpdateSerializer,
    ChatMessageSerializer, ChatSessionSerializer
)
from .models import Profile, ChatSession
from .chatbot import get_chatbot_response, extract_profile_data


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer


class ProfileView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ProfileUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, *args, **kwargs):
        user = request.user
        profile, _ = Profile.objects.get_or_create(user=user)
        serializer = ProfileUpdateSerializer(profile, data=request.data, partial=True, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, *args, **kwargs):
        return self.put(request, *args, **kwargs)


class ChatbotStartView(APIView):
    """Initialize or retrieve an active chat session"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get existing active chat session or create a new one"""
        chat_session, created = ChatSession.objects.get_or_create(
            user=request.user,
            status="active",
            defaults={"messages": [], "extracted_data": {}}
        )
        
        serializer = ChatSessionSerializer(chat_session)
        return Response(serializer.data)

    def post(self, request):
        """Start a new chat session (reset if one exists)"""
        # Mark any existing active session as abandoned
        ChatSession.objects.filter(user=request.user, status="active").update(status="abandoned")
        
        # Create new session with welcome message
        initial_messages = [
            {
                "role": "assistant",
                "content": "Hi! Welcome to RallyUp! I'm here to help you set up your tennis profile. Let's start with a few questions - what would you like to be called?"
            }
        ]
        
        chat_session = ChatSession.objects.create(
            user=request.user,
            status="active",
            messages=initial_messages,
            extracted_data={}
        )
        
        serializer = ChatSessionSerializer(chat_session)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ChatbotMessageView(APIView):
    """Send a message to the chatbot and get a response"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChatMessageSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        user_message = serializer.validated_data["message"]
        
        # Get or create active chat session
        try:
            chat_session = ChatSession.objects.get(user=request.user, status="active")
        except ChatSession.DoesNotExist:
            # Create a new session if none exists
            chat_session = ChatSession.objects.create(
                user=request.user,
                status="active",
                messages=[],
                extracted_data={}
            )
        
        # Add user message to conversation
        chat_session.messages.append({"role": "user", "content": user_message})
        
        # Get chatbot response
        bot_response = get_chatbot_response(chat_session.messages)
        
        # Add bot response to conversation
        chat_session.messages.append({"role": "assistant", "content": bot_response})
        
        # Save updated session
        chat_session.save()
        
        return Response({
            "message": bot_response,
            "session": ChatSessionSerializer(chat_session).data
        })


class ChatbotCompleteView(APIView):
    """Complete the chat session and update profile with extracted data"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            chat_session = ChatSession.objects.get(user=request.user, status="active")
        except ChatSession.DoesNotExist:
            return Response(
                {"error": "No active chat session found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Extract profile data from conversation
        extracted_data = extract_profile_data(chat_session.messages)
        
        # Update chat session with extracted data
        chat_session.extracted_data = extracted_data
        chat_session.status = "completed"
        chat_session.save()
        
        # Update user's profile with extracted data
        profile, _ = Profile.objects.get_or_create(user=request.user)
        
        # Map extracted data to profile fields
        if extracted_data.get("display_name"):
            profile.display_name = extracted_data["display_name"]
        if extracted_data.get("age"):
            profile.age = extracted_data["age"]
        if extracted_data.get("location"):
            profile.location = extracted_data["location"]
        if extracted_data.get("skill_level"):
            profile.skill_level = extracted_data["skill_level"]
        if extracted_data.get("years_playing"):
            profile.years_playing = extracted_data["years_playing"]
        if extracted_data.get("dominant_hand"):
            profile.dominant_hand = extracted_data["dominant_hand"]
        if extracted_data.get("backhand_type"):
            profile.backhand_type = extracted_data["backhand_type"]
        if extracted_data.get("gender"):
            profile.gender = extracted_data["gender"]
        if extracted_data.get("bio"):
            profile.bio = extracted_data["bio"]
        
        profile.save()
        
        return Response({
            "message": "Profile updated successfully!",
            "extracted_data": extracted_data,
            "profile": UserSerializer(request.user, context={"request": request}).data
        })
