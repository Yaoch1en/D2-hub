from intent_parser import parse_intent


texts = [
    "查一下 Yaochien#2399",
    "帮我看看 Yaochien#2399 的角色",
    "Yaochien#2399",
    "查一下这个人",
    "我的角色",
    "我光等多少",
    "看看我的账号",
]

for text in texts:
    print(text)
    print(parse_intent(text))
    print()