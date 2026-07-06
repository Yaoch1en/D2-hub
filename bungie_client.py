import aiohttp


class BungieAPIError(Exception):
    pass


class BungieClient:
    BASE_URL = "https://www.bungie.net/Platform"

    def __init__(self, api_key: str, timeout: int = 15):
        self.api_key = api_key
        self.timeout = timeout

    async def get_manifest(self) -> dict:
        return await self._request("GET", "/Destiny2/Manifest/")
    
    async def search_player_by_bungie_name(
        self,
        display_name: str,
        display_name_code: int,
        membership_type: int = -1,
    ) -> dict:
        payload = {
            "displayName": display_name,
            "displayNameCode": display_name_code,
        }

        path = f"/Destiny2/SearchDestinyPlayerByBungieName/{membership_type}/"
        return await self._request("POST", path, json=payload)

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        if not self.api_key:
            raise BungieAPIError("Bungie API Key 未配置。")

        url = f"{self.BASE_URL}{path}"
        headers = {
            "X-API-Key": self.api_key,
            "Accept": "application/json",
        }

        timeout = aiohttp.ClientTimeout(total=self.timeout)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.request(method, url, headers=headers, **kwargs) as response:
                if response.status >= 400:
                    text = await response.text()
                    raise BungieAPIError(f"Bungie API HTTP {response.status}: {text}")

                data = await response.json()

        error_code = data.get("ErrorCode")
        if error_code != 1:
            error_status = data.get("ErrorStatus", "Unknown")
            message = data.get("Message", "")
            raise BungieAPIError(f"Bungie API Error {error_code}: {error_status} {message}")

        return data