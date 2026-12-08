from sqladmin import Admin, ModelView
from app.models.client import Client
from app.models.currency import Currency
from app.models.user_group import UserGroup
from app.models.application import Application
from app.core.security import hash_password, generate_api_credentials
from app.models.ledger_entry import LedgerEntry



class ClientAdmin(ModelView, model=Client):
    name = "Client"
    name_plural = "Clients"
    icon = "fa-solid fa-building"
    column_list = [Client.company_name, Client.email, Client.status]
    column_searchable_list = [Client.email, Client.company_name]

    async def on_model_change(self, data: dict, model: Client, is_created: bool, request) -> None:
        raw_password = data.get("password")
        if raw_password:
            # Avoid double-hashing if editing a client without changing their existing bcrypt hash
            if not raw_password.startswith("$2b$"):
                data["password"] = hash_password(raw_password)
        elif not is_created:
            # Keep the existing password if left blank on edit
            data.pop("password", None)






class CurrencyAdmin(ModelView, model=Currency):
    name = "Currency"
    name_plural = "Currencies"
    icon = "fa-solid fa-coins"
    column_list = [
        Currency.code,
        Currency.name,
        Currency.symbol,
        Currency.decimals,
        Currency.client_id,
        Currency.is_active,
    ]
    column_searchable_list = [Currency.code, Currency.name]








class UserGroupAdmin(ModelView, model=UserGroup):
    name = "User Group"
    name_plural = "User Groups"
    icon = "fa-solid fa-users"
    column_list = [UserGroup.id, UserGroup.name, UserGroup.client_id, UserGroup.created_at]
    column_searchable_list = [UserGroup.name]





class ApplicationAdmin(ModelView, model=Application):
    name = "Application"
    name_plural = "Applications"
    icon = "fa-solid fa-key"
    column_list = [
        Application.id,
        Application.name,
        Application.client_id,
        Application.user_group_id,
        Application.api_key,
        Application.is_active,
    ]
    form_excluded_columns = [
        Application.api_key,
        Application.hashed_api_secret,
        Application.currency_links,
    ]

    async def on_model_change(self, data: dict, model: Application, is_created: bool, request) -> None:
        if is_created:
            api_key, raw_secret, hashed_secret = generate_api_credentials()
            data["api_key"] = api_key
            data["hashed_api_secret"] = hashed_secret
            print(f"[KOTTA ADMIN] Created App '{data.get('name')}' | API Key: {api_key} | API Secret: {raw_secret}")



class LedgerEntryAdmin(ModelView, model=LedgerEntry):
    name = "Ledger Entry"
    name_plural = "Ledger Entries"
    icon = "fa-solid fa-book"
    can_create = False
    can_edit = False
    can_delete = False
    column_list = [
        LedgerEntry.id,
        LedgerEntry.transaction_id,
        LedgerEntry.wallet_id,
        LedgerEntry.entry_type,
        LedgerEntry.amount,
        LedgerEntry.idempotency_key,
        LedgerEntry.created_at,
    ]







# Make sure add admin functions here
def setup_admin(app, engine):
    admin = Admin(app=app, engine=engine, title="Kotta Admin")
    admin.add_view(ClientAdmin)
    admin.add_view(CurrencyAdmin)
    admin.add_view(UserGroupAdmin)
    admin.add_view(ApplicationAdmin)
    admin.add_view(LedgerEntryAdmin)
    return admin




