from django.urls import path
from .views import (
    RegisterView, ProfileView, ProfileUpdateView,
    ChatbotStartView, ChatbotMessageView, ChatbotCompleteView
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("profile/update/", ProfileUpdateView.as_view(), name="profile_update"),
    # Chatbot endpoints
    path("chatbot/start/", ChatbotStartView.as_view(), name="chatbot_start"),
    path("chatbot/message/", ChatbotMessageView.as_view(), name="chatbot_message"),
    path("chatbot/complete/", ChatbotCompleteView.as_view(), name="chatbot_complete"),
]
