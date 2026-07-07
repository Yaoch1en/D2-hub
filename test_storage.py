from storage import JsonStorage


storage = JsonStorage("test_bindings.json")

storage.set_binding(
    "2460728577",
    {
        "bungie_name": "Yaochien#2399",
        "membership_type": 6,
        "membership_id": "4611686018534274656",
        "platform_name": "Epic Games",
    },
)

print(storage.get_binding("2460728577"))