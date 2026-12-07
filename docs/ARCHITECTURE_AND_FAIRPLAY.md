# 《灵符对弈》多人联机全栈架构评估与良心商业化设计 (`ARCHITECTURE_AND_FAIRPLAY.md`)

> 本文件作为主控仓权威设计说明，涵盖服务端架构评估、1–5 人弹性多人联机玩法设计、3 大运行时底座跨端方案、Git LFS 与小游戏 `< 4 MiB` 首包瘦身，以及「不肝、不氪、不像上班、随时玩」良心商业化硬约束。

---

## 1. 服务端架构评估：上游零侵入平台服 + 独立 1–5 人多人战斗服

### 1.1 架构可行性评估结论：**高度合适，已按此方案完整落地**

| 维度 | 方案设计 | 评估结论与工程收益 |
|---|---|---|
| **局外平台服（`server-platform/`）** | 以 `luyuan-cpp/xuanming-server-mmo@921f7e89` 为干净单提交基线建立 `luyuan-cpp/lingfuduiyi-server-platform`，保留 `upstream` 远端与 `sync_upstream_bugfix.ps1`；《灵符对弈》全部局外业务严格隔离在独立目录 `go/lf_lobby/` 中，**零修改上游原有文件**。 | 上游修复并发、网络、安全或通用框架 Bug 时，可直接按提交 SHA `cherry-pick`，冲突率趋近于 0；同时不携带上游 1.4+ GB 历史包袱，换电脑克隆秒级完成。 |
| **独立多人实时战斗服（`server-battle/`）** | **不依赖** `xuanming-server-mmo` 原回合制 MMO 战斗服；新建零第三方依赖 Go 权威战斗服 `luyuan-cpp/lingfuduiyi-server-battle`，原生内置 RFC 6455 WebSocket（WSS/WS）与 CORS。 | 卡牌对弈（换牌/借气符/灵气曲线/7 随从位/法器/英雄技能/1–5 人秘境首领缩放/秘境奇遇）与 MMO 地图场景模型完全正交；独立部署使战斗服可按房间数水平扩缩容，单房间状态轻量、无锁跨房竞争。 |
| **解耦通信边界** | 平台服 ↔ 战斗服仅通过 **3 条轻量接口** 对接：① HMAC-SHA256 签名建房（`POST /internal/rooms`）；② 鉴权与一键断线重连票据（`POST /api/v1/rooms/reconnect` + WS `token`）；③ 签名且按 `room_id` 幂等的结算回调（`POST /api/v1/match/settle`，含 5xx 3 次退避重试）。 | 任意一侧升级互不破坏内部数据结构；`LF_ENV=production` 强制拒绝弱密钥，无签名请求直接 `401` 拦截。 |
| **WebGL / 小游戏兼容性** | 全接口默认放行 CORS 预检（`OPTIONS 204` + `Access-Control-Allow-Origin: *`），全量响应体采用 **Unity `JsonUtility` 兼容的扁平数组结构**，严禁裸 TCP Socket。 | 一套协议同时跑通 PC、移动/鸿蒙与国内外全部小游戏/网页底座，零反序列化失败。 |

---

## 2. 1–5 人弹性多人联机玩法设计与「克制扩展」原则

《灵符对弈》不设强制凑齐固定人数才能开局的门槛，房间容量统一为 **`min_players = 1`、`max_players = 5`**，**1 到 5 人均可随时一键开战**：

1. **单人秒开（1 人即战，零等待）**：
   - 秘境共斗（`coop_raid`）与教学试炼（`tutorial`）1 人点开即打 6 大道家首领（`守门小道` → `星坛掌教`）；
   - 1v1 切磋（`duel_pvp`）在仅 1 人开局时由权威战斗服自动匹配云台 AI 道友（`fill_ai_opponent: true`），绝不卡死在匹配界面。
2. **1–5 人弹性秘境共斗（`coop_raid` 核心开黑模式）**：
   - 1、2、3、4、5 人任意人数直接开战，6 位秘境首领元气按 `BaseHP + (N - 1) × HPPerExtraPlayer` 与护盾 `N × 2` 动态缩放；
   - 每名玩家独立操纵 30 张构筑牌组、英雄技能（沈青岚`剑气斩` / 苏小铃`灵符引` / 胡百草`回春丹`）、灵气（1→10）与 7 随从席位，同步协力破盾与斩杀；
   - 配套 **不可拆整队弹性补位匹配**（`/api/v1/match/enqueue`）：2–4 人亲友预组队作为原子整体与散人精确拼满 5 人，任一队员取消即整队撤出，绝不拆散亲友。
3. **2 人标准 1v1 实时对弈（`duel_pvp`）与 2–5 人论道擂台桌（`arena_table`）**：
   - `duel_pvp` 完整落地先手 3 张 / 后手 4 张 + 系统补偿法术 **「借气符」**、权威换牌、嘲讽保护、疲劳扣血与手牌隐私隔离；
   - `arena_table` 支持 2–5 人同桌轮番对弈决出魁首。
4. **克制扩展边界**：
   - 仅保留真正提升策略乐趣与复玩性的轻量机制：**第 2/4 回合秘境奇遇（支持重随/跳过）**、**无人值守 5 周五行轮换词缀（进局冻结防跳变）**、**10 季无焦虑徽章追忆**与**春节同乐烟花**；绝不堆砌宠物养成、强化升星、大世界跑图等与卡牌棋盘无关的系统。

---

## 3. 全主流热门平台 Unity 7000 客户端（3 大运行时底座 + 1 层 `IPlatformService`）

