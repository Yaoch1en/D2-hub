from astrbot.api.event import filter,AstrMessageEvent
from astrbot.api.star import Context, Star, register

@register(
    "astrbot_plugin_destiny2",
    "yaochien",
    "Destiny 2 / Bungie natural language query plugin for AstrBot.",
    "0.1.0",
)
class Destiny2Plugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)

    @filter.command("d2ping")
    async def d2ping(self, event: AstrMessageEvent):
        yield event.plain_result("Destiny2 插件已加载。")