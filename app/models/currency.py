import uuid
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Currency(Base):
    __tablename__ = "currencies"
    __table_args__ = (
        UniqueConstraint("client_id", "code", name="uq_client_currency_code"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(10), index=True, nullable=False)  # e.g., "USD", "INR", "RES"
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(50), nullable=False)
    symbol = Column(String(10), nullable=True)
    logo_url = Column(String(255), nullable=True)
    decimals = Column(Integer, default=2, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="currencies")

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"