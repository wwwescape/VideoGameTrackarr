import asyncio
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qs, quote, urlparse

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.services.exceptions import ConflictError

# Epic has no public API for a player's own library, so this signs in the way the open-source
# Epic launchers do (Legendary, Heroic): with the Epic Games launcher's own OAuth client, whose
# id and secret are public. Epic only sends that client's sign-in back to its own page, which
# shows a small JSON document with an authorizationCode; the user pastes it into the
# Integrations page (see epic_service.connect). Their own secret is the refresh token this
# returns, kept on the user row. First written by @MaomaoADHD for the Epic connector in PR #59.
EPIC_CLIENT_ID = "34a02cf8f4414e29b15921876da36f9a"
EPIC_CLIENT_SECRET = "daafbccc737745039dffe53d94fc76cf"
EPIC_OAUTH_URL = "https://account-public-service-prod03.ol.epicgames.com/account/api/oauth/token"
EPIC_LIBRARY_URL = "https://library-service.live.use1a.on.epicgames.com/library/api/public/items"
EPIC_CATALOG_URL = (
    "https://catalog-public-service-prod06.ol.epicgames.com/catalog/api/shared/namespace/{namespace}/bulk/items"
)
# Epic's services expect the launcher's user agent from the launcher's client.
EPIC_USER_AGENT = "UELauncher/11.0.1-14907503+++Portal+Release-Live Windows/10.0.19041.1.256.64bit"
EPIC_LOGIN_URL = "https://www.epicgames.com/id/login?redirectUrl=" + quote(
    f"https://www.epicgames.com/id/api/redirect?clientId={EPIC_CLIENT_ID}&responseType=code", safe=""
)

# The Unreal Engine marketplace's namespace: assets, not games.
_UNREAL_NAMESPACE = "ue"
# How many catalog items go into one bulk lookup.
_CATALOG_BATCH_SIZE = 50
# A short pause between catalog lookups (one per namespace), to stay polite.
_CATALOG_PACE_SECONDS = 0.2
# The box art kinds the catalog offers, best first.
_COVER_IMAGE_TYPES = ("DieselGameBoxTall", "OfferImageTall", "DieselStoreFrontTall", "Thumbnail")

