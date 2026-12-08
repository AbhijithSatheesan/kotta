from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    ForeignKey,
    DateTime,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"
    __table_args__ = (
        # Prevents duplicate processing if a client retries a request with the same Idempotency-Key.
        # Including `entry_type` allows a single TRANSFER request to safely write both
        # TRANSFER_OUT and TRANSFER_IN legs under the same idempotency_key.
        UniqueConstraint(
            "client_id",
            "idempotency_key",
            "entry_type",
            name="uq_client_idempotency_entry_type",
        ),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="RESTRICT"), index=True, nullable=False)
    application_id = Column(Integer, ForeignKey("applications.id", ondelete="RESTRICT"), index=True, nullable=False)
    wallet_id = Column(Integer, ForeignKey("wallets.id", ondelete="RESTRICT"), index=True, nullable=False)

    # Groups related entries together (1 row for CREDIT/DEBIT, 2 rows for TRANSFER)
    transaction_id = Column(String(36), index=True, nullable=False)

    # "CREDIT", "DEBIT", "TRANSFER_OUT", or "TRANSFER_IN"
    entry_type = Column(String(20), nullable=False)

    # Signed amount in minor units (+500 for credit, -500 for debit) so SUM(amount) gives net change
    amount = Column(BigInteger, nullable=False)

    idempotency_key = Column(String(128), index=True, nullable=False)
    reference = Column(String(255), nullable=True)   # e.g., "tournament_42_entry"
    meta_data = Column(JSON, nullable=True)          # Named `meta_data` because SQLAlchemy reserves `metadata`

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    client = relationship("Client")
    application = relationship("Application")
    wallet = relationship("Wallet", back_populates="ledger_entries")

    def __str__(self) -> str:
        return f"Entry #{self.id} | {self.entry_type} {self.amount}"