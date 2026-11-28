"""Serialize category collection across web and worker PostgreSQL sessions."""
from contextlib import contextmanager
from threading import Lock
from django.db import connection

LOCK_ID = 7240198301
_local_lock = Lock()


@contextmanager
def collection_lock():
    # SQLite is supported for single-process development and tests only.
    if connection.vendor != "postgresql":
        acquired = _local_lock.acquire(blocking=False)
        try:
            yield acquired
        finally:
            if acquired:
                _local_lock.release()
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [LOCK_ID])
        acquired = cursor.fetchone()[0]
    try:
        yield acquired
    finally:
        if acquired:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [LOCK_ID])
