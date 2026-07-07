from astrbot.api import AstrBotConfig
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register

from .bungie_client import BungieAPIError, BungieClient
from .intent_parser import parse_intent
from .storage import JsonStorage

MEMBERSHIP_TYPE_NAMES = {
    1: "Xbox",
    2: "PlayStation",
    3: "Steam",
    4: "Blizzard",
    5: "Stadia",
    6: "Epic Games",
    10: "Demon",
    254: "Bungie",
}

CLASS_TYPE_NAMES = {
    0: "泰坦",
    1: "猎人",
    2: "术士",
    3: "未知职业",
}

RACE_TYPE_NAMES = {
    0: "人类",
    1: "觉醒者",
    2: "Exo",
    3: "未知种族",
}

GENDER_TYPE_NAMES = {
    0: "男性",
    1: "女性",
    2: "未知性别",
}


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
        self.storage = JsonStorage("data/plugins/astrbot-plugin-destiny2/bindings.json")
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
            platform_name = MEMBERSHIP_TYPE_NAMES.get(membership_type, "未知平台")

            if code is not None:
                full_name = f"{name}#{code}"
            else:
                full_name = name

            lines.append(
                f"{index}. {full_name}\n"
                f"   平台：{platform_name} ({membership_type})\n"
                f"   membershipId: {membership_id}"
            )

        yield event.plain_result("\n".join(lines))
    @filter.command("d2")
    async def d2(self, event: AstrMessageEvent):
        raw_message = event.message_str.strip()
        parts = raw_message.split(maxsplit=1)

        if len(parts) < 2:
             yield event.plain_result("你可以这样问：/d2 查一下 Yaochien#2399")
             return

        user_text = parts[1].strip()
        parsed = parse_intent(user_text)

        if parsed["intent"] == "unknown":
           yield event.plain_result(f"我还没听懂：{parsed['reason']}")
           return
        
        if parsed["intent"] == "profile_self":
            user_id = event.get_sender_id()
            binding = self.storage.get_binding(str(user_id))

            if not binding:
                yield event.plain_result("你还没有绑定 Destiny 2 账号。先用：/d2bind 玩家名#数字")
                return

            api_key = self.config.get("api_key", "")
            client = BungieClient(api_key=api_key)

            bungie_name = binding.get("bungie_name", "已绑定账号")
            membership_type = binding.get("membership_type")
            membership_id = binding.get("membership_id")
            platform_name = binding.get("platform_name", "未知平台")

            try:
                profile_data = await client.get_profile(
                    membership_type=membership_type,
                    membership_id=membership_id,
                )
            except BungieAPIError as error:
                yield event.plain_result(f"查询角色失败：{error}")
                return

            response = profile_data.get("Response", {})
            characters_data = response.get("characters", {}).get("data", {})

            if not characters_data:
                yield event.plain_result(f"找到了绑定账号，但没有读取到角色数据：{bungie_name}")
                return

            lines = [
                f"{bungie_name}",
                f"平台：{platform_name} ({membership_type})",
                f"角色数：{len(characters_data)}",
                "",
            ]

            for index, character in enumerate(characters_data.values(), start=1):
                class_type = character.get("classType")
                race_type = character.get("raceType")
                gender_type = character.get("genderType")
                light = character.get("light", "未知")
                date_last_played = character.get("dateLastPlayed", "未知")

                class_name = CLASS_TYPE_NAMES.get(class_type, "未知职业")
                race_name = RACE_TYPE_NAMES.get(race_type, "未知种族")
                gender_name = GENDER_TYPE_NAMES.get(gender_type, "未知性别")

                lines.append(
                    f"{index}. {class_name} / {race_name} / {gender_name}\n"
                    f"   光等：{light}\n"
                    f"   最后游玩：{date_last_played}"
                )

            yield event.plain_result("\n".join(lines))
            return

        if parsed["intent"] == "profile":
          bungie_name = parsed["bungie_name"]

          try:
             display_name, display_name_code = self._parse_bungie_name(bungie_name)
          except ValueError as error:
                yield event.plain_result(f"格式不对：{error}")
                return

          api_key = self.config.get("api_key", "")
          client = BungieClient(api_key=api_key)

          try:
              search_data = await client.search_player_by_bungie_name(
                  display_name=display_name,
                  display_name_code=display_name_code,
              )
          except BungieAPIError as error:
              yield event.plain_result(f"查询玩家失败：{error}")
              return

          players = search_data.get("Response", [])

          if not players:
             yield event.plain_result(f"没有找到玩家：{bungie_name}")
             return

          player = players[0]
          membership_type = player.get("membershipType")
          membership_id = player.get("membershipId")
          platform_name = MEMBERSHIP_TYPE_NAMES.get(membership_type, "未知平台")

          try:
              profile_data = await client.get_profile(
                 membership_type=membership_type,
                 membership_id=membership_id,
          )
          except BungieAPIError as error:
              yield event.plain_result(f"查询角色失败：{error}")
              return

          response = profile_data.get("Response", {})
          characters_data = response.get("characters", {}).get("data", {})

          if not characters_data:
             yield event.plain_result(f"找到了玩家，但没有读取到角色数据：{bungie_name}")
             return

          lines = [
              f"{bungie_name}",
              f"平台：{platform_name} ({membership_type})",
              f"角色数：{len(characters_data)}",
              "",
          ]

          for index, character in enumerate(characters_data.values(), start=1):
              class_type = character.get("classType")
              race_type = character.get("raceType")
              gender_type = character.get("genderType")
              light = character.get("light", "未知")
              date_last_played = character.get("dateLastPlayed", "未知")

              class_name = CLASS_TYPE_NAMES.get(class_type, "未知职业")
              race_name = RACE_TYPE_NAMES.get(race_type, "未知种族")
              gender_name = GENDER_TYPE_NAMES.get(gender_type, "未知性别")

              lines.append(
                  f"{index}. {class_name} / {race_name} / {gender_name}\n"
                  f"   光等：{light}\n"
                  f"   最后游玩：{date_last_played}"
              )

          yield event.plain_result("\n".join(lines))
          return

        if parsed["intent"] == "search_player":
           bungie_name = parsed["bungie_name"]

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
            platform_name = MEMBERSHIP_TYPE_NAMES.get(membership_type, "未知平台")

            if code is not None:
               full_name = f"{name}#{code}"
            else:
               full_name = name

            lines.append(
                f"{index}. {full_name}\n"
                f"   平台：{platform_name} ({membership_type})\n"
                f"   membershipId: {membership_id}"
            )

        yield event.plain_result("\n".join(lines))
        return

    @filter.command("d2bind")
    async def d2bind(self, event: AstrMessageEvent):
        raw_message = event.message_str.strip()
        parts = raw_message.split(maxsplit=1)

        if len(parts) < 2:
            yield event.plain_result("用法：/d2bind 玩家名#数字")
            return

        user_id = event.get_sender_id()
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

        player = players[0]
        membership_type = player.get("membershipType")
        membership_id = player.get("membershipId")
        platform_name = MEMBERSHIP_TYPE_NAMES.get(membership_type, "未知平台")

        binding = {
            "bungie_name": bungie_name,
            "membership_type": membership_type,
            "membership_id": membership_id,
            "platform_name": platform_name,
        }

        self.storage.set_binding(str(user_id), binding)

        yield event.plain_result(
            f"绑定成功：{bungie_name}\n"
            f"平台：{platform_name} ({membership_type})\n"
            f"membershipId：{membership_id}"
        )