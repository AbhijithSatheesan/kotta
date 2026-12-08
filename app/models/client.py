import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Enum
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base



class ClientStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"


# The client model
class Client(Base):
    __tablename__ = 'clients'

    id = Column(String, primary_key = True, default= lambda: str(uuid.uuid4()))
    company_name = Column(String, nullable= False)
    email = Column(String, unique= True, index= True, nullable= False)
    password = Column(String, nullable= False)

    contact_person = Column(String, nullable= False)
    phone_number = Column(String, nullable= False)

    status = Column(Enum(ClientStatus), default=ClientStatus.PENDING, nullable= False)

    created_at = Column(DateTime, default= lambda: datetime.now(), nullable= False)
    updated_at = Column(DateTime, default= lambda: datetime.now(), onupdate= lambda: datetime.now(), nullable= False)

    # Relationships
    user_groups = relationship("UserGroup", back_populates="client", cascade="all, delete-orphan")
    currencies = relationship("Currency", back_populates="client", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="client", cascade="all, delete-orphan")

    def __str__(self) -> str:
        return f"{self.company_name} ({self.email})"

