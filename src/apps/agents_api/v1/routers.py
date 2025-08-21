from django.urls import path
from apps.agents_api.v1.views.auth import SignupAPIView, LoginAPIView
from apps.agents_api.v1.views.channel_token import ChannelTokenUpdateAPIView

from apps.agents_api.v1.views.message_cleanup import MessageCleanupTriggerView
from apps.agents_api.v1.views.message_outbox_trigger import MessageOutboxTriggerView
from apps.agents_api.v1.views.message_search import MessageSearchAPIView
from apps.agents_api.v1.views.message_send import SendAgentMessageAPIView

urlpatterns = [
    # auth
    path("v1/auth/signup", SignupAPIView.as_view(), name="auth_signup"),
    path("v1/auth/login",  LoginAPIView.as_view(),  name="auth_login"),

    # messaging
    path("v1/message/send", SendAgentMessageAPIView.as_view(), name="send_message"),
    path("v1/message/search", MessageSearchAPIView.as_view(), name="messages_search"),
    path("v1/message/process", MessageOutboxTriggerView.as_view(), name="messages_search"),
    path("v1/message/cleanup", MessageCleanupTriggerView.as_view(), name="message_cleanup"),


    #channel
    path("v1/channel/<int:channel_id>/token", ChannelTokenUpdateAPIView.as_view(), name="channel_token_update"),
]

