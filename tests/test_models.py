import unittest

from destiny_plugin.errors import InvalidBungieName
from destiny_plugin.models import BungieName, DestinyAccount


class BungieNameTests(unittest.TestCase):
    def test_parses_fullwidth_separator_and_pads_code(self):
        name = BungieName.parse(" Yaochien＃99 ")
        self.assertEqual(name.display_name, "Yaochien")
        self.assertEqual(name.code, 99)
        self.assertEqual(str(name), "Yaochien#0099")

    def test_rejects_missing_code(self):
        with self.assertRaises(InvalidBungieName):
            BungieName.parse("Yaochien")


class DestinyAccountTests(unittest.TestCase):
    def test_builds_account_from_bungie_response(self):
        account = DestinyAccount.from_api(
            {
                "bungieGlobalDisplayName": "Yaochien",
                "bungieGlobalDisplayNameCode": 2399,
                "membershipType": 3,
                "membershipId": "123",
                "crossSaveOverride": 3,
            }
        )
        self.assertEqual(account.bungie_name, "Yaochien#2399")
        self.assertEqual(account.platform_name, "Steam")
        self.assertEqual(account.cross_save_override, 3)
