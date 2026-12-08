from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base




class ApplicationCurrency(Base):
    __tablename__ = "application_currencies"

    application_id = Column(Integer, ForeignKey("applications.id", ondelete="CASCADE"), primary_key=True)
    currency_code = Column(String(10), ForeignKey("currencies.code", ondelete="CASCADE"), primary_key=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    application = relationship("Application", back_populates="currency_links")
    currency = relationship("Currency")

    def __str__(self) -> str:
        return f"{self.currency_code} ({'Active' if self.is_active else 'Suspended'})"


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    user_group_id = Column(Integer, ForeignKey("user_groups.id", ondelete="RESTRICT"), nullable=True)
    name = Column(String(100), nullable=False)
    api_key = Column(String(64), unique=True, index=True, nullable=False)
    hashed_api_secret = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    client = relationship("Client", back_populates="applications")
    user_group = relationship("UserGroup", back_populates="applications")
    currency_links = relationship(
        "ApplicationCurrency",
        back_populates="application",
        cascade="all, delete-orphan",
    )
    currencies = relationship(
        "Currency",
        secondary="application_currencies",
        overlaps="currency_links,application,currency",
    )

    def __str__(self) -> str:
        return self.name