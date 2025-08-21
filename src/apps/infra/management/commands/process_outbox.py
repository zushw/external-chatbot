from __future__ import annotations

from django.core.management.base import BaseCommand
from apps.infra.adapters.brokers.outbox_dispatcher import process_batch
from apps.infra import dependencies


class Command(BaseCommand):
    help = "Process a batch of outbox events (single run)."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100, help="Max events to process this run")

    def handle(self, *args, **opts):
        limit = int(opts["limit"])
        processed = process_batch(
            limit=limit,
            uow_factory=dependencies.uow,
            client_provider=dependencies.channel_client_provider,
        )
        self.stdout.write(self.style.SUCCESS(f"Processed {processed} outbox event(s)."))
