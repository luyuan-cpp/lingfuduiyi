# 灵符对弈 (`lingfuduiyi`) 主控仓

全主流热门平台 **1–5 人弹性多人联机**道家 Q 版春节卡牌对弈与秘境共斗游戏（**3 大运行时底座：PC 桌面端 + 原生移动端/鸿蒙 + WebGL/WASM 国内外小游戏，预留主机平台**）。

> 换电脑无缝接续与全量核验清单见 [`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md)；完整架构与良心商业化说明见 [`docs/ARCHITECTURE_AND_FAIRPLAY.md`](docs/ARCHITECTURE_AND_FAIRPLAY.md)；玄冥 1:1 商业级 UI 与图集规范见 [`docs/UI_COMMERCIAL_1TO1_PIPELINE.md`](docs/UI_COMMERCIAL_1TO1_PIPELINE.md) 与 [`docs/UI_1TO1_UPGRADE_REPORT.md`](docs/UI_1TO1_UPGRADE_REPORT.md)；6,000 局蒙特卡洛数值平衡报告见 [`docs/BALANCE_MONTE_CARLO_REPORT.md`](docs/BALANCE_MONTE_CARLO_REPORT.md)；5 维度 Skills 审计报告见 [`docs/FIVE_DIMENSION_AUDIT_AND_OPTIMIZATION_REPORT.md`](docs/FIVE_DIMENSION_AUDIT_AND_OPTIMIZATION_REPORT.md)。

## 仓库与 Submodule 结构（统一归属 `luyuan-cpp` 账号）

| 目录 | 子模块仓库 | 职责 |
|---|---|---|
| `art/` | `luyuan-cpp/lingfuduiyi-art`（**私有**） | 终版全量运行时美术单一数据源（由 `luyuan-cpp/lingfu-duiyi-art-backup@4fb4a857` / 第 72 批终版美术 `e30f8d63` 提取）：**772/772 静态用途 + 456/456 计入动作（含肖像衍生共 457 动作包，覆盖全部 90 位角色）+ 12 份道家音频**，缺项/待审均为 0；输出精确缩放后的 `atlas.json`（含 `rectUnityBottomLeft` 与脚底锚点），较源图 3,923.16 MiB 瘦身 **85.64%** 至 563.37 MiB（398 项核心静态图保持 SHA-256 零失真） |
| `client/` | `luyuan-cpp/lingfuduiyi-client` | Unity 7000 全平台跨端客户端（3 大运行时底座 + 统一 `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区与小游戏胶囊避让 + 46 项春节 UI 九宫格 + `SpriteAtlasV2` + 457 动作精确切片烘焙与英雄/首领双帧动画器 + 31 套 FX + 12 份道家音画 + `< 4 MiB` 小游戏首包与 11 组分包清单，零客户端 LFS 重复） |
| `server-platform/` | `luyuan-cpp/lingfuduiyi-server-platform` | 局外平台服（基于 `luyuan-cpp/xuanming-server-mmo@921f7e89` 干净基线，**零修改上游原有文件**，保留 `upstream` 同步链路；独立新增 `go/lf_lobby/` 提供多端登录与 `LF_AUTH_MODE=prod` 微信/抖音/Steam 真鉴权、无版号国内小游戏物理隐购、HMAC 签名退款精准回滚、6 位分享码玩家自定义 PVE 工坊模板与防刷日顶、1–5 人弹性房与整队补位、10 层《五行幻境》爬塔、良心 0 数值商城与 IP 限流） |
| `server-battle/` | `luyuan-cpp/lingfuduiyi-server-battle` | **全新独立 Go 1–5 人弹性多人实时卡牌战斗服**（零第三方依赖、RFC 6455 WebSocket + CORS、快慢双脑拟人 PVE AI：本地效用快脑 + 多源免费大模型自动热换路由器 `config/free_llm_providers.json` + 18s TTL/战局突变拦截器 + 自定义 PVE 虚晃 `+35%` 破绽 + IP/WS 并发限流与签名结算回调） |

## 快速开始（换电脑无缝接续）

```powershell
# 1. 克隆主控仓与全部 4 个子模块
git clone --recurse-submodules https://github.com/luyuan-cpp/lingfuduiyi.git
cd lingfuduiyi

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

## 一端三风格 + 横竖屏两套独立 UI（每 UI 独立锚点）& `SpriteAtlas V2` 图集 Icon 模式

- **1 个客户端 = 3 套视觉风格 × 横/竖屏两套独立版式（玩法/数值/协议 100% 共用，不同风格同房无缝联机）**：
  - **`dao_q`**：道家 Q 版新春国风（横屏全 9 屏 + 竖屏 `hall`/`battle_hud`/`modes` + 1,938 全量终版资产）；
  - **`coc_cartoon`**：欧美明亮卡通奇幻风（100% 原创厚涂高饱和 Q 比例横/竖屏 UI + 角色 + 棋盘）；
  - **`native`**：青瓷星澜轻奢仙侠风（冰裂青瓷/琉璃月白/星砂鎏金横/竖屏 UI + 角色 + 棋盘，与 `dao_q` 形成鲜明反差）。
- **无图先重做定稿 + 横竖屏分开制作 + 每 UI 显式锚点契约**：
  - 严禁横屏硬缩充当竖屏！横屏独立 `1920×1080`（浮窗 `1680×944`，`layout.landscape.json`）、竖屏独立 `1080×1920`（浮窗 `960×1568`，`layout.portrait.json`），两套独立 `CanvasScaler`（`scale=1.000`）共用同一风格的 `SpriteAtlas V2` 图标图集（图标零重复占包体）；
  - 每个 UI 面板与控件均显式声明 `anchorMin`/`anchorMax`/`pivot`/`safeAreaZone`（全屏遮罩 `StretchFull`、顶栏 `TopCenter`/`TopStretch` 避让刘海与小游戏胶囊、角落按钮 `TopLeft`/`TopRight`、底栏/手牌槽 `BottomCenter` 避让 HomeBar、浮窗 `MiddleCenter` 内部相对左上 `(0,1)` 整像素落位），适配 16:9 / 16:10 / 21:9 与 9:16 / 9:19.5 / 折叠屏。
- **配置驱动分源出包 + 运行时按需拉包切换（拒绝三套全塞一个包，守护首包 ≤ 4 MiB）**：
  - 由 [`config/theme_delivery.json`](config/theme_delivery.json) 统一控制 `primary_theme`（出包优先版本，如 `dao_q` 或 `coc_cartoon`）、`builtin_themes`（仅内置该优先版本）、`cdn_base_url` 与各风格专属 `source_url`；出包时 `tools/sync_art_to_unity.py` 物理裁剪其余两套不进本地包，`tools/build_cdn_bundles.py` 始终从 `art/` 为全部三套风格生成独立横/竖屏远端 zip 包并落盘 `StreamingAssets/theme_delivery.json`（含大小与 SHA-256）；
  - 玩家运行时点击切换至非内置风格时，`LingfuRemoteAssetLoader.EnsureThemeDownloaded` 自动按配置从对应源拉取该风格的 zip 包 → 校验 SHA-256 → 解压缓存（保留九宫格边界与每 UI 锚点）→ 热注册至 `LingfuThemeResolver` 无缝切换；命令行亦可随时通过 `-GameTheme dao_q|coc_cartoon|native|all`、`-Orientation landscape|portrait|both` 与 `-CdnBaseUrl` 临时覆盖配置。
- **`xuanming-ui-1to1-fidelity` + `SpriteAtlas V2` 图集 Icon 模式**：全部 UI 图标、按钮、页签与九宫格切片按风格合批进 `Atlas_UI_Common_<theme>.spriteatlasv2` 与 `Atlas_Icons_<theme>.spriteatlasv2`（`Padding >= 4px`、`Allow Rotation = Off`、`Tight Packing = Off`、关 Mipmap、运行时统一经 `SpriteAtlas.GetSprite(key)` 读取）；全套横/竖屏实机截屏 `staticMaxDiff == 0`。

## 「凭什么玩我们」三大独创特色与 45 秒零说教互动引导

1. **五行联机合体绝招 + 全队庆典高光**：1–5 人共斗（及单人局由免费默认招财金蟾桌宠协同）攒满五行相生共鸣一键触发满屏合体爆发演出。
2. **活人感双脑 PVE + 6 位码整活规则工坊**：快脑 Utility AI + 慢脑免费大模型免重启热换路由器 + 玩家自创 6 位码 PVE/残局挑战码。
3. **3 分钟极速立誓倍筹 + 结算 6 位同局挑衅码**：6 回合同步极速 + `立誓倍筹 x2` 心理翻倍 + 结算一键生成 6 位同种子挑衅码发群约战。
4. **45 秒零说教非阻断互动新手引导**：首局非阻断气泡 + 目标高亮箭头 4 步教会核心循环，全程提供「老玩家跳过引导」，持久化存档永不复扰且支持设置重温。

## Unity 接入与出包步骤

1. 用 **Unity 7000（7000.0.0a22 / 7000.0.0a23 + URP 17.7.0）** 打开 `client/` 目录，或配置 `$env:UNITY_EDITOR_PATH` 使用批处理脚本一键执行：
   ```powershell
   # 按 config/theme_delivery.json 配置的优先版本一键出包（仅内置该优先版本，另两套自动生成远端按需拉取包）
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/build_client.ps1 -Target Windows64
   # 或命令行临时指定优先版本/朝向/CDN 源地址
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/build_client.ps1 -Target WebGL -GameTheme dao_q -Orientation portrait -CdnBaseUrl "https://cdn.example.com/lingfuduiyi"
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/build_client.ps1 -Target Windows64 -GameTheme coc_cartoon -Orientation landscape
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/build_client.ps1 -Target SelfCheck -GameTheme all -Orientation both
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/build_client.ps1 -Target CaptureFidelity -GameTheme all -Orientation both
   ```
2. `Assets/Editor/LingfuArtAssetPostprocessor.cs` 自动应用全部 79 项九宫格边距与平台压缩策略，`LingfuUiSpriteAtlasPrebuild.cs` 自动烘焙分风格 `SpriteAtlas V2`。
3. 菜单 **`灵符对弈 / 1. 扫描 Assets/Art 并生成 1:1 商业 UI 主场景与自检`** 生成 `Assets/Resources/LingfuArtRegistry.asset`、`Assets/Scenes/LingfuMain.unity` 与 `IntegrationReports/unity_batch_verification.json`；菜单 **`2. 1:1 离屏视觉还原截屏校验 (1920x1080)`** 导出全 9 屏真机 1920×1080 截屏。

## 公网生产部署与状态备份

- **Docker Compose / Nginx / Systemd**：见 [`deploy/docker-compose.yml`](deploy/docker-compose.yml)、[`deploy/nginx-wss-cdn.conf`](deploy/nginx-wss-cdn.conf)（TLS 1.2+/1.3 + 安全头 + WSS 保活 + 限流）与 `deploy/systemd/*.service`。
- **免费大模型慢脑热换**：见 [`server-battle/config/free_llm_providers.json`](server-battle/config/free_llm_providers.json)（零明文 Key，仅读环境变量，`/v1/models` 自动优选最新免费模型，改文件 mtime 免重启热加载）。
- **原子备份与一键还原**：Windows 使用 [`tools/backup_state.ps1`](tools/backup_state.ps1)，Linux 使用 [`tools/backup_state.sh`](tools/backup_state.sh)（附 SHA-256 校验）。

## 模型分工与本地已登录 Codex 生图规范（换电脑零依赖）

- 全部 2D UI / 角色 / 地图生图统一调用本机已登录的 **Codex CLI（`gpt-image-2.6-sunburst` + `max` 最高画质）**，通过随仓相对路径脚本 [`tools/Invoke-ImageApi.ps1`](tools/Invoke-ImageApi.ps1) `-ForceCodexFallback` 执行（原 OpenAI API Key 已删除，零明文 Key 进仓）；换新电脑仅需执行一次 `codex login` 即可无缝恢复。
- 2D/2.5D 角色优先 2D 骨骼动画与精确脚底锚点图集；3D 资产按需检测本机 Tripo 与贴图材质复用。

## 玩家体验四条硬红线与良心商业化（「不肝、不氪、不像上班、随时玩」）

- **不像上班**：无体力限制、无强制每日一条龙、无限时打卡焦虑、无滚服战力榜；4 周滚存灵玉蓄水池回归不血亏。
- **不氪（零 Pay-to-Win）**：服务端 `fairplay.Validate()` 与客户端 `LingfuFairPlayGuard` 双端硬锁 `combat_bonus == 0`、`is_gacha == false`，杜绝概率抽卡赌数值。
- **不肝（随时玩、随时停）**：1–5 人随时弹性开战（1 人秒开零凑人门槛，2–5 人随时开黑/不可拆整队补位），单局平均 9.66 回合（3–7 分钟紧凑节奏），支持一键票据重连。
- **无痛过审与按端分层良心变现**：国内无版号小游戏支持 `LF_CHINA_NO_ISBN_HIDE_IAP=true` 物理隐藏实付内购与激励视频；PC/主机低价买断 + 房主全队共享 DLC；小游戏仅自愿激励视频 + 永久免广告卡；全平台 0 数值纯外观直购（8.5 折系列补齐、1 局试穿、好友赠礼与 HMAC 退款回滚）+ 永不过期多卷游历通行证 + 全队共享春节招财视觉共鸣。
