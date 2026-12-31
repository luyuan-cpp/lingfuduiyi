# 《灵符对弈》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 更新时间：2026-12-29 · 所有仓库统一归属 **`luyuan-cpp`**（私有美术子模块需使用有 `luyuan-cpp` 权限的 GitHub 账号拉取）。

## 1. 仓库矩阵与远端核验 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 远端已推核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/lingfuduiyi` | Public | `main` | 随每次里程碑提交同步更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/lingfuduiyi-art` | **Private** | `main` | 含原版 1,938 终版资产 + 9 屏 `dao_q` 商业 1:1 母图/同源切图（持续增量推送，`LFS=0`） |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/lingfuduiyi-client` | Public | `main` | 含 Unity 7000 URP 17.7.0 适配、9 屏 1:1 装配、`SpriteAtlas V2`、一端三风格与实机截屏验证 |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/lingfuduiyi-server-platform` | Public | `main` | `5d1bef8d107b126d25276f09e5a45c9899fd03f0`（零修改上游 `xuanming-server-mmo` 文件，含 `sync_upstream_bugfix.ps1`） |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/lingfuduiyi-server-battle` | Public | `main` | `5d5d7a63373e3421ffa5118c4d2562d62c3c6719` |

- **终版美术源私库**：`luyuan-cpp/lingfu-duiyi-art-backup` 分支 `art/lingfu-duiyi` 终版交付提交 `4fb4a8577174e38a71cb0acd81f94d557fcf1a25`（第 72 批终版美术 `e30f8d6353318de34cdb82c27db7c6460e1fe72d`），**772/772 静态用途 + 456/456 计入动作（含肖像衍生共 457 动作包、覆盖全部 90 位角色）全量验收，缺项与待审均为 0**。
- **平台服上游基线**：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `921f7e89ce37e5382bf6974b1b87fd76a054f088`（**零修改任何上游文件**，保留 `upstream` 远端）。

## 2. 已完成并实机/实测验证的里程碑

- [x] **配置驱动按优先版本出包 + 运行时按需从对应源拉取资源包并切换（2026-12-31 实测全绿）**：
  - 新增统一配置 [`config/theme_delivery.json`](config/theme_delivery.json)（定义 `primary_theme`、`builtin_themes`、`build_orientation`、`allow_runtime_download`、`cdn_base_url` 与三套风格的独立 `source_url` / `landscape_zip` / `portrait_zip`）；
  - 升级 `tools/sync_art_to_unity.py`（按配置物理裁剪本地包并彻底清理空主题目录、九宫格边界仅针对实际同步文件生成）、`tools/build_cdn_bundles.py`（即使单主题出包也始终从 `art/` 源仓为全部 3 套风格产出独立横/竖屏远端 zip 包，包括含 9 屏完整横屏 UI 的 22.25 MiB `remote-theme-dao_q.zip`，并生成带精确字节与 SHA-256 的 `StreamingAssets/theme_delivery.json`）与 `tools/build_client.ps1`（默认直读 `config/theme_delivery.json`，支持 `-GameTheme`/`-Orientation`/`-CdnBaseUrl` 覆盖）；
  - 升级 `LingfuRemoteAssetLoader.cs`（零第三方依赖标准库 `ZipArchive` 解析、SHA-256 校验、本地持久化缓存、九宫格边界与 `layout.json` 热注入）、`LingfuThemeResolver.cs`（`ApplyDeliveryConfig` + 优先解析运行时拉取精灵/布局）与 `LingfuGameApp.cs`（`RequestSwitchTheme` 切非内置风格时展示进度并自动拉包热切）；
  - 实跑 Unity `7000.0.0a23` 双轮严格 `SelfCheck` 均 `ExitCode=0` / `ok: true`：单主题 `-GameTheme coc_cartoon` 出包本地仅留 `coc_cartoon`（2 图集 229 精灵、91/91 九宫格、`core-boot = 2.568 MiB`）且 `theme_remote_zip_install_ok: true`（实测对真实 `remote-theme-native.zip` 做 SHA-256 校验 → 解包注入 → 热切换非内置主题通过）；恢复 `-GameTheme all` 同样 `ok: true`（6 图集 724 精灵、111/111 九宫格）。
