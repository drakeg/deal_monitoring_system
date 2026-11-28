import os
import time
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, close_old_connections

LOCK_ID = 7240198301

class Command(BaseCommand):
    help = "Run opt-in periodic category collection using a PostgreSQL advisory lock."

    def handle(self, *args, **options):
        try:
            interval = int(os.environ.get("COLLECTION_INTERVAL_SECONDS", "3600"))
        except ValueError:
            raise CommandError("Collection interval must be an integer")
        if interval < 3600:
            raise CommandError("Collection interval must be at least 3600 seconds")
        if connection.vendor != "postgresql":
            raise CommandError("Scheduled collection requires PostgreSQL")
        while True:
            close_old_connections()
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_try_advisory_lock(%s)", [LOCK_ID])
                acquired = cursor.fetchone()[0]
            if acquired:
                try:
                    call_command("collect_categories")
                except CommandError as exc:
                    self.stderr.write(str(exc))
                finally:
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT pg_advisory_unlock(%s)", [LOCK_ID])
                    connection.close()
            else:
                self.stdout.write("Another scheduled collector is active; skipping cycle")
                connection.close()
            time.sleep(interval)
