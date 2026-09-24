import unittest

from destiny_plugin.models import DestinyAccount
from destiny_plugin.services import DestinyService


class FakeBindings:
    def __init__(self):
        self.account = None

    async def get(self, user_key):
        return self.account

    async def set(self, user_key, account):
        self.account = account

    async def delete(self, user_key):
        removed = self.account is not None
        self.account = None
        return removed


class FakeClient:
    async def search_player(self, display_name, display_name_code):
        return [
            {
                "bungieGlobalDisplayName": display_name,
                "bungieGlobalDisplayNameCode": display_name_code,
                "membershipType": 3,
                "membershipId": "123",
                "crossSaveOverride": 3,
            }
        ]

    async def get_profile(self, membership_type, membership_id):
        return {
            "characters": {
                "data": {
                    "c1": {
                        "classType": 0,
                        "raceType": 0,
                        "genderType": 0,
                        "light": 2000,
                        "dateLastPlayed": "2026-09-01T00:00:00Z",
                        "minutesPlayedTotal": "120",
                    }
                }
            }
        }

    async def get_account_stats(self, membership_type, membership_id):
        def mode(seconds):
            return {"allTime": {"secondsPlayed": {"basic": {"value": seconds}}}}

        return {
            "characters": [
                {
                    "characterId": "c1",
                    "results": {
                        "allPvE": mode(3600),
                        "allPvP": mode(1800),
                        "allPvECompetitive": mode(600),
                    },
                }
            ]
        }


class DestinyServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bindings = FakeBindings()
        self.service = DestinyService(FakeClient(), self.bindings)

    async def test_bind_and_profile(self):
        account = await self.service.bind("qq:42", "Guardian#0001")
        expected = DestinyAccount("Guardian#0001", 3, "123", "Steam", 3)
        self.assertEqual(account, expected)
        profile = await self.service.get_profile("qq:42")
        self.assertEqual(profile.characters[0].class_name, "泰坦")
        self.assertEqual(profile.characters[0].online_minutes, 120)

    async def test_career_uses_account_stats(self):
        await self.service.bind("qq:42", "Guardian#0001")
        career = await self.service.get_career("qq:42")
        self.assertEqual(career.activity_seconds, 6000)
        self.assertEqual(career.online_minutes, 120)
