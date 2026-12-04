"""Support-ticket search API (sqlite). Implements TS-1 .. TS-4 in docs/search.md."""
import sqlite3

MAX_PAGE_SIZE = 100


def normalise_customer_id(raw: str) -> str:
    return raw.strip().upper()


def search_tickets(conn: sqlite3.Connection, customer_id: str, status: str | None = None,
                   page: int = 1, page_size: int = 20) -> list[dict]:
    """Return one page of a customer's tickets, newest first. Pages are numbered from 1."""
    if page < 1 or page_size < 1:
        raise ValueError("page and page_size must be >= 1")
    sql = ("SELECT ticket_id, customer_id, status, created_utc FROM tickets "
           "WHERE customer_id = ?")
    params: list = [normalise_customer_id(customer_id)]
    if status is not None:
        sql += " AND status = ?"
        params.append(status)
    page_size = min(page_size, MAX_PAGE_SIZE)
    sql += " ORDER BY created_utc DESC, ticket_id DESC LIMIT ? OFFSET ?"
    params += [page_size, (page - 1) * page_size]
    rows = conn.execute(sql, params).fetchall()
    return [dict(zip(("ticket_id", "customer_id", "status", "created_utc"), r)) for r in rows]
