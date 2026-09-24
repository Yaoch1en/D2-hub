import tempfile
import unittest
from pathlib import Path

from destiny_plugin.models import DestinyAccount
from destiny_plugin.storage import JsonBindingRepository


class BindingRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_round_trip_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            repository = JsonBindingRepository(Path(directory) / "bindings.json")
            account = DestinyAccount("Guardian#0001", 3, "123", "Steam", 3)
            await repository.set("qq:42", account)
            self.assertEqual(await repository.get("qq:42"), account)
            self.assertTrue(await repository.delete("qq:42"))
            self.assertIsNone(await repository.get("qq:42"))

    async def test_reads_legacy_flat_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bindings.json"
            path.write_text(
                '{"42":{"bungie_name":"Guardian#0001",'
                '"membership_type":3,"membership_id":"123",'
                '"platform_name":"Steam"}}',
                encoding="utf-8",
            )
            repository = JsonBindingRepository(path)
            account = await repository.get("42")
            self.assertIsNotNone(account)
            self.assertEqual(account.membership_id, "123")
