from __future__ import annotations
import os
from celery import Celery
from celery.schedules import crontab
from django.conf import settings

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("hexapp")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()  # finds @shared_task across installed apps

# Use your local timezone (or deixe enable_utc=True e agende em UTC)
app.conf.update(timezone=getattr(settings, "TIME_ZONE", "America/Sao_Paulo"), enable_utc=False)
