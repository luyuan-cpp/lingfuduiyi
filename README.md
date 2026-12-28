# 灵符对弈 (`lingfuduiyi`) 主控仓

全主流热门平台 **1–5 人弹性多人联机**道家 Q 版春节卡牌对弈与秘境共斗游戏（**3 大运行时底座：PC 桌面端 + 原生移动端/鸿蒙 + WebGL/WASM 国内外小游戏，预留主机平台**）。

> 换电脑无缝接续与全量核验清单见 [`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md)；完整架构与良心商业化说明见 [`docs/ARCHITECTURE_AND_FAIRPLAY.md`](docs/ARCHITECTURE_AND_FAIRPLAY.md)；6,000 局蒙特卡洛数值平衡报告见 [`docs/BALANCE_MONTE_CARLO_REPORT.md`](docs/BALANCE_MONTE_CARLO_REPORT.md)；5 维度 Skills 审计报告见 [`docs/FIVE_DIMENSION_AUDIT_AND_OPTIMIZATION_REPORT.md`](docs/FIVE_DIMENSION_AUDIT_AND_OPTIMIZATION_REPORT.md)。

## 仓库与 Submodule 结构（统一归属 `luyuan-cpp` 账号）

| 目录 | 子模块仓库 | 职责 |
|---|---|---|
| `art/` | `luyuan-cpp/lingfuduiyi-art`（**私有**） | 终版全量运行时美术单一数据源（由 `luyuan-cpp/lingfu-duiyi-art-backup@4fb4a857` / 第 72 批终版美术 `e30f8d63` 提取）：**772/772 静态用途 + 456/456 计入动作（含肖像衍生共 457 动作包，覆盖全部 90 位角色）+ 12 份道家音频**，缺项/待审均为 0；输出精确缩放后的 `atlas.json`（含 `rectUnityBottomLeft` 与脚底锚点），较源图 3,923.16 MiB 瘦身 **85.64%** 至 563.37 MiB（398 项核心静态图保持 SHA-256 零失真） |
| `client/` | `luyuan-cpp/lingfuduiyi-client` | Unity 7000 全平台跨端客户端（3 大运行时底座 + 统一 `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区与小游戏胶囊避让 + 46 项春节 UI 九宫格 + `SpriteAtlasV2` + 457 动作精确切片烘焙与英雄/首领双帧动画器 + 31 套 FX + 12 份道家音画 + `< 4 MiB` 小游戏首包与 11 组分包清单，零客户端 LFS 重复） |
| `server-platform/` | `luyuan-cpp/lingfuduiyi-server-platform` | 局外平台服（基于 `luyuan-cpp/xuanming-server-mmo@921f7e89` 干净基线，**零修改上游原有文件**，保留 `upstream` 同步链路；独立新增 `go/lf_lobby/` 提供多端登录与 `LF_AUTH_MODE=prod` 微信/抖音/Steam 真鉴权、无版号国内小游戏物理隐购、HMAC 签名退款精准回滚、6 位分享码玩家自定义 PVE 工坊模板与防刷日顶、1–5 人弹性房与整队补位、10 层《五行幻境》爬塔、良心 0 数值商城与 IP 限流） |
| `server-battle/` | `luyuan-cpp/lingfuduiyi-server-battle` | **全新独立 Go 1–5 人弹性多人实时卡牌战斗服**（零第三方依赖、RFC 6455 WebSocket + CORS、快慢双脑拟人 PVE AI：本地效用快脑 + 多源免费大模型自动热换路由器 `config/free_llm_providers.json` + 18s TTL/战局突变拦截器 + 自定义 PVE 虚晃 `+35%` 破绽 + IP/WS 并发限流与签名结算回调） |

## 快速开始（换电脑无缝接续）

```powershell
# 1. 克隆主控仓并仅初始化 4 个顶层子模块（跳过 server-platform/third_party/* 23 个无用 C++ 嵌套子模块）
git clone https://github.com/luyuan-cpp/lingfuduiyi.git
cd lingfuduiyi
git submodule update --init art client server-platform server-battle

# 2. 为 server-platform 挂接上游 xuanming-server-mmo 远端（同步严重 Bug 修复用）
pwsh ./tools/setup_remotes.ps1

# 3. 同步正式运行美术（含 457 动作包与 46 项春节 UI 九宫格）到 Unity
python ./tools/sync_art_to_unity.py

# 4. 生成小游戏首包（2.567 MiB < 4 MiB 红线）与 11 个远端 CDN 分包清单
python ./tools/build_cdn_bundles.py

# 5. 一键编译并启动本地全栈双服（lf-battle :19400 + lf-lobby :19380）
pwsh ./tools/dev_stack.ps1

# 6. 运行跨仓 13 阶段全栈真实 E2E 联调测试（零 pip 依赖，LF_ENV=production 实测全链路含六大新增不肝不氪玩法）
python ./tools/e2e_fullstack_test.py

# 7. 运行 6,000 局蒙特卡洛数值平衡仿真（产出 docs/BALANCE_MONTE_CARLO_REPORT.md）
python ./tools/balance_monte_carlo.py
```

## Unity 接入与出包步骤

1. 用 **Unity 7000.0.0a22** 打开 `client/` 目录，或配置 `$env:UNITY_EDITOR_PATH` 使用批处理脚本一键执行：
   ```powershell
   pwsh -NoProfile -File tools/build_client.ps1 -Target SelfCheck
   pwsh -NoProfile -File tools/build_client.ps1 -Target WebGL
   pwsh -NoProfile -File tools/build_client.ps1 -Target Windows64
   ```
2. `Assets/Editor/LingfuArtAssetPostprocessor.cs` 自动应用 46 项春节 UI 精确九宫格边距、Android/iOS ASTC 6x6 与 WebGL 压缩策略。
3. 菜单 **`灵符对弈 / 1. 扫描 Assets/Art 并生成联机主场景与自检`** 生成 `Assets/Resources/LingfuArtRegistry.asset`、`Assets/Scenes/LingfuMain.unity` 与校验报告 `IntegrationReports/unity_batch_verification.json`。

## 公网生产部署与状态备份

- **Docker Compose / Nginx / Systemd**：见 [`deploy/docker-compose.yml`](deploy/docker-compose.yml)、[`deploy/nginx-wss-cdn.conf`](deploy/nginx-wss-cdn.conf)（TLS 1.2+/1.3 + 安全头 + WSS 保活 + 限流）与 `deploy/systemd/*.service`。
- **免费大模型慢脑热换**：见 [`server-battle/config/free_llm_providers.json`](server-battle/config/free_llm_providers.json)（零明文 Key，仅读环境变量，`/v1/models` 自动优选最新免费模型，改文件 mtime 免重启热加载）。
- **原子备份与一键还原**：Windows 使用 [`tools/backup_state.ps1`](tools/backup_state.ps1)，Linux 使用 [`tools/backup_state.sh`](tools/backup_state.sh)（附 SHA-256 校验）。

## 两级自动生图兜底（换电脑零依赖）

- 统一优先调用 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`；换新电脑可直接调用随仓相对路径脚本 [`tools/Invoke-ImageApi.ps1`](tools/Invoke-ImageApi.ps1)（锁定 `gpt-image-2.6-sunburst` + `max`，零明文 Key 进仓）。
- 第一顺位自动轮换本机 DPAPI 密钥库或 `$env:OPENAI_API_KEY`；全部不可用时自动切换第二顺位本机已登录 `codex exec`；换新电脑仅需配 `$env:OPENAI_API_KEY` 或执行一次 `codex login` 即可无缝恢复。

## 玩家体验四条硬红线与良心商业化（「不肝、不氪、不像上班、随时玩」）

- **不像上班**：无体力限制、无强制每日一条龙、无限时打卡焦虑、无滚服战力榜；4 周滚存灵玉蓄水池回归不血亏。
- **不氪（零 Pay-to-Win）**：服务端 `fairplay.Validate()` 与客户端 `LingfuFairPlayGuard` 双端硬锁 `combat_bonus == 0`、`is_gacha == false`，杜绝概率抽卡赌数值。
- **不肝（随时玩、随时停）**：1–5 人随时弹性开战（1 人秒开零凑人门槛，2–5 人随时开黑/不可拆整队补位），单局平均 9.66 回合（3–7 分钟紧凑节奏），支持一键票据重连。
- **无痛过审与按端分层良心变现**：国内无版号小游戏支持 `LF_CHINA_NO_ISBN_HIDE_IAP=true` 物理隐藏实付内购与激励视频；PC/主机低价买断 + 房主全队共享 DLC；小游戏仅自愿激励视频 + 永久免广告卡；全平台 0 数值纯外观直购（8.5 折系列补齐、1 局试穿、好友赠礼与 HMAC 退款回滚）+ 永不过期多卷游历通行证 + 全队共享春节招财视觉共鸣。
