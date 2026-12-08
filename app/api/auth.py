from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, create_access_token
from app.models.client import Client
from app.schemas.token import ClientLogin, Token


router = APIRouter(prefix= "/client", tags= ["Client Authentication"])

@router.post("/login", response_model = Token)
def login_client(credentials: ClientLogin, db: Session = Depends(get_db)):
    # Find the client by email
    client = db.query(Client).filter(Client.email == credentials.email).first()

    if not client or not verify_password(credentials.password, client.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},

        )

    # create access token
    access_token = create_access_token(data={"sub": client.email})

    return {"access_token": access_token, "token_type": "bearer"}
