import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import verify_password
from app.models.client import Client
from app.models.application import Application

security_scheme = HTTPBearer()

# To identify the current client based on JWT header token

def get_current_client(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> Client:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM],
)
        email: str | None = payload.get("sub")
        if not email:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload", headers={"WWW-Authenticate": "Bearer"},
            )
        
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"},
        )

    client = db.query(Client).filter(Client.email == email).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Client not found", headers={"WWW-Authenticate": "Bearer"},
        )

    return client




# To identify the current application based on API key and secret

api_key_header = APIKeyHeader(name = "X-API-KEY", scheme_name = "ApplicationAPIKey", auto_error = False)

api_secret_header = APIKeyHeader(name = "X-API-SECRET", scheme_name = "ApplicationAPISecret", auto_error = False)


def get_current_application(
    api_key: str | None = Depends(api_key_header),      
    api_secret: str | None = Depends(api_secret_header), 
    db: Session = Depends(get_db),                       
) -> Application:

    # Step A: Reject immediately if either header was omitted or empty
    if not api_key or not api_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key or X-API-Secret header",
        )

    # Step B: Look up the Application row using the public, indexed `api_key`
    app_obj = db.query(Application).filter(Application.api_key == api_key).first()

    # Verify the raw `api_secret` header against the bcrypt hash saved in the DB.
    # Checking both in one `if` ensures attackers can't tell whether an `api_key` exists or not.
    # Verify_password is simply a bcrypt hash verifier
    if not app_obj or not verify_password(api_secret, app_obj.hashed_api_secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key or secret",
        )

    # Step C: Credentials are valid (so not 401), but check if the app was suspended (403 Forbidden)
    if not app_obj.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Application is suspended",
        )

    # Step D: If this app is tied to a UserGroup, make sure that group hasn't been suspended either
    if app_obj.user_group and not app_obj.user_group.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Linked user group is suspended",
        )

    # Step E: Everything passed — hand the full `Application` database object to the route function
    return app_obj