# Same reasoning as gog_client.py: transient network/5xx failures are worth retrying, a 4xx
# (bad code, revoked token) never gets better on retry.
_retryable = retry(
    retry=retry_if_exception_type((httpx.TransportError, httpx.HTTPStatusError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, max=4),
    reraise=True,
)


class EpicAuthError(Exception):
    """Epic rejected the sign-in: a bad or spent code, or an expired or revoked refresh token.
    The user signs in to Epic again on the Integrations page."""


class EpicNotConnectedError(ConflictError):
    """No Epic account is connected yet. A 409, so the frontend shows its "connect Epic
    first" state instead of a generic error."""


@dataclass
class EpicTokens:
    access_token: str
    refresh_token: str
    account_id: str
    display_name: str | None
    expires_in: int


@dataclass
class EpicOwnedGame:
    catalog_item_id: str
    namespace: str
    # The store's product id, when the library record has one: IGDB keys some Epic games by it.
    product_id: str | None
    name: str
    cover_url: str | None

    def lookup_ids(self) -> list[str]:
        """Every id IGDB may file this game under as an Epic Games Store external game."""
        return list(dict.fromkeys(uid for uid in (self.catalog_item_id, self.namespace, self.product_id) if uid))


def extract_code(pasted: str) -> str:
    """The authorization code from what the user pasted: the JSON page Epic shows after signing
    in, an address carrying ?code=, or the bare code."""
    candidate = (pasted or "").strip()
    if not candidate:
        raise EpicAuthError("Paste what Epic showed after you signed in")
    if candidate.startswith("{"):
        try:
            payload = json.loads(candidate)
        except ValueError as exc:
            raise EpicAuthError("That isn't the whole page Epic showed — copy all of it and paste it again") from exc
        code = payload.get("authorizationCode") if isinstance(payload, dict) else None
        if not code:
            raise EpicAuthError("Epic's page has no sign-in code — sign in to Epic again and paste the new page")
        return str(code)
    if "://" in candidate:
        codes = parse_qs(urlparse(candidate).query).get("code", [])
        if not codes:
            raise EpicAuthError("That address has no sign-in code — sign in to Epic again and paste the new page")
        return codes[0]
    return candidate


class EpicClient:
    def __init__(
        self,
        refresh_token: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        access_token: str | None = None,
        access_token_expires_at: float | None = None,
    ) -> None:
        self._refresh_token = refresh_token
        self._http = http_client or httpx.AsyncClient(timeout=30.0, headers={"User-Agent": EPIC_USER_AGENT})
        self._access_token_value = access_token
        self._access_token_expires_at = access_token_expires_at or 0.0

    @property
    def refresh_token(self) -> str | None:
        """The current refresh token. Epic returns a new one on every refresh, so callers save
        this back to the user row after any authenticated call."""
        return self._refresh_token

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> "EpicClient":
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.aclose()

    @staticmethod
    async def exchange_code(code: str, http_client: httpx.AsyncClient | None = None) -> EpicTokens:
        """Swaps the sign-in code for tokens. Not retried: a code is single-use."""
        client = http_client or httpx.AsyncClient(timeout=30.0, headers={"User-Agent": EPIC_USER_AGENT})
        try:
            return await _token_request(
                client,
                {"grant_type": "authorization_code", "code": code, "token_type": "eg1"},
                "That Epic sign-in didn't work — sign in again and paste the new page",
            )
        finally:
            if http_client is None:
                await client.aclose()

    async def _access_token(self) -> str:
        now = time.time()
        if self._access_token_value is not None and now < self._access_token_expires_at - 60:
            return self._access_token_value
        if not self._refresh_token:
            raise EpicNotConnectedError("Epic isn't connected yet — connect it in Settings → Integrations")
        tokens = await _token_request(
            self._http,
            {"grant_type": "refresh_token", "refresh_token": self._refresh_token, "token_type": "eg1"},
            "Epic's sign-in has expired — sign in to Epic again on the Integrations page",
        )
        self._refresh_token = tokens.refresh_token
        self._access_token_value = tokens.access_token
        self._access_token_expires_at = now + tokens.expires_in
        return tokens.access_token

    @_retryable
    async def _get(self, url: str, params: dict[str, str]) -> dict:
        access_token = await self._access_token()
        try:
            response = await self._http.get(url, params=params, headers={"Authorization": f"bearer {access_token}"})
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (400, 401, 403):
                raise EpicAuthError(
                    "Epic rejected the saved sign-in — sign in to Epic again on the Integrations page"
                ) from exc
            raise
        return response.json()

    async def get_owned_games(self) -> list[EpicOwnedGame]:
        """Every game in the account: the library's records, then the catalog for their names,
        box art and kind. DLC and other add-ons (items with a main game), Unreal Engine assets
        and anything not in the catalog's games category are left out."""
        records: list[dict] = []
        cursor: str | None = None
        while True:
            params = {"includeMetadata": "true", **({"cursor": cursor} if cursor else {})}
            page = await self._get(EPIC_LIBRARY_URL, params)
            records += page.get("records") or []
            cursor = (page.get("responseMetadata") or {}).get("nextCursor")
            if not cursor:
                break

        by_namespace: dict[str, dict[str, str | None]] = {}
        for record in records:
            namespace, item_id = record.get("namespace"), record.get("catalogItemId")
            if not namespace or not item_id or namespace == _UNREAL_NAMESPACE:
                continue
            by_namespace.setdefault(namespace, {})[str(item_id)] = record.get("productId")

        games: list[EpicOwnedGame] = []
        for index, (namespace, items) in enumerate(by_namespace.items()):
            item_ids = list(items)
            for start in range(0, len(item_ids), _CATALOG_BATCH_SIZE):
                if index or start:
                    await asyncio.sleep(_CATALOG_PACE_SECONDS)
                batch = item_ids[start : start + _CATALOG_BATCH_SIZE]
                catalog = await self._get(
                    EPIC_CATALOG_URL.format(namespace=namespace),
                    {
                        "id": ",".join(batch),
                        "includeMainGameDetails": "true",
                        "country": "US",
                        "locale": "en",
                    },
                )
                for item_id, item in catalog.items():
                    if _is_base_game(item):
                        games.append(
                            EpicOwnedGame(
                                catalog_item_id=item_id,
                                namespace=namespace,
                                product_id=_str_or_none(items.get(item_id)),
                                name=str(item.get("title") or item_id),
                                cover_url=_cover_url(item),
                            )
                        )
        return games


async def _token_request(client: httpx.AsyncClient, data: dict[str, str], rejected: str) -> EpicTokens:
    response = await client.post(EPIC_OAUTH_URL, data=data, auth=(EPIC_CLIENT_ID, EPIC_CLIENT_SECRET))
    if response.status_code in (400, 401, 403):
        raise EpicAuthError(rejected)
    response.raise_for_status()
    payload = response.json()
    access_token, refresh_token = payload.get("access_token"), payload.get("refresh_token")
    account_id = payload.get("account_id")
    if not access_token or not refresh_token or not account_id:
        raise EpicAuthError("Epic's sign-in response was missing the login details — sign in again")
    return EpicTokens(
        access_token=str(access_token),
        refresh_token=str(refresh_token),
        account_id=str(account_id),
        display_name=_str_or_none(payload.get("displayName")),
        expires_in=int(payload.get("expires_in") or 3600),
    )


def _is_base_game(item: dict) -> bool:
    categories = {category.get("path") for category in item.get("categories") or [] if isinstance(category, dict)}
    return "games" in categories and not item.get("mainGameItem")


def _cover_url(item: dict) -> str | None:
    images = {image.get("type"): image.get("url") for image in item.get("keyImages") or [] if isinstance(image, dict)}
    return next((str(images[kind]) for kind in _COVER_IMAGE_TYPES if images.get(kind)), None)


def _str_or_none(value: object) -> str | None:
    return str(value) if value else None
