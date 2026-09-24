class DestinyError(Exception):
    """插件可以安全展示给用户的基础异常。"""


class InvalidBungieName(DestinyError):
    pass


class PlayerNotFound(DestinyError):
    pass


class BindingNotFound(DestinyError):
    pass


class ProfileNotFound(DestinyError):
    pass


class BungieConfigurationError(DestinyError):
    pass


class BungieAPIError(DestinyError):
    pass


class StorageError(DestinyError):
    pass