- [x] **无图先重做定稿 + 横/竖屏两套独立 UI + 每 UI 独立锚点契约 + `-Orientation` 物理裁剪（2026-12-29 终验全绿）**：
  - 全量产出三风格共 **7 套原生竖屏商业 UI 母图**（`dao_q` 含 `hall`/`battle_hud`/`modes`，`coc_cartoon` 与 `native` 含 `hall`/`battle_hud`；全屏 `1088×1920 -> 1080×1920`、透明浮窗 `960×1568` 四角 `alpha == 0`；均经本地已登录 Codex `gpt-image-2.6-sunburst`/`max` 生成并落盘 `.generation.json` 回执），7/7 同源拆件 `staticMaxDiff == 0` 并逐张目检通过；
  - 升级 `tools/slice_ui_master_1to1.py` 为全量 22 套布局（15 横屏 + 7 竖屏）输出**每 UI 独立锚点契约**（`orientation`、`rootAnchorPreset/Min/Max/Pivot`、`safeAreaZone` 与逐节点 `anchorPreset`/`anchorMin`/`anchorMax`/`pivot`/`safeAreaBound`）并双写 `layout.<orientation>.json`；客户端由 `LingfuUi1to1Kit.PlaceWithExplicitAnchor` 精确整像素落位并自适应 16:9/16:10/21:9/9:16/9:19.5/折叠屏；
  - 新增 `LingfuOrientationController.cs` 与专用 `PortraitCanvas`（`1080×1920`，`matchWidthOrHeight=0f`，`scale=1.000`），竖屏切片复用到同一风格 `Atlas_UI_Common_<theme>.spriteatlasv2`（零图标重复占包体，6 图集共打包 **724 枚精灵**，`EditorSettings.spritePackerMode == SpriteAtlasV2`）；
  - 升级 `tools/sync_art_to_unity.py`、`tools/build_cdn_bundles.py`、`tools/build_client.ps1` 与 `LingfuBuildPipeline.cs` 支持 `-Orientation landscape|portrait|both`（宏 `GAME_ORIENTATION_*`），实测单朝向物理裁剪与全量构建 `core-boot.zip = 2.568 MiB (< 4 MiB)`；
  - 实跑 Unity `7000.0.0a23` + URP `17.7.0` 严格 `SelfCheck`（`ok: true`、`total_sprites_bound: 1050`、`themes_available_count: 3`、`master1to1_screens_verified: 9`、`portrait_screens_verified: 7`、`portrait_canvas_1to1_locked: true`、`per_ui_explicit_anchors_verified: true`、`nine_slice_verified: 111/111`）并实拍 **23 张原生 URP 截屏**（`01..16` 1920×1080 横屏 + `17..23` 1080×1920 竖屏）全数目检过关。
- [x] **一端三风格（`dao_q` / `coc_cartoon` / `native`）+ Unity `SpriteAtlas V2` 图集 Icon 模式 + `-GameTheme` 构建期物理裁剪**：
  - 全量补齐第二套 `coc_cartoon`（欧美明亮卡通奇幻，100% 原创无侵权）与第三套 `native`（青瓷星澜轻奢仙侠风，与暖金新春风强烈反差）各 5 份商业级预览母图（`hall`/`battle_hud`/`modes` + 透明角色 + 三层明度分离棋盘，均经本地已登录 Codex `gpt-image-2.6-sunburst`/`max` 生成并落盘 `.generation.json` 回执），6 套新增 UI 全部完成同源 1:1 切图（`staticMaxDiff == 0`）；
  - 升级 `LingfuUiSpriteAtlasPrebuild.cs`（`EditorSettings.spritePackerMode` 回读验证为 `SpriteAtlasV2`，按风格产出 `Atlas_UI_Common_<theme>` 与 `Atlas_Icons_<theme>` 共 6 张图集、**666 枚精灵打包**，硬锁 `padding=4`、禁旋转/紧排、排除 `shell_empty.png`）与 `LingfuThemeResolver.cs`（`IThemeAssetResolver` 优先走 `SpriteAtlas.GetSprite` 并按 `Resources/ThemeLayouts/<theme>_<screen>.json` 实时 1:1 坐标对齐）；
  - 升级 `tools/sync_art_to_unity.py`、`tools/build_cdn_bundles.py`、`tools/build_client.ps1` 与 `LingfuBuildPipeline.cs` 支持 `-GameTheme dao_q|coc_cartoon|native|all`（对应宏 `GAME_THEME_*`），单风格出包物理裁剪其余两套主题，实测 3 套单风格与全量模式 `core-boot.zip` 均严格 `<= 2.57 MiB (< 4 MiB)`。
