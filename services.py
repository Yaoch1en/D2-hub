from typing import Any

from .bungie_client import BungieClient
from .errors import BindingNotFound, PlayerNotFound, ProfileNotFound
from .models import (
    CLASS_TYPE_NAMES,
    GENDER_TYPE_NAMES,
    RACE_TYPE_NAMES,
    BungieName,
    CareerSummary,
    CharacterCareer,
    CharacterSummary,
    DestinyAccount,
    ProfileSummary,
)
from .storage import JsonBindingRepository


class DestinyService:
    def __init__(self, client: BungieClient, bindings: JsonBindingRepository):
        self.client = client
        self.bindings = bindings

    async def check_api(self) -> str:
        manifest = await self.client.get_manifest()
        return str(manifest.get("version", "未知版本"))

    async def search_accounts(self, value: str) -> tuple[DestinyAccount, ...]:
        name = BungieName.parse(value)
        raw_accounts = await self.client.search_player(name.display_name, name.code)
        accounts = tuple(DestinyAccount.from_api(item) for item in raw_accounts)
        if not accounts:
            raise PlayerNotFound(f"没有找到玩家 {name}。")
        return accounts

    async def resolve_account(self, value: str) -> DestinyAccount:
        accounts = await self.search_accounts(value)
        if len(accounts) == 1:
            return accounts[0]
        for account in accounts:
            if account.cross_save_override == account.membership_type:
                return account
        for account in accounts:
            if account.cross_save_override:
                return account
        return accounts[0]

    async def bind(self, user_key: str, value: str) -> DestinyAccount:
        account = await self.resolve_account(value)
        await self.bindings.set(user_key, account)
        return account

    async def unbind(self, user_key: str) -> bool:
        return await self.bindings.delete(user_key)

    async def get_profile(self, user_key: str, value: str | None = None) -> ProfileSummary:
        account = await self._target_account(user_key, value)
        raw_profile = await self.client.get_profile(account.membership_type, account.membership_id)
        characters = self._parse_characters(raw_profile)
        if not characters:
            raise ProfileNotFound(f"没有读取到 {account.bungie_name} 的角色数据。")
        return ProfileSummary(account=account, characters=characters)

    async def get_career(self, user_key: str, value: str | None = None) -> CareerSummary:
        profile = await self.get_profile(user_key, value)
        raw_stats = await self.client.get_account_stats(
            profile.account.membership_type, profile.account.membership_id
        )
        raw_character_stats = raw_stats.get("characters", [])
        if not raw_character_stats:
            raise ProfileNotFound("没有读取到公开生涯统计，可能受到 Bungie 隐私设置影响。")
        stats_by_character = {
            str(item.get("characterId")): item.get("results", {})
            for item in raw_character_stats
            if isinstance(item, dict)
        }

        career = []
        for character in profile.characters:
            results = stats_by_character.get(character.character_id, {})
            activity_seconds = sum(
                self._stat_value(results, mode, "secondsPlayed")
                for mode in ("allPvE", "allPvP", "allPvECompetitive")
            )
            career.append(
                CharacterCareer(
                    class_name=character.class_name,
                    activity_seconds=activity_seconds,
                    online_minutes=character.online_minutes,
                )
            )
        return CareerSummary(profile.account, tuple(career))

    async def _target_account(self, user_key: str, value: str | None) -> DestinyAccount:
        if value:
            return await self.resolve_account(value)
        account = await self.bindings.get(user_key)
        if account is None:
            raise BindingNotFound("你还没有绑定账号，请使用 /d2 bind 玩家名#编号。")
        return account

    @staticmethod
    def _parse_characters(raw_profile: dict[str, Any]) -> tuple[CharacterSummary, ...]:
        raw_characters = raw_profile.get("characters", {}).get("data", {})
        characters = []
        for character_id, item in raw_characters.items():
            try:
                online_minutes = int(item.get("minutesPlayedTotal", 0) or 0)
            except (TypeError, ValueError):
                online_minutes = 0
            try:
                light = int(item.get("light", 0) or 0)
            except (TypeError, ValueError):
                light = 0
            characters.append(
                CharacterSummary(
                    character_id=str(character_id),
                    class_name=CLASS_TYPE_NAMES.get(item.get("classType"), "未知职业"),
                    race_name=RACE_TYPE_NAMES.get(item.get("raceType"), "未知种族"),
                    gender_name=GENDER_TYPE_NAMES.get(item.get("genderType"), "未知性别"),
                    light=light,
                    last_played=str(item.get("dateLastPlayed", "未知")),
                    online_minutes=online_minutes,
                )
            )
        return tuple(sorted(characters, key=lambda item: item.last_played, reverse=True))

    @staticmethod
    def _stat_value(results: dict[str, Any], mode: str, stat_name: str) -> float:
        try:
            return float(results[mode]["allTime"][stat_name]["basic"]["value"] or 0)
        except (KeyError, TypeError, ValueError):
            return 0.0
