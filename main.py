from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, StarTools, register

from .bungie_client import BungieClient
from .errors import DestinyError
from .formatter import (
    format_account_list,
    format_career,
    format_profile,
    format_status,
)
from .services import DestinyService
from .storage import JsonBindingRepository

HELP_TEXT = """Destiny 2 查询助手

/d2 status - 检查配置与 Bungie API
/d2 search 玩家名#编号 - 搜索玩家
/d2 bind 玩家名#编号 - 绑定自己的账号
/d2 unbind - 解除绑定
/d2 profile [玩家名#编号] - 查看角色资料；不填则查询自己
/d2 career [玩家名#编号] - 查看生涯时长；不填则查询自己
/d2 help - 显示本帮助"""


@register(
    "astrbot_plugin_destiny2",
    "yaochien",
    "Destiny 2 玩家资料与生涯查询助手",
    "1.0.0",
)
class Destiny2Plugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config or {}
        try:
            timeout = int(self.config.get("timeout", 15))
        except (TypeError, ValueError):
            timeout = 15
        self.client = BungieClient(
            api_key=str(self.config.get("api_key", "")).strip(),
            timeout=timeout,
        )
        data_dir = StarTools.get_data_dir("astrbot_plugin_destiny2")
        repository = JsonBindingRepository(data_dir / "bindings.json")
        self.service = DestinyService(self.client, repository)

    @filter.command_group("d2")
    def d2(self):
        """Destiny 2 查询助手。"""
        pass

    @d2.command("help")
    async def d2_help(self, event: AstrMessageEvent):
        """显示 Destiny 2 插件帮助。"""
        yield event.plain_result(HELP_TEXT)

    @d2.command("status")
    async def d2_status(self, event: AstrMessageEvent):
        """检查 Bungie API 配置和连接状态。"""
        if not self.client.api_key:
            yield event.plain_result("Bungie API Key 尚未配置，请先在插件配置中填写。")
            return
        try:
            version = await self.service.check_api()
            yield event.plain_result(format_status(version))
        except DestinyError as error:
            yield event.plain_result(f"连接检查失败：{error}")
        except Exception:
            logger.exception("Destiny 2 status check failed unexpectedly")
            yield event.plain_result("连接检查失败：插件遇到了未预期的错误，请查看 AstrBot 日志。")

    @d2.command("search")
    async def d2_search(self, event: AstrMessageEvent, bungie_name: str):
        """搜索 BungieName，例如：/d2 search Yaochien#2399。"""
        try:
            accounts = await self.service.search_accounts(bungie_name)
            yield event.plain_result(format_account_list(accounts))
        except DestinyError as error:
            yield event.plain_result(f"搜索失败：{error}")
        except Exception:
            logger.exception("Destiny 2 player search failed unexpectedly")
            yield event.plain_result("搜索失败：插件遇到了未预期的错误，请查看 AstrBot 日志。")

    @d2.command("bind")
    async def d2_bind(self, event: AstrMessageEvent, bungie_name: str):
        """绑定当前用户的 Destiny 2 账号。"""
        try:
            account = await self.service.bind(self._user_key(event), bungie_name)
            yield event.plain_result(
                f"绑定成功：{account.bungie_name}\n平台：{account.platform_name}"
            )
        except DestinyError as error:
            yield event.plain_result(f"绑定失败：{error}")
        except Exception:
            logger.exception("Destiny 2 account binding failed unexpectedly")
            yield event.plain_result("绑定失败：插件遇到了未预期的错误，请查看 AstrBot 日志。")

    @d2.command("unbind")
    async def d2_unbind(self, event: AstrMessageEvent):
        """解除当前用户的 Destiny 2 账号绑定。"""
        try:
            removed = await self.service.unbind(self._user_key(event))
            message = "解绑成功。" if removed else "你还没有绑定 Destiny 2 账号。"
            yield event.plain_result(message)
        except DestinyError as error:
            yield event.plain_result(f"解绑失败：{error}")
        except Exception:
            logger.exception("Destiny 2 account unbinding failed unexpectedly")
            yield event.plain_result("解绑失败：插件遇到了未预期的错误，请查看 AstrBot 日志。")

    @d2.command("profile")
    async def d2_profile(self, event: AstrMessageEvent, bungie_name: str = ""):
        """查询角色资料；省略 BungieName 时查询已绑定账号。"""
        try:
            profile = await self.service.get_profile(self._user_key(event), bungie_name or None)
            yield event.plain_result(format_profile(profile))
        except DestinyError as error:
            yield event.plain_result(f"查询失败：{error}")
        except Exception:
            logger.exception("Destiny 2 profile query failed unexpectedly")
            yield event.plain_result("查询失败：插件遇到了未预期的错误，请查看 AstrBot 日志。")

    @d2.command("career")
    async def d2_career(self, event: AstrMessageEvent, bungie_name: str = ""):
        """查询生涯时长；省略 BungieName 时查询已绑定账号。"""
        try:
            career = await self.service.get_career(self._user_key(event), bungie_name or None)
            yield event.plain_result(format_career(career))
        except DestinyError as error:
            yield event.plain_result(f"查询失败：{error}")
        except Exception:
            logger.exception("Destiny 2 career query failed unexpectedly")
            yield event.plain_result("查询失败：插件遇到了未预期的错误，请查看 AstrBot 日志。")

    @staticmethod
    def _user_key(event: AstrMessageEvent) -> str:
        sender_id = str(event.get_sender_id())
        get_platform_name = getattr(event, "get_platform_name", None)
        if callable(get_platform_name):
            return f"{get_platform_name() or 'unknown'}:{sender_id}"
        return sender_id

    async def terminate(self):
        """释放插件持有的网络连接。"""
        await self.client.close()