- [x] **45 秒零说教非阻断互动新手引导 + 三大「凭什么玩我们」独创差异化实装**：
  - 新增 `LingfuInteractiveTutorial.cs`：首局实战无灰屏锁死，通过非阻断浮层气泡与呼吸高亮指向真实手牌/化劲/五行合体/结束回合按钮，常驻「老玩家跳过引导」，完成后持久化 `PlayerPrefs` 并可在主厅「初入云台」随时重温；
  - 实装 **五行联机/金蟾合体绝招（`BtnWuxingCombo`）**、**结算 6 位同局挑衅码一键复制与复刻（`BtnResultCopyChallengeCode`）** 及良心阁 **1 局免费纯外观试穿 / 8.5 折缺口补齐报价** 入口（硬锁 `combat_bonus == 0`）；
  - 实跑 Unity `7000.0.0a23` + URP `17.7.0` 严格 `SelfCheck`（`ok: true`，`total_sprites_bound: 985`、`sprite_atlas_v2_count: 6`、`sprite_atlas_v2_packed_sprites: 666`、`nine_slice_verified: 93/93`、`interactive_tutorial_wired: true`、`wuxing_combo_wired: true`、`challenge_code_wired: true`）并实拍 16 张 `1920x1080` URP 截屏（`client/IntegrationReports/fidelity/01..16_*.png`）逐张目检通过。
- [x] **9 屏商业级 1:1 UI 零差别重做 + Unity 7000 URP 17.7.0 实机截屏过关（`dao_q` 基准风格）**：
  - 全量 9 屏（`hall`、`battle_hud`、`collection`、`tower`、`fairshop`、`social`、`result`、`modes`、`draft_pick`）经本地已登录 Codex（`gpt-image-2.6-sunburst` / `max`）生成商业母图，由 `tools/slice_ui_master_1to1.py` 同源原位掏空 `shell_empty.png` + 直切 `slices/*.png` + `layout.json`（全 9 屏 `staticMaxDiff == 0`），并经 `LingfuUi1to1Kit.cs` 在 Unity 7000 URP `17.7.0` 中 `scale=1.000` 像素 1:1 装配；
  - 新增 `client/NuGet.config` 修复无 VS 机器的 Unity 7000 `NuGetSdkResolver` 报错；`LingfuSceneBuilder.BuildAllFromCli` 全绿（`total_sprites_bound: 933`、`master1to1_screens_verified: 9`、`nine_slice_verified: 79/79`、`clip_frames_invalid: 0`、`cdn_boot_bytes: 2692036 < 4 MiB`）；`LingfuUiFidelityCapture.CaptureAllFromCli` 实拍 9 张 `1920x1080` Unity 截屏落盘 `client/IntegrationReports/fidelity/01..09_*.png` 并逐屏目检通过；详情见 [`docs/UI_1TO1_UPGRADE_REPORT.md`](docs/UI_1TO1_UPGRADE_REPORT.md)。
