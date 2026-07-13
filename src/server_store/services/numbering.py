from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session


def next_internal_invoice_number(session: Session, *, today: date | None = None) -> str:
    """Format: INV-<year>-<sequence>, sequence resets each year.

    Uses an atomic upsert against invoice_counters so numbering stays
    gap-free and race-free even under concurrent invoice creation.
    Does not commit; caller should commit as part of the invoice transaction.
    """
    year = (today or date.today()).year

    seq = session.execute(
        text(
            """
            INSERT INTO invoice_counters (year, last_seq)
            VALUES (:year, 1)
            ON CONFLICT (year) DO UPDATE SET last_seq = invoice_counters.last_seq + 1
            RETURNING last_seq
            """
        ),
        {"year": year},
    ).scalar_one()

    return f"INV-{year}-{seq:04d}"
