from fastapi import FastAPI
from app.api.client import router as client_router
from app.api.auth import router as auth_router
from app.core.database import engine, Base
from app.core.admin import setup_admin
from app.api import currency, user_group, application,wallet


# Create tables in SQLite (for development setup)
Base.metadata.create_all(bind=engine)


app = FastAPI()

# Admin setup
setup_admin(app, engine)

# Client
app.include_router(client_router)
app.include_router(auth_router)

# Currency
app.include_router(currency.router)

# User Group
app.include_router(user_group.router)

# Application
app.include_router(application.router)

# Wallet
app.include_router(wallet.router)

@app.get("/")
def read_root():
    return {"status" : "online", "message" : "API is running"}  