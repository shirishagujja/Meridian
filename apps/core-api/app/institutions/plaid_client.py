import plaid
from plaid.api import plaid_api
from plaid.model.country_code import CountryCode
from plaid.model.item_public_token_exchange_request import (
    ItemPublicTokenExchangeRequest,
)
from plaid.model.link_token_create_request import LinkTokenCreateRequest
from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
from plaid.model.products import Products
from plaid.model.transactions_sync_request import TransactionsSyncRequest

from app.core.config import settings

_ENV_HOSTS = {
    "sandbox": plaid.Environment.Sandbox,
    "production": plaid.Environment.Production,
}


class PlaidNotConfigured(RuntimeError):
    pass


_client: plaid_api.PlaidApi | None = None


def _get_client() -> plaid_api.PlaidApi:
    global _client
    if _client is None:
        if not settings.plaid_client_id or not settings.plaid_secret:
            raise PlaidNotConfigured(
                "PLAID_CLIENT_ID / PLAID_SECRET are not set. Sign up for a free "
                "sandbox account at https://dashboard.plaid.com/signup to get sandbox keys."
            )
        configuration = plaid.Configuration(
            host=_ENV_HOSTS.get(settings.plaid_env, plaid.Environment.Sandbox),
            api_key={"clientId": settings.plaid_client_id, "secret": settings.plaid_secret},
        )
        _client = plaid_api.PlaidApi(plaid.ApiClient(configuration))
    return _client


def create_link_token(user_id: str) -> str:
    request = LinkTokenCreateRequest(
        products=[Products("transactions")],
        client_name="Meridian",
        country_codes=[CountryCode("US")],
        language="en",
        user=LinkTokenCreateRequestUser(client_user_id=user_id),
    )
    response = _get_client().link_token_create(request)
    return response.link_token


def exchange_public_token(public_token: str) -> tuple[str, str]:
    """Returns (access_token, item_id)."""
    request = ItemPublicTokenExchangeRequest(public_token=public_token)
    response = _get_client().item_public_token_exchange(request)
    return response.access_token, response.item_id


def sync_transactions(access_token: str, cursor: str | None = None) -> dict:
    kwargs = {"access_token": access_token}
    if cursor:
        kwargs["cursor"] = cursor
    request = TransactionsSyncRequest(**kwargs)
    response = _get_client().transactions_sync(request)
    return {
        "added": response.added,
        "modified": response.modified,
        "removed": response.removed,
        "next_cursor": response.next_cursor,
        "has_more": response.has_more,
        "accounts": response.accounts,
    }
