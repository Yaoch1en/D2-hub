import asyncio
from typing import Any

import aiohttp

from .errors import BungieAPIError, BungieConfigurationError


class BungieClient:
    BASE_URL = "https://www.bungie.net/Platform"

    def __init__(self, api_key: str, timeout: int = 15):
        self.api_key = api_key
        self.timeout = max(1, timeout)
        self._session: aiohttp.ClientSession | None = None

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()
        self._session = None

    async def get_manifest(self) -> dict[str, Any]:
        return await self._request("GET", "/Destiny2/Manifest/")

    async def search_player(
        self, display_name: str, display_name_code: int
    ) -> list[dict[str, Any]]:
        response = await self._request(
            "POST",
            "/Destiny2/SearchDestinyPlayerByBungieName/-1/",
            json={
                "displayName": display_name,
                "displayNameCode": display_name_code,
            },
        )
        return response if isinstance(response, list) else []

    async def get_profile(self, membership_type: int, membership_id: str) -> dict[str, Any]:
        return await self._request(
            "GET",
            f"/Destiny2/{membership_type}/Profile/{membership_id}/",
            params={"components": "100,200"},
        )

    async def get_account_stats(self, membership_type: int, membership_id: str) -> dict[str, Any]:
        return await self._request(
            "GET",
            f"/Destiny2/{membership_type}/Account/{membership_id}/Stats/",
            params={"groups": "General"},
        )

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.api_key:
            raise BungieConfigurationError("Bungie API Key 未配置，请在插件配置中填写。")

        session = await self._get_session()
        headers = {"X-API-Key": self.api_key, "Accept": "application/json"}
        try:
            async with session.request(
                method,
                f"{self.BASE_URL}{path}",
                headers=headers,
                **kwargs,
            ) as response:
                try:
                    payload = await response.json(content_type=None)
                except (aiohttp.ContentTypeError, ValueError) as error:
                    raise BungieAPIError(
                        f"Bungie API 返回了无法解析的数据（HTTP {response.status}）。"
                    ) from error
        except asyncio.TimeoutError as error:
            raise BungieAPIError("连接 Bungie API 超时，请稍后重试。") from error
        except aiohttp.ClientError as error:
            raise BungieAPIError(f"无法连接 Bungie API：{error}") from error

        if not isinstance(payload, dict):
            raise BungieAPIError("Bungie API 返回格式异常。")

        error_code = payload.get("ErrorCode")
        if response.status >= 400 or error_code != 1:
            status = payload.get("ErrorStatus", "Unknown")
            message = payload.get("Message", "")
            if status == "SystemDisabled":
                raise BungieAPIError("Bungie 正在维护，暂时无法查询。")
            if response.status == 429 or status == "ThrottleLimitExceededMinutes":
                raise BungieAPIError("Bungie API 请求过于频繁，请稍后重试。")
            details = f"{status} {message}".strip()
            raise BungieAPIError(f"Bungie API 错误：{details}")

        return payload.get("Response")
