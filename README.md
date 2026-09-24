# AstrBot Destiny 2 查询助手

一个只读的 Destiny 2 / Bungie 查询插件。支持搜索玩家、绑定账号、查看角色资料和生涯时长。

## 安装与配置

1. 将本仓库放入 AstrBot 的 `data/plugins/astrbot_plugin_destiny2` 目录。
2. 在 [Bungie Application](https://www.bungie.net/en/Application) 创建应用并取得 API Key。
3. 在 AstrBot WebUI 的插件配置中填写 `api_key`。
4. 重载插件，然后使用 `/d2 status` 检查连接。

插件只进行公开数据读取，不需要 Bungie OAuth，也不会执行装备、转移物品等写操作。

## 命令

| 命令 | 功能 |
| --- | --- |
| `/d2 help` | 查看帮助 |
| `/d2 status` | 检查配置和 Bungie API |
| `/d2 search 玩家名#编号` | 搜索玩家账号 |
| `/d2 bind 玩家名#编号` | 为当前聊天用户绑定账号 |
| `/d2 unbind` | 解除绑定 |
| `/d2 profile` | 查询已绑定账号的角色资料 |
| `/d2 profile 玩家名#编号` | 查询指定玩家的角色资料 |
| `/d2 career` | 查询已绑定账号的生涯时长 |
| `/d2 career 玩家名#编号` | 查询指定玩家的生涯时长 |

## 生涯时长说明

- 活动时长来自 Bungie Historical Stats 中的 PvE、PvP 和 PvE Competitive 活动统计。
- 总在线时长来自角色资料的 `minutesPlayedTotal`，可能包含轨道、社交空间和挂机时间。
- Bungie 隐私设置、API 维护和历史数据缺失都可能影响结果。

## 数据与安全

- API Key 保存在 AstrBot 的插件配置中，不写入本仓库。
- 用户绑定保存在 `data/plugin_data/astrbot_plugin_destiny2/bindings.json`。
- 绑定写入采用异步锁和临时文件替换，避免同一 AstrBot 进程内的并发覆盖。

## 开发

```powershell
python -m unittest discover -s tests -t . -v
ruff check .
ruff format --check .
```
