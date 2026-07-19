"""SQLiteによる請求書履歴の保存・取得・採番。"""
import sqlite3
from contextlib import contextmanager

from lib.config import DATA_DIR, ensure_dirs
from lib.models import Invoice

DB_PATH = DATA_DIR / "invoices.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    invoice_no TEXT PRIMARY KEY,
    issue_date TEXT NOT NULL,
    due_date TEXT,
    client_name TEXT NOT NULL,
    client_address TEXT,
    subject TEXT,
    note TEXT,
    subtotal INTEGER NOT NULL,
    tax_amount INTEGER NOT NULL,
    total_amount INTEGER NOT NULL,
    sheet_synced INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS invoice_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no TEXT NOT NULL REFERENCES invoices(invoice_no) ON DELETE CASCADE,
    sort_order INTEGER NOT NULL,
    item_name TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL,
    tax_type TEXT NOT NULL,
    amount REAL NOT NULL
);
"""


@contextmanager
def get_connection():
    ensure_dirs()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript(SCHEMA)


def next_invoice_number(year: int) -> str:
    prefix = f"INV-{year}-"
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT invoice_no FROM invoices WHERE invoice_no LIKE ?",
            (prefix + "%",),
        ).fetchall()
    max_seq = 0
    for row in rows:
        suffix = row["invoice_no"][len(prefix):]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:04d}"


def save_invoice(invoice: Invoice):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO invoices (
                invoice_no, issue_date, due_date, client_name, client_address,
                subject, note, subtotal, tax_amount, total_amount, sheet_synced
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(invoice_no) DO UPDATE SET
                issue_date=excluded.issue_date,
                due_date=excluded.due_date,
                client_name=excluded.client_name,
                client_address=excluded.client_address,
                subject=excluded.subject,
                note=excluded.note,
                subtotal=excluded.subtotal,
                tax_amount=excluded.tax_amount,
                total_amount=excluded.total_amount,
                sheet_synced=excluded.sheet_synced
            """,
            (
                invoice.invoice_no,
                invoice.issue_date,
                invoice.due_date,
                invoice.client_name,
                invoice.client_address,
                invoice.subject,
                invoice.note,
                invoice.subtotal,
                invoice.tax_amount,
                invoice.total_amount,
                invoice.sheet_synced,
            ),
        )
        conn.execute(
            "DELETE FROM invoice_items WHERE invoice_no = ?", (invoice.invoice_no,)
        )
        for idx, item in enumerate(invoice.items):
            conn.execute(
                """
                INSERT INTO invoice_items
                    (invoice_no, sort_order, item_name, quantity, unit_price, tax_type, amount)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    invoice.invoice_no,
                    idx,
                    item["item_name"],
                    float(item["quantity"]),
                    float(item["unit_price"]),
                    item["tax_type"],
                    float(item["amount"]),
                ),
            )


def set_sheet_synced(invoice_no: str, synced: bool):
    with get_connection() as conn:
        conn.execute(
            "UPDATE invoices SET sheet_synced = ? WHERE invoice_no = ?",
            (1 if synced else 0, invoice_no),
        )


def get_invoice(invoice_no: str):
    with get_connection() as conn:
        header = conn.execute(
            "SELECT * FROM invoices WHERE invoice_no = ?", (invoice_no,)
        ).fetchone()
        if not header:
            return None
        items = conn.execute(
            "SELECT * FROM invoice_items WHERE invoice_no = ? ORDER BY sort_order",
            (invoice_no,),
        ).fetchall()

    invoice = Invoice(
        invoice_no=header["invoice_no"],
        issue_date=header["issue_date"],
        due_date=header["due_date"],
        client_name=header["client_name"],
        client_address=header["client_address"],
        subject=header["subject"],
        note=header["note"],
        subtotal=header["subtotal"],
        tax_amount=header["tax_amount"],
        total_amount=header["total_amount"],
        sheet_synced=header["sheet_synced"],
        items=[
            {
                "item_name": i["item_name"],
                "quantity": i["quantity"],
                "unit_price": i["unit_price"],
                "tax_type": i["tax_type"],
                "amount": i["amount"],
            }
            for i in items
        ],
    )
    return invoice


def list_invoices():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM invoices ORDER BY issue_date DESC, created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]
