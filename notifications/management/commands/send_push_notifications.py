
import logging
import time

from django.core.management.base import BaseCommand, CommandError

from notifications.tasks.delivery import process_pending_deliveries


logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Process queued Web Push notification deliveries."

    def add_arguments(self, parser):
        parser.add_argument(
            "--once",
            action="store_true",
            help="Process one batch and exit.",
        )
        parser.add_argument(
            "--batch-size",
            type=int,
            default=50,
            help="Maximum deliveries to process per batch.",
        )
        parser.add_argument(
            "--poll-interval",
            type=float,
            default=5,
            help="Seconds to wait between batches.",
        )

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        poll_interval = options["poll_interval"]
        once = options["once"]

        if batch_size < 1:
            raise CommandError("--batch-size must be at least 1.")

        if poll_interval <= 0:
            raise CommandError("--poll-interval must be greater than 0.")

        self.stdout.write("Push notification worker started.")

        while True:
            try:
                results = process_pending_deliveries(
                    batch_size=batch_size,
                )

                processed = sum(results.values())

                if processed:
                    self.stdout.write(
                        f"Batch completed: {results}"
                    )

            except Exception:
                logger.exception("Unexpected error while processing push deliveries.")

                if once:
                    raise

            if once:
                break

            time.sleep(poll_interval)

        self.stdout.write("Push notification worker stopped.")

