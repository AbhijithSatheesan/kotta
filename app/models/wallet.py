from sqlalchemy import Column, Integer, BigInteger, String, ForeignKey, DateTime, Boolean, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Wallet(Base):
    __tablename__ = "wallets"
    __table_args__ = (
        UniqueConstraint("end_user_id", "currency_code", name="uq_end_user_currency_wallet"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(String, ForeignKey("clients.id", ondelete="RESTRICT"), index=True, nullable=False)
    end_user_id = Column(Integer, ForeignKey("end_users.id", ondelete="RESTRICT"), index=True, nullable=False)
    currency_code = Column(String(10), ForeignKey("currencies.code", ondelete="RESTRICT"), index=True, nullable=False)

    # Periodic checkpoint balance in minor units
    base_amount = Column(BigInteger, default=0, nullable=False)
    last_checkpoint_entry_id = Column(Integer, nullable=True)

    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    client = relationship("Client")
    end_user = relationship("EndUser", back_populates="wallets")
    currency = relationship("Currency")
    ledger_entries = relationship("LedgerEntry", back_populates="wallet")

    def __str__(self) -> str:
        return f"Wallet #{self.id} ({self.currency_code})"