from astrbot.api import AstrBotConfig
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register

from .bungie_client import BungieAPIError, BungieClient


@register(
    "astrbot_plugin_destiny2",
    "yaochien",
    "Destiny 2 / Bungie natural language query plugin for AstrBot.",
    "0.1.0",
)
class Destiny2Plugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
    def _parse_bungie_name(self, bungie_name: str):
          bungie_name = bungie_name.strip().replace("＃", "#")

          if "#" not in bungie_name:
            raise ValueError("BungieName 格式应为：名字#数字")

          display_name, display_name_code_text = bungie_name.rsplit("#", 1)
          display_name = display_name.strip()
          display_name_code_text = display_name_code_text.strip()

          if not display_name:
            raise ValueError("名字不能为空。")

          if not display_name_code_text.isdigit():
            raise ValueError("# 后面必须是数字。")

          return display_name, int(display_name_code_text)

    @filter.command("d2ping")
    async def d2ping(self, event: AstrMessageEvent):
        yield event.plain_result("Destiny2 插件已加载。")

    @filter.command("d2config")
    async def d2config(self, event: AstrMessageEvent):
        api_key = self.config.get("api_key", "")
        locale = self.config.get("locale", "zh-chs")
        use_image = self.config.get("use_image", True)

        if api_key:
            masked_key = api_key[:4] + "..." + api_key[-4:]
            api_key_status = f"已填写：{masked_key}"
        else:
            api_key_status = "未填写"

        result = (
            "Destiny2 插件配置：\n"
            f"API Key：{api_key_status}\n"
            f"语言：{locale}\n"
            f"长文本转图片：{use_image}"
        )

        yield event.plain_result(result)

    @filter.command("d2api")
    async def d2api(self, event: AstrMessageEvent):
        api_key = self.config.get("api_key", "")
        client = BungieClient(api_key=api_key)

        try:
            data = await client.get_manifest()
        except BungieAPIError as error:
            yield event.plain_result(f"Bungie API 测试失败：{error}")
            return

        response = data.get("Response", {})
        version = response.get("version", "未知版本")
        error_status = data.get("ErrorStatus", "Unknown")

        result = (
            "Bungie API 测试成功。\n"
            f"状态：{error_status}\n"
            f"Manifest 版本：{version}"
        )

        yield event.plain_result(result)

    @filter.command("d2player")
    async def d2player(self, event: AstrMessageEvent):
        raw_message = event.message_str.strip()
        parts = raw_message.split(maxsplit=1)

        if len(parts) < 2:
            yield event.plain_result("用法：/d2player 玩家名#数字")
            return

        bungie_name = parts[1].strip()

        try:
            display_name, display_name_code = self._parse_bungie_name(bungie_name)
        except ValueError as error:
            yield event.plain_result(f"格式不对：{error}")
            return

        api_key = self.config.get("api_key", "")
        client = BungieClient(api_key=api_key)

        try:
            data = await client.search_player_by_bungie_name(
                display_name=display_name,
                display_name_code=display_name_code,
            )
        except BungieAPIError as error:
            yield event.plain_result(f"查询失败：{error}")
            return

        players = data.get("Response", [])

        if not players:
            yield event.plain_result(f"没有找到玩家：{bungie_name}")
            return

        lines = [f"找到 {len(players)} 个匹配玩家："]

        for index, player in enumerate(players, start=1):
            name = player.get("bungieGlobalDisplayName") or player.get("displayName", "未知")
            code = player.get("bungieGlobalDisplayNameCode")
            membership_type = player.get("membershipType")
            membership_id = player.get("membershipId")

            if code is not None:
                full_name = f"{name}#{code}"
            else:
                full_name = name

            lines.append(
                f"{index}. {full_name}\n"
                f"   membershipType: {membership_type}\n"
                f"   membershipId: {membership_id}"
            )

        yield event.plain_result("\n".join(lines))
         