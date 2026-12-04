import sqlite3

import pytest

from search import search_tickets


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE tickets (ticket_id TEXT, customer_id TEXT, status TEXT, created_utc TEXT)")
    c.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?)", [
        ("T1", "C0042", "open", "2027-02-01T10:00:00Z"),
        ("T2", "C0042", "closed", "2027-02-02T10:00:00Z"),
        ("T3", "C0007", "open", "2027-02-03T10:00:00Z"),
    ])
    return c


def test_page_must_be_positive(conn):
    with pytest.raises(ValueError):
        search_tickets(conn, "C0042", page=0)


def test_unknown_customer(conn):
    assert search_tickets(conn, "C9999") == []