- [x] **终版全量美术瘦身同步（456+1 动作 + 772 静态 + 12 音效）**：
  - 升级 `tools/slim_art_from_backup.py`（保留 `art/audio/`、按 `accepted-assets.json` 全量提取 457 动作包、归一化 13 处 `-v2`/`runtime-v3` 路径、输出与缩放后贴图精确对齐的 `atlas.json` 含 `rectUnityBottomLeft` 与脚底锚点 `pivotNormalizedUnityBottomLeft`）；
  - 全量核验 `SLIM_OK files=998 anim_pkgs=457 counted_actions=456 lossless=398 src=3923.16MiB -> slim=563.37MiB (85.64% reduction)`、`ANIM_INTEGRITY_OK packages=457 counted_actions=456 wavs=12 invalid_frames=0`；
  - `tools/sync_art_to_unity.py` 同步 `1836` 文件（`537.83 MiB`、`nine_slice=46`）；`tools/build_cdn_bundles.py` 生成 **`core-boot.zip = 2.567 MiB (< 4 MiB)`** 与 10 个按需远端 CDN 分包（共 11 包，随从/经典角色动作拆包流式加载）。
- [x] **Unity 7000 客户端全量 457 动作精确切片烘焙 + 双帧动画器 + 真实 WebGL 编译**：
  - 升级 `LingfuArtRegistry.cs`、`LingfuSpriteSheetAnimator.cs`（精确脚底锚点）、`LingfuSceneBuilder.cs`（优先读取 `atlas.json` 零均分误差 + `BossPortrait` 挂帧动画器）、`LingfuGameApp.cs`（英雄/首领全动作驱动）与 `LingfuProtocolDtos.cs`（补齐自定义 PVE 与 `+35%` 破绽 DTO）；
  - 实跑 `pwsh -NoProfile -File tools/build_client.ps1 -Target SelfCheck` 退出码 **0**，`client/IntegrationReports/unity_batch_verification.json` 全项 `ok: true`：**`total_sprites_bound: 870`、`fx_clips_bound: 31`、`hero_anim_clips_bound: 22`、`boss_anim_clips_bound: 30`、`character_anim_clips_bound: 457`、`clip_frames_invalid: 0`、`audio_clips_bound: 12`、`boss_animator_wired: true`、`nine_slice_verified: 46/46`、`cdn_boot_bytes: 2691777 (< 4 MiB)`**；
  - 实跑 `pwsh -NoProfile -File tools/build_client.ps1 -Target WebGL` 退出码 **0**（`total_errors: 0`、耗时 `327.02s`，产物 `client/Builds/WebGL`，`WebGL.wasm.unityweb` 7.53 MiB、`WebGL.loader.js` 0.05 MiB、`WebGL.framework.js.unityweb` 0.08 MiB；注：当前 `WebGL.data.unityweb` 为 307.89 MiB 因 `LingfuArtRegistry.asset` 直引 870 精灵，上微信/抖音小游戏提审时须搭配 CDN 数据包托管或切换 Addressables 远端加载）。
- [x] **拟人 PVE 慢脑多源免费大模型热换路由器 + 战局突变拦截器 + 6 位分享码自定义 PVE 工坊**：
  - `server-battle/config/free_llm_providers.json`（零明文 Key，级联 Groq / Cerebras / Gemini Flash / OpenRouter `:free` / 硅基流动 / 智谱 GLM-Flash / 本地 Ollama）与 `free_llm_router.go`（`/v1/models` 自动优选最新免费模型、`:free` 强校验、`<think>` 与 Markdown 围栏剥离、HTTP 429 冷却切换、文件 mtime 零重启热加载、无 Key 0ms 回退本地快脑）；
  - `llm_advisor.go` 新增 18s TTL 过期作废 + 死目标自动重选 + 目标奶满 `>=85%` 降级 `all_in_burst` + 护卫已亡拦截 `hunt_rescuer`；
  - `server-platform` 新增 `POST/GET /api/v1/pve/templates`（严格安全上下界、6 位分享码、持久化、防刷日顶与单局灵玉封顶）与 `rooms/create` 按码开房，`server-battle` 接入虚晃突进被化劲识破后触发 **`+35%` 暴击破绽**。
