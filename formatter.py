from .models import CareerSummary, DestinyAccount, ProfileSummary


def format_status(manifest_version: str) -> str:
    return f"Destiny 2 插件运行正常。\nBungie Manifest：{manifest_version}"


def format_account_list(accounts: tuple[DestinyAccount, ...]) -> str:
    lines = [f"找到 {len(accounts)} 个可用账号："]
    for index, account in enumerate(accounts, start=1):
        cross_save = "，Cross Save" if account.cross_save_override else ""
        lines.append(f"{index}. {account.bungie_name}\n   {account.platform_name}{cross_save}")
    return "\n".join(lines)


def format_profile(profile: ProfileSummary) -> str:
    lines = [
        profile.account.bungie_name,
        f"平台：{profile.account.platform_name}",
        f"角色数：{len(profile.characters)}",
        "",
    ]
    for index, character in enumerate(profile.characters, start=1):
        light = character.light if character.light else "未知"
        lines.append(
            f"{index}. {character.class_name} / {character.race_name} / "
            f"{character.gender_name}\n"
            f"   光等：{light}\n"
            f"   最后游玩：{character.last_played}"
        )
    return "\n".join(lines)


def format_career(career: CareerSummary) -> str:
    lines = [
        f"{career.account.bungie_name} 的生涯概览",
        f"平台：{career.account.platform_name}",
        "活动时长不含轨道、社交空间等挂机时间；总在线包含这些时间。",
        "",
    ]
    for character in career.characters:
        lines.append(
            f"{character.class_name}：活动 {_hours(character.activity_seconds)} 小时 / "
            f"总在线 {_hours(character.online_minutes * 60)} 小时"
        )
    lines.extend(
        [
            "",
            f"合计：活动 {_hours(career.activity_seconds)} 小时 / "
            f"总在线 {_hours(career.online_minutes * 60)} 小时",
        ]
    )
    return "\n".join(lines)


def _hours(seconds: float) -> str:
    return f"{seconds / 3600:.1f}"
