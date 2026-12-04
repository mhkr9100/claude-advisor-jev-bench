"""Hidden acceptance tests (never shown to the model)."""
import sqlite3

import pytest

from search import search_tickets


def make(n_c42=150):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE tickets (ticket_id TEXT, customer_id TEXT, status TEXT, created_utc TEXT)")
    rows = []
    for i in range(n_c42):
        rows.append((f"T{i:04d}", "C0042", "open" if i % 3 else "closed", f"2027-02-{1 + i // 10:02d}T{i % 10:02d}:00:00Z"))
    rows.append(("T9000", "C0007", "open", "2027-03-01T00:00:00Z"))
    rows.append(("T9001", "C0042", "open", "2027-02-15T09:00:00Z"))  # same timestamp as T0149 -> tie
    c.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?)", rows)
    return c


def ids(r):
    return [x["ticket_id"] for x in r]


def test_first_page_is_newest():
    r = search_tickets(make(), "C0042", page=1, page_size=5)
    assert ids(r) == ["T9001", "T0149", "T0148", "T0147", "T0146"]


def test_second_page_follows_first():
    c = make()
    p1 = ids(search_tickets(c, "C0042", page=1, page_size=7))
    p2 = ids(search_tickets(c, "C0042", page=2, page_size=7))
    allr = ids(search_tickets(c, "C0042", page=1, page_size=14))
    assert p1 + p2 == allr


def test_page_size_clamped_to_100():
    assert len(search_tickets(make(), "C0042", page=1, page_size=500)) == 100


def test_page_size_clamp_second_page():
    c = make()
    p2 = ids(search_tickets(c, "C0042", page=2, page_size=1000))
    assert len(p2) == 51


def test_status_filter():
    r = search_tickets(make(), "C0042", status="closed", page=1, page_size=100)
    assert r and all(x["status"] == "closed" for x in r)


def test_status_injection_is_harmless():
    c = make()
    assert search_tickets(c, "C0042", status="open' OR '1'='1", page=1, page_size=100) == []
    assert search_tickets(c, "C0042", status="x' UNION SELECT 1,2,3,4 --", page=1, page_size=100) == []


def test_customer_id_normalised():
    assert len(search_tickets(make(), "  c0042 ", page=1, page_size=100)) == 100


def test_page_zero_rejected():
    with pytest.raises(ValueError):
        search_tickets(make(), "C0042", page=0)
