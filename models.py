import re
from dataclasses import asdict, dataclass
from typing import Any

from .errors import InvalidBungieName

MEMBERSHIP_TYPE_NAMES = {
    1: "Xbox",
    2: "PlayStation",
    3: "Steam",
    4: "Blizzard",
    5: "Stadia",
    6: "Epic Games",
    10: "Demon",
    20: "Marathon",
    254: "Bungie",
}
CLASS_TYPE_NAMES = {0: "泰坦", 1: "猎人", 2: "术士", 3: "未知职业"}
RACE_TYPE_NAMES = {0: "人类", 1: "觉醒者", 2: "Exo", 3: "未知种族"}
GENDER_TYPE_NAMES = {0: "男性", 1: "女性", 2: "未知性别"}

_BUNGIE_NAME_PATTERN = re.compile(r"^(.+?)[#＃](\d{1,4})$")


@dataclass(frozen=True)
class BungieName:
    display_name: str
    code: int

    @classmethod
    def parse(cls, value: str) -> "BungieName":
        normalized = value.strip().replace("＃", "#")
        match = _BUNGIE_NAME_PATTERN.fullmatch(normalized)
        if not match or not match.group(1).strip():
            raise InvalidBungieName("格式应为“玩家名#编号”，例如 Yaochien#2399。")
        return cls(match.group(1).strip(), int(match.group(2)))

    def __str__(self) -> str:
        return f"{self.display_name}#{self.code:04d}"


@dataclass(frozen=True)
class DestinyAccount:
    bungie_name: str
    membership_type: int
    membership_id: str
    platform_name: str
    cross_save_override: int = 0

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "DestinyAccount":
        membership_type = int(data.get("membershipType", 0) or 0)
        name = data.get("bungieGlobalDisplayName") or data.get("displayName") or "未知玩家"
        code = data.get("bungieGlobalDisplayNameCode")
        bungie_name = f"{name}#{int(code):04d}" if code is not None else str(name)
        return cls(
            bungie_name=bungie_name,
            membership_type=membership_type,
            membership_id=str(data.get("membershipId", "")),
            platform_name=MEMBERSHIP_TYPE_NAMES.get(membership_type, "未知平台"),
            cross_save_override=int(data.get("crossSaveOverride", 0) or 0),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DestinyAccount":
        membership_type = int(data["membership_type"])
        return cls(
            bungie_name=str(data["bungie_name"]),
            membership_type=membership_type,
            membership_id=str(data["membership_id"]),
            platform_name=str(
                data.get("platform_name") or MEMBERSHIP_TYPE_NAMES.get(membership_type, "未知平台")
            ),
            cross_save_override=int(data.get("cross_save_override", 0) or 0),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CharacterSummary:
    character_id: str
    class_name: str
    race_name: str
    gender_name: str
    light: int
    last_played: str
    online_minutes: int


@dataclass(frozen=True)
class ProfileSummary:
    account: DestinyAccount
    characters: tuple[CharacterSummary, ...]


@dataclass(frozen=True)
class CharacterCareer:
    class_name: str
    activity_seconds: float
    online_minutes: int


@dataclass(frozen=True)
class CareerSummary:
    account: DestinyAccount
    characters: tuple[CharacterCareer, ...]

    @property
    def activity_seconds(self) -> float:
        return sum(item.activity_seconds for item in self.characters)

    @property
    def online_minutes(self) -> int:
        return sum(item.online_minutes for item in self.characters)
