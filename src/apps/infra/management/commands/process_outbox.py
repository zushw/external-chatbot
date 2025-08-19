from django.core.management.base import BaseCommand
from apps.infra.adapters.brokers.outbox_dispatcher import process_batch

class Command(BaseCommand):
    help = "Process outbox messages in batches"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **opts):
        n = process_batch(limit=opts["limit"])
        self.stdout.write(self.style.SUCCESS(f"Processed {n} outbox events."))
