import uuid as _uuid
from django.db import models

class User(models.Model):
    uuid = models.UUIDField(default=_uuid.uuid4, unique=True, editable=False)
    username = models.CharField(max_length=150, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    password = models.CharField(max_length=255)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user"
        indexes = [
            models.Index(fields=["username"], name="idx_user_username"),
        ]

class Channel(models.Model):
    uuid = models.UUIDField(default=_uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=50, unique=True)
    settings = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "channel"
        indexes = [
            models.Index(fields=["name"], name="idx_channel_name"),
        ]

class Contact(models.Model):
    uuid = models.UUIDField(default=_uuid.uuid4, unique=True, editable=False)
    channel = models.ForeignKey(Channel, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    meta = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "contact"
        constraints = [
            models.UniqueConstraint(
                fields=["channel", "external_id"],
                name="idx_contact_channel_external"
            ),
        ]

class Message(models.Model):
    class Direction(models.TextChoices):
        INBOUND = "inbound", "Inbound"
        OUTBOUND = "outbound", "Outbound"

    class Status(models.TextChoices):
        RECEIVED = "received", "Received"
        QUEUED = "queued", "Queued"
        SENT = "sent", "Sent"
        DELIVERED = "delivered", "Delivered"
        FAILED = "failed", "Failed"

    uuid = models.UUIDField(default=_uuid.uuid4, unique=True, editable=False)
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE, related_name="messages")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    body = models.TextField()
    direction = models.CharField(max_length=8, choices=Direction.choices, default=Direction.INBOUND)
    status = models.CharField(max_length=9, choices=Status.choices, default=Status.RECEIVED)
    channel_message_id = models.CharField(max_length=255, null=True, blank=True)
    attachments_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "message"
        indexes = [
            models.Index(fields=["contact", "-created_at"], name="idx_message_contact_created"),
            models.Index(fields=["status"], name="idx_message_status"),
            models.Index(fields=["created_at"], name="idx_message_created_at"),
        ]

class WebhookEvent(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        PROCESSED = "processed", "Processed"
        ERROR = "error", "Error"

    channel = models.ForeignKey(Channel, on_delete=models.CASCADE)
    external_event_id = models.CharField(max_length=255)
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=9, choices=Status.choices, default=Status.NEW)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "webhook_event"
        constraints = [
            models.UniqueConstraint(
                fields=["channel", "external_event_id"],
                name="idx_webhook_event_channel_external"
            ),
        ]
        indexes = [
            models.Index(fields=["status"], name="idx_webhook_event_status"),
        ]

class OutboxEvent(models.Model):
    event_type = models.CharField(max_length=100)
    aggregate = models.CharField(max_length=100)
    aggregate_id = models.IntegerField()
    payload = models.JSONField(default=dict)
    occurred_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "outbox_event"
        indexes = [
            models.Index(fields=["processed_at"], name="idx_outbox_processed_at"),
            models.Index(fields=["attempts"], name="idx_outbox_attempts"),
            models.Index(fields=["event_type"], name="idx_outbox_event_type"),
        ]
