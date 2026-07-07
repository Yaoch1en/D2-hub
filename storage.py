import json
from pathlib import Path


class JsonStorage:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)

    def _load_all(self) -> dict:
        if not self.file_path.exists():
            return {}

        text = self.file_path.read_text(encoding="utf-8")

        if not text.strip():
            return {}

        return json.loads(text)

    def _save_all(self, data: dict):
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        text = json.dumps(data, ensure_ascii=False, indent=2)
        self.file_path.write_text(text, encoding="utf-8")

    def get_binding(self, user_id: str):
        data = self._load_all()
        return data.get(user_id)

    def set_binding(self, user_id: str, binding: dict):
        data = self._load_all()
        data[user_id] = binding
        self._save_all(data)

    def delete_binding(self, user_id: str):
        data = self._load_all()

        if user_id in data:
            del data[user_id]
            self._save_all(data)