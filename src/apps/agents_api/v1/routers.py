from django.urls import path
from apps.agents_api.v1.views.auth import SignupAPIView, LoginAPIView
from apps.agents_api.v1.views.message_send import SendAgentMessageAPIView

urlpatterns = [
    # auth
    path("v1/auth/signup", SignupAPIView.as_view(), name="auth_signup"),
    path("v1/auth/login",  LoginAPIView.as_view(),  name="auth_login"),

    # messaging
    path("v1/message/send", SendAgentMessageAPIView.as_view(), name="send_message"),
]
