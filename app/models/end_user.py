from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class EndUser(Base):
    __tablename__ = "end_users"
    __table_args__ = (
        UniqueConstraint("client_id", "external_id", name="uq_client_external_user"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(String, ForeignKey("clients.id", ondelete="RESTRICT"), index=True, nullable=False)
    user_group_id = Column(Integer, ForeignKey("user_groups.id", ondelete="RESTRICT"), index=True, nullable=False)

    external_id = Column(String(100), index=True, nullable=False)  # User's ID in the client's own app
    name = Column(String(100), nullable=True)
    email = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    client = relationship("Client")
    user_group = relationship("UserGroup", back_populates="users")
    wallets = relationship("Wallet", back_populates="end_user")

    def __str__(self) -> str:
        return f"{self.external_id} ({self.name or 'No Name'})"