- **PC / 桌面端底座（`DesktopPlatformService`）**：覆盖 Steam（含 Steam Deck）、WeGame、Epic Games Store、TapTap PC、itch.io；键鼠 + 手柄双输入、Steamworks 票据/好友邀请/云存档适配、16:9 / 16:10 宽屏安全区。
- **原生移动端底座（`MobilePlatformService`）**：覆盖 TapTap、好游快爆、B 站游戏中心、4399、App Store（国区/海外）、Google Play、华为/小米/OPPO/vivo/应用宝及 **鸿蒙原生（HarmonyOS NEXT）**；触控手势、刘海/折叠屏 `LingfuSafeAreaFitter`、Android/iOS ASTC 6x6 自动导入压缩。
- **WebGL / WASM 小游戏与网页底座（`WebMiniGamePlatformService` + `LingfuPlatformBridge.jslib`）**：覆盖微信（`wx.*`）、抖音（`tt.*`）、快手（`ks.*`）、QQ、B 站、支付宝、厂商快游戏以及 Discord Activities、YouTube Playables、Poki、CrazyGames、Telegram Mini Apps；自动识别容器 WebSocket，严格走 WSS/HTTPS，通过 `tools/build_cdn_bundles.py` 将首包压至 **2.57 MiB（< 4 MiB 红线）**，其余 6 套棋盘、121 张卡图与 30 套 FX 图集走 CDN 远端分包按需拉取。
- **主机平台预留（`ConsolePlatformService` + `LingfuUiFocusNavigator`）**：预留 Switch / Switch 2、PS5、Xbox Series X|S 统一手柄与 UI 焦点导航，场景完整挂载 UGUI `EventSystem` 与 `StandaloneInputModule`。

---

## 4. 玩家体验四条硬红线与按端分层良心商业化（写进服务端启动校验与客户端守卫）

### 四条硬红线（`fairplay.Validate()` + `LingfuFairPlayGuard` 双端强校验）
1. **不像上班**：无体力限制（`no_stamina_wall == true`）、无强制每日一条龙、无滚服战力榜；配备 **4 周滚存灵玉蓄水池**（每周 400、封顶 1,600，抗时钟回拨），请假出差回归不血亏。
2. **不氪（零 Pay-to-Win）**：商城、通行证、卡背与外观全量硬锁 `combat_bonus == 0`、`is_gacha == false`，严禁概率抽卡赌数值；全部 108 张可收集卡零付费壁垒自由构筑与粉尘合成。
3. **不肝（随时玩、随时停）**：单局 3–12 分钟紧凑节奏，支持 1 人秒开、1–5 人随时开黑与断线票据重连。
4. **无痛成长**：往季徽章通过满级溢出积分永久免费追忆（零绝版焦虑）。

### 按端分层良心变现体系
- **PC / 主机端**：低价买断本体（`game_pc_base_buyout`）+ 7.5 折四人同游包 / 7 折五行五黑满编包 + **房主拥有全队 1–5 人共享**的秘境扩展 DLC（`dlc_spring_jade_realm` 霜松剑坪、`dlc_star_altar_chronicles` 太虚星坛）。
- **小游戏 / 网页端**：严禁强制插屏与误触广告（`no_forced_interstitial_ad == true`）；仅提供 **3 项纯自愿点击激励视频**（单局试用新春主题房间、秘境奇遇多 1 次重随、结算灵玉加倍）+ 一次性低价 **「永久免广告特权卡」（`ad_free_forever_card`）**，买断后永久直接跳过广告秒领奖励。
- **全平台长期营收**：
  - **明码标价 0 数值纯外观直购**（道家 Q 版/春节招财英雄皮肤、法阵特效、金蟾卡背、瑞气战旗、拱手 MVP 动作、朱砂灯笼头像框、春联气泡、联机表情包 + **Steam 式 8.5 折系列补齐包** 自动扣减已拥有件并校验报价防多扣）；
  - **多卷「永不过期游历通行证」**（《第一卷·新春招财卷》《第二卷·青城问道卷》自由切换激活，旧卷经验永久留存、绝不清零）；
  - **1–5 人开黑房全队春节视觉共鸣共享 & 好友赠礼**：房内任意 1 名队友装备（或单局试用）春节招财主题房间 / 特效皮肤，全队 1–5 人即刻共享喜庆视觉氛围（0 战斗数值）。

---

## 5. Git LFS 瘦身成效与美术接续说明

- 原始私库备份 `luyuan-cpp/lingfu-duiyi-art-backup@bbcf454d`（`delivery/` 6,249.77 MiB / `.git` 9,731.7 MiB）完整保留为母本不动；
- `art/`（`luyuan-cpp/lingfuduiyi-art`，私有）经 `tools/slim_art_from_backup.py` 剔除全部 QA 预览 GIF、整屏设计稿、重复帧与候选废稿后瘦身 **96.98%** 至 **188.57 MiB**（563 项正式运行文件，含 398 项 SHA-256 零失真核心 PNG、121 张 HD 卡图、6 套棋盘 24 图层、6 幅场景、81 项春节 UI 控件及 46 项精确九宫格边距、30 套透明 FX 图集、3 位英雄动作图集与开源中文字体），全部 513 个二进制对象走 Git LFS，纯文本清单走普通 Git；
- 待 Codex 额度于美东 12 月 7 日 22:52:56 重置并补齐剩余 217 套角色动作后，重跑 `python ./tools/slim_art_from_backup.py --source <art-backup-dir>` 即可一键增量合入。
