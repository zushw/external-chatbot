from django.urls import path

from apps.webhooks.views.telegram import TelegramWebhookView

urlpatterns = [
    # telegram
    path("webhooks/telegram/<str:secret>", TelegramWebhookView.as_view(), name="wh_telegram")
]