- [x] **上线级生产加固（真渠道鉴权 / 无版号隐购 / 退款回滚 / 限流 / 部署与备份）**：
  - `server-platform/go/lf_lobby/internal/lobby/hardening.go`：`LF_AUTH_MODE=sandbox|prod`（兼容 `DAO_AUTH_MODE`）微信 `jscode2session` / 抖音 `code2Session` / Steam `ISteamUserAuth` 真鉴权适配器、`LF_CHINA_NO_ISBN_HIDE_IAP=true` 国内无版号小游戏物理隐藏真钱内购与激励视频、HMAC 签名 `POST /api/v1/store/refund_revoke` 精准回收退款/黑卡赠礼道具并自动卸下、IP 令牌桶限流与 `AUDIT` 审计日志；
  - `server-battle` 新增 IP 令牌桶限流与单 IP 最大并发 WS 连接上限（`LF_MAX_WS_CONNS_PER_IP`，默认 32）；
  - 完善 `deploy/nginx-wss-cdn.conf`（TLS + 安全头 + WSS 保活 + 限流）、`deploy/docker-compose.yml`（含免费 LLM 环境变量与健康检查）、`deploy/systemd/*.service`、原子备份还原脚本 `tools/backup_state.ps1`（实测备份/SHA-256 还原通过）与 `tools/backup_state.sh`、随仓两级生图脚本 `tools/Invoke-ImageApi.ps1`（零明文 Key）。
- [x] **6,000 局 Python 蒙特卡洛数值平衡仿真与调优**：
  - `tools/balance_monte_carlo.py` 实跑 6,000 局（3,600 场 1v1 PvP + 2,400 场 1–5 人首领共斗），捕获初版三派系 26.5% 失衡后调优 `tools/generate_card_catalog.py` 与后手 `+3` 护气补偿，复测达到：**三派系胜率差 `3.08%`**（剑修 51.12% / 符师 50.83% / 丹修 48.04%，≤ 8%）、**先后手差 `6.72%`**（53.36% vs 46.64%，≤ 10%）、平均 `9.66` 回合；报告落盘 [`docs/BALANCE_MONTE_CARLO_REPORT.md`](docs/BALANCE_MONTE_CARLO_REPORT.md)。
- [x] **六大热门「不肝不氪随时玩」变体玩法全栈实装与 13 阶段 E2E 全绿**：
  - `server-battle` + `server-platform` + `client` 全链路落地：① **现开三选一竞技场 (`draft_ghost`)** + **异步真人快照镜像闯关 (`async_ghost`)**（`/api/v1/draft/*`、7 胜 / 3 命、随时暂停持久化、真实玩家 `ghostPool` 同胜场匹配）；② **《五行幻境》真 DBG 牌库构筑升级**（开局 16 张精炼核心牌库 + `POST /api/v1/tower/deck_action` 营地免费加牌 / 删废牌 / 单卡精炼 `-1` 费且 `+1` 攻血威力）；③ **1v2 掌教斗地主 (`landlord_1v2`)**（45 血 + 5 甲 + 每回合额外 +1 灵气与强化英雄技能 vs 2 名联手小道士）；④ **2v2 双人组排对抗 (`duo_2v2`)**（队友互奶免 AOE 误伤、缺位自动补 AI）；⑤ **3 分钟同步极速·立誓倍筹 (`blitz_sync`)**（20 血 6 回合同步出牌 + 2→10 极速灵气 + `vow_double` 心理翻倍 + 6 回合综合战力裁决）；⑥ **无时限残局破阵解谜 (`puzzle_lab`)**（6 关内置道家残局库 + `GET/POST /api/v1/puzzles` 6 位分享码玩家自出题、零体力无限重试）；
  - 全栈自动化验证全绿：`go -C server-battle test -count=1 ./...`、`go -C server-platform/go/lf_lobby test -count=1 ./...` 与 `python ./tools/e2e_fullstack_test.py` 全部 **13/13** 生产模式全栈 E2E 阶段 `ALL_PASSED`。

## 3. 新电脑一键接续步骤

