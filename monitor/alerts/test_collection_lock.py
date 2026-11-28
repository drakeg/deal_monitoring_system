from io import StringIO
from unittest.mock import patch
from django.core.management import call_command
from django.test import TestCase
from .collection_lock import collection_lock


class CollectionLockTests(TestCase):
    def test_busy_command_does_not_collect(self):
        with collection_lock() as acquired:
            self.assertTrue(acquired)
            # PostgreSQL session locks are reentrant; simulate a competing session.
            with patch("alerts.management.commands.collect_categories.collection_lock") as lock:
                lock.return_value.__enter__.return_value = False
                with patch("alerts.management.commands.collect_categories.Command.collect") as collect:
                    output = StringIO()
                    call_command("collect_categories", stdout=output)
                    collect.assert_not_called()
                    self.assertIn("skipping cycle", output.getvalue())

    def test_release_after_exception(self):
        with self.assertRaises(RuntimeError):
            with collection_lock() as acquired:
                self.assertTrue(acquired)
                raise RuntimeError("collection failed")
        with collection_lock() as acquired:
            self.assertTrue(acquired)
