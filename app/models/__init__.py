# To register every model class with SQL achemy's mapper before relationship strings are resloved

from app.models.client import Client
from app.models.currency import Currency
from app.models.user_group import UserGroup
from app.models.application import Application, ApplicationCurrency
from app.models.end_user import EndUser
from app.models.wallet import Wallet
from app.models.ledger_entry import LedgerEntry

__all__ = [
    "Client",
    "Currency",
    "UserGroup",
    "Application",
    "ApplicationCurrency",
    "EndUser",
    "Wallet",
    "LedgerEntry",
]   