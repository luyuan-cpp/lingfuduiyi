# 灵符对弈 (`lingfuduiyi`) 主控仓

全主流热门平台 **1–5 人弹性多人联机**道家 Q 版春节卡牌对弈与秘境共斗游戏（**3 大运行时底座：PC 桌面端 + 原生移动端/鸿蒙 + WebGL/WASM 国内外小游戏，预留主机平台**）。

> 换电脑无缝接续与全量核验清单见 [`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md)；完整服务端架构评估、1–5 人弹性玩法设计与良心商业化说明见 [`docs/ARCHITECTURE_AND_FAIRPLAY.md`](docs/ARCHITECTURE_AND_FAIRPLAY.md)。

## 仓库与 Submodule 结构（统一归属 `luyuan-cpp` 账号）

| 目录 | 子模块仓库 | 职责 |
|---|---|---|
| `art/` | `luyuan-cpp/lingfuduiyi-art`（**私有**） | Git LFS 瘦身正式运行时美术单一数据源（由 `luyuan-cpp/lingfu-duiyi-art-backup@bbcf454d` 提取：覆盖全部 772 项静态验收资源——6 套棋盘 24 图层、6 幅场景、121 张卡图与卡框/肖像、3 英雄 6 首领肖像、81 项春节 UI 控件及 46 项精确九宫格边距、30 套透明 FX 图集、4 牌包、Clean Logo、开源字体及 3 英雄动作图集；较 6,249.77 MiB 原始交付瘦身 **96.98%** 至 188.57 MiB，513 个二进制对象走 Git LFS） |
| `client/` | `luyuan-cpp/lingfuduiyi-client` | Unity 7000 全平台跨端客户端（3 大运行时底座 + 统一 `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区 + 46 项春节 UI 九宫格自动导入 + WSS/HTTPS 桥接 + `< 4 MiB` 小游戏首包与远端 CDN 分包，零客户端 LFS 重复） |
| `server-platform/` | `luyuan-cpp/lingfuduiyi-server-platform` | 局外平台服（基于 `luyuan-cpp/xuanming-server-mmo@921f7e89` 干净基线，**零修改上游原有文件**，保留 `upstream` 同步链路；独立新增 `go/lf_lobby/` 提供多端登录、版本化云存档、121 卡收藏与 30 张牌组校验、1–5 人弹性开黑房与不可拆整队补位匹配、良心 0 数值商城/永久免广告卡/多卷永不过期通行证/4 周滚存蓄水池/全队春节视觉共鸣及战斗服 HMAC 桥接） |
| `server-battle/` | `luyuan-cpp/lingfuduiyi-server-battle` | **全新独立 Go 1–5 人弹性多人实时卡牌战斗服**（零第三方依赖、RFC 6455 WebSocket + CORS、权威换牌/借气符/灵气曲线/7 随从/法器/英雄技能、1–5 人弹性秘境共斗首领缩放、1v1 实时 PvP、2–5 人论道擂台桌、秘境奇遇重随与跳过、春节烟花、断线重连与 3 次退避重试签名结算回调） |

## 快速开始（换电脑无缝接续）

```powershell
# 1. 克隆主控仓与全部 4 个子模块（自动拉取 art/ 的 Git LFS 实图）
git clone --recurse-submodules https://github.com/luyuan-cpp/lingfuduiyi.git
cd lingfuduiyi

# 2. 为 server-platform 挂接上游 xuanming-server-mmo 远端（同步严重 Bug 修复用）
pwsh ./tools/setup_remotes.ps1

# 3. 精选同步 452 项正式运行美术（124.86 MiB，含 46 项春节 UI 九宫格）到 Unity
python ./tools/sync_art_to_unity.py

# 4. 生成小游戏首包（2.57 MiB < 4 MiB 红线）与 5 个远端 CDN 分包清单
python ./tools/build_cdn_bundles.py

# 5. 一键编译并启动本地全栈双服（lf-battle :19400 + lf-lobby :19380）
pwsh ./tools/dev_stack.ps1

# 6. 运行跨仓全栈真实 E2E 联调测试（零 pip 依赖，LF_ENV=production 实测全链路）
python ./tools/e2e_fullstack_test.py
```

## Unity 接入步骤

1. 用 **Unity 7000.0.0a22** 打开 `client/` 目录。
2. `Assets/Editor/LingfuArtAssetPostprocessor.cs` 自动读取 `Assets/Art/ui/controls/nine_slice_borders.json` 为全部 46 项春节 UI 控件写入精确九宫格边距，并应用 Android/iOS ASTC 6x6 与 WebGL 压缩策略。
3. 在顶部菜单点击 **`灵符对弈 / 1. 扫描 Assets/Art 并生成联机主场景与自检`**，生成 `Assets/Resources/LingfuArtRegistry.asset`、`Assets/Scenes/LingfuMain.unity` 与校验报告 `IntegrationReports/unity_batch_verification.json`。

## 玩家体验四条硬红线与良心商业化（「不肝、不氪、不像上班、随时玩」）

- **不像上班**：无体力限制、无强制每日一条龙、无限时打卡焦虑、无滚服战力榜；4 周滚存灵玉蓄水池回归不血亏。
- **不氪（零 Pay-to-Win）**：服务端 `fairplay.Validate()` 与客户端 `LingfuFairPlayGuard` 双端硬锁 `combat_bonus == 0`、`is_gacha == false`，杜绝概率抽卡赌数值。
- **不肝（随时玩、随时停）**：1–5 人随时弹性开战（1 人秒开零凑人门槛，2–5 人随时开黑/不可拆整队补位），单局 3–12 分钟紧凑节奏，支持一键票据重连。
- **按端分层良心变现**：
  - **PC / 主机端**：低价买断本体 + 7.5 折四人同游 / 7 折五黑满编包 + 房主拥有全队 1–5 人共享内容 DLC。
  - **小游戏 / 网页端**：严禁强制插屏；仅提供纯自愿激励视频 + 一次性低价 **「永久免广告特权卡」**（买断后直接跳过广告秒领）。
  - **全平台长期营收**：明码标价 0 数值道家 Q 版/春节招财纯外观直购（含 8.5 折系列补齐包）+ **多卷「永不过期游历通行证」** + **开黑房全队 1–5 人春节招财视觉共鸣共享**与好友赠礼。
