# ai-generated: 100% - ChatGPT drafted positive and negative examples for the two svcdesk Semgrep rules; I reviewed them.
import sqlite3


DB_PATH = "/tmp/svcdesk.db"


def open_service_database():
    # ruleid: svcdesk-configured-sqlite-db
    return sqlite3.connect(DB_PATH)


def open_unrelated_database():
    # ok: svcdesk-configured-sqlite-db
    return sqlite3.connect(":memory:")


def read_test_clock(request):
    # ruleid: svcdesk-test-clock-header
    return request.headers.get("X-Test-Clock")


def read_authorization(request):
    # ok: svcdesk-test-clock-header
    return request.headers.get("Authorization")