> **新电脑基础环境要求**：Git、GitHub CLI (`gh auth login` 登录 **`luyuancpp`** 账号以拉取私有 `art/` 子模块，并执行 `gh auth setup-git`)、Go **1.24+**、Python **3.11+**（零第三方 pip 依赖）、PowerShell 7 (`pwsh`)、Unity **7000.0.0a22**（仅客户端出包/自检时需要；若做 AI 生图则另配 `$env:OPENAI_API_KEY` 或执行 `codex login`）。

```powershell
# 0) 登录有 luyuan-cpp 私有仓权限的 GitHub 账号（确保 art/ 子模块可克隆）
gh auth login
gh auth setup-git

# 1) 克隆主控仓及全部 4 个子模块（art/ 已迁出 LFS，单文件均 <= 16.95 MiB，直接完整检出 1,938 份终版美术与音频）
git clone --recurse-submodules https://github.com/luyuan-cpp/lingfuduiyi.git
cd lingfuduiyi

# 2) 配置 server-platform 的 upstream 上游同步远端
pwsh ./tools/setup_remotes.ps1

# 3) 同步运行美术到 client/Assets/Art，并生成 < 4 MiB 小游戏首包与 11 组 CDN 分包（cdn-dist/ 为构建产物不进仓）
python ./tools/sync_art_to_unity.py
python ./tools/build_cdn_bundles.py

# 4) 验证 Go 单测、13 阶段全栈真实 E2E 与 6,000 局数值仿真
go -C server-battle test -count=1 ./...
go -C server-platform/go/lf_lobby test -count=1 ./...
python ./tools/e2e_fullstack_test.py
python ./tools/balance_monte_carlo.py

# 5) 启动本地联调双服（:19400 战斗服 + :19380 平台服），或用 Unity 7000 批处理自检/按风格与朝向出包
pwsh ./tools/dev_stack.ps1
pwsh -NoProfile -File tools/build_client.ps1 -Target SelfCheck -GameTheme all -Orientation both -UnityPath "$env:UNITY_EDITOR_PATH"
pwsh -NoProfile -File tools/build_client.ps1 -Target CaptureFidelity -GameTheme all -Orientation both -UnityPath "$env:UNITY_EDITOR_PATH"

# 6) 生产 Linux 一键 Docker 启动（强制强密钥 + 持久化卷 + 多源免费大模型热换）
LF_SHARED_SECRET="<32位以上随机密钥>" LF_PUBLIC_WS_URL="wss://your-domain" docker compose -f deploy/docker-compose.yml up -d --build
```

## 4. 仅剩待办（需渠道/云端生产凭证或本机模块安装）

- **微信/抖音小游戏真机提审**：本机 Unity 7000 尚未安装 `WebGL Build Support` 模块（上台机器已实编通过 0 错）；提审前需将 `LingfuArtRegistry` 非首包精灵改为 CDN/Addressables 按需延迟加载、托管 `WebGL.data.unityweb` 并填入正式渠道 AppID/Secret 与支付验签密钥。
- **Windows 智能应用控制提示**：本机 Smart App Control (`WinError 4551`) 会拦截运行本地刚编译的未签名 Go `.exe`（影响 `internal/payment` 单测二进制与 `tools/e2e_fullstack_test.py` 启动临时二进制）；`server-battle` 全量单测与 `lf_lobby` 编译 + `internal/lobby` 单测均已全绿通过，可在 Linux CI / Docker 容器或关闭 SAC 环境复跑全量 13 阶段 E2E。
- **新电脑作图恢复**：原 OpenAI API Key 已停用，换新电脑只需执行一次 `codex login`，调用随仓 `./tools/Invoke-ImageApi.ps1 -ForceCodexFallback`（锁定 `gpt-image-2.6-sunburst` + `max` 画质）即可无缝继续 2D 生图；若需 3D 模型优先检测本机 Tripo。
- **可选免费大模型慢脑 Key**：按 `server-battle/config/free_llm_providers.json` 配置对应免费供应商环境变量（不配则 0ms 自动回退本地快脑）。
