import asyncio
import json
from pathlib import Path
from typing import Any

from .errors import StorageError
from .models import DestinyAccount


class JsonBindingRepository:
    """使用单进程异步锁和原子替换保存用户绑定。"""

    def __init__(self, file_path: Path):
        self.file_path = file_path
        self._lock = asyncio.Lock()

    async def get(self, user_key: str) -> DestinyAccount | None:
        async with self._lock:
            data = self._load()
            raw = data["bindings"].get(user_key)
            if raw is None:
                return None
            try:
                return DestinyAccount.from_dict(raw)
            except (KeyError, TypeError, ValueError) as error:
                raise StorageError("账号绑定数据格式错误，请先解绑后重新绑定。") from error

    async def set(self, user_key: str, account: DestinyAccount) -> None:
        async with self._lock:
            data = self._load()
            data["bindings"][user_key] = account.to_dict()
            self._save(data)

    async def delete(self, user_key: str) -> bool:
        async with self._lock:
            data = self._load()
            removed = data["bindings"].pop(user_key, None) is not None
            if removed:
                self._save(data)
            return removed

    def _load(self) -> dict[str, Any]:
        if not self.file_path.exists():
            return {"version": 1, "bindings": {}}
        try:
            text = self.file_path.read_text(encoding="utf-8")
            raw = json.loads(text) if text.strip() else {}
        except (OSError, json.JSONDecodeError) as error:
            raise StorageError("无法读取账号绑定数据，请检查插件数据文件。") from error

        if not isinstance(raw, dict):
            raise StorageError("账号绑定数据格式错误。")
        if "bindings" not in raw:
            raw = {"version": 1, "bindings": raw}
        if not isinstance(raw.get("bindings"), dict):
            raise StorageError("账号绑定数据格式错误。")
        return raw

    def _save(self, data: dict[str, Any]) -> None:
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.file_path.with_suffix(self.file_path.suffix + ".tmp")
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(self.file_path)
        except OSError as error:
            raise StorageError("无法保存账号绑定数据，请检查数据目录权限。") from error
