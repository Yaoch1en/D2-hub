import re


BUNGIE_NAME_PATTERN = re.compile(r"([^\s#＃]+)[#＃](\d+)")


def normalize_text(text: str) -> str:
    text = text.strip()
    text = text.replace("＃", "#")
    text = text.replace("／", "/")
    return text


def extract_bungie_name(text: str):
    match = BUNGIE_NAME_PATTERN.search(text)

    if not match:
        return None

    name = match.group(1)
    code = match.group(2)

    return f"{name}#{code}"


def parse_intent(text: str) -> dict:
    text = normalize_text(text)
    bungie_name = extract_bungie_name(text)

    if not bungie_name:
        self_words = ["我", "我的", "自己", "本人"]
        profile_words = ["角色", "光等", "装备", "职业", "账号", "档案"]

        if any(word in text for word in self_words) and any(word in text for word in profile_words):
            return {
                "intent": "profile_self",
                "bungie_name": None,
                "reason": "",
            }

        return {
            "intent": "unknown",
            "bungie_name": None,
            "reason": "没有找到 BungieName",
            }

    profile_words = ["角色", "光等", "装备", "职业", "账号", "档案"]
    search_words = ["查", "搜索", "找", "看看", "看一下"]

    if any(word in text for word in profile_words):
        return {
            "intent": "profile",
            "bungie_name": bungie_name,
            "reason": "",
        }

    if any(word in text for word in search_words):
        return {
            "intent": "search_player",
            "bungie_name": bungie_name,
            "reason": "",
        }

    return {
        "intent": "search_player",
        "bungie_name": bungie_name,
        "reason": "",
    }