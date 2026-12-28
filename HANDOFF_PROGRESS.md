# 《灵符对弈》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 更新时间：2026-12-28 · 所有仓库统一归属 **`luyuan-cpp`**（私有美术子模块需使用有 `luyuan-cpp` 权限的 GitHub 账号 `luyuancpp` 拉取）。

## 1. 仓库矩阵与远端核验 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 远端已推核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/lingfuduiyi` | Public | `main` | 随本次主控仓提交更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/lingfuduiyi-art` | **Private** | `main` | `3165a38434b414115769474d112f5c2c6a0e4741`（全量 1,938 文件 / 570.71 MiB 已直接以标准 Git 推至远端，`LFS=0`，换机免受 GitHub LFS 配额限制） |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/lingfuduiyi-client` | Public | `main` | `d2ad4afb2a9ffc1a893b1053c6041c4c0a5a54cb`（含 `XuanmingV4UiRuntimePolish` V4 UI 保真底座） |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/lingfuduiyi-server-platform` | Public | `main` | `5d1bef8d107b126d25276f09e5a45c9899fd03f0`（含补齐入仓的 `go/lf_lobby/scripts/sync_upstream_bugfix.ps1`） |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/lingfuduiyi-server-battle` | Public | `main` | `5d5d7a63373e3421ffa5118c4d2562d62c3c6719` |

- **终版美术源私库**：`luyuan-cpp/lingfu-duiyi-art-backup` 分支 `art/lingfu-duiyi` 终版交付提交 `4fb4a8577174e38a71cb0acd81f94d557fcf1a25`（第 72 批终版美术 `e30f8d6353318de34cdb82c27db7c6460e1fe72d`），**772/772 静态用途 + 456/456 计入动作（含肖像衍生共 457 动作包、覆盖全部 90 位角色）全量验收，缺项与待审均为 0**。
- **平台服上游基线**：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `921f7e89ce37e5382bf6974b1b87fd76a054f088`（**零修改任何上游文件**，保留 `upstream` 远端）。

## 2. 已完成并实机/实测验证的里程碑

- [x] **终版全量美术瘦身同步（456+1 动作 + 772 静态 + 12 音效）**：
  - 升级 `tools/slim_art_from_backup.py`（保留 `art/audio/`、按 `accepted-assets.json` 全量提取 457 动作包、归一化 13 处 `-v2`/`runtime-v3` 路径、输出与缩放后贴图精确对齐的 `atlas.json` 含 `rectUnityBottomLeft` 与脚底锚点 `pivotNormalizedUnityBottomLeft`）；
  - 全量核验 `SLIM_OK files=998 anim_pkgs=457 counted_actions=456 lossless=398 src=3923.16MiB -> slim=563.37MiB (85.64% reduction)`、`ANIM_INTEGRITY_OK packages=457 counted_actions=456 wavs=12 invalid_frames=0`；
  - `tools/sync_art_to_unity.py` 同步 `1836` 文件（`537.83 MiB`、`nine_slice=46`）；`tools/build_cdn_bundles.py` 生成 **`core-boot.zip = 2.567 MiB (< 4 MiB)`** 与 10 个按需远端 CDN 分包（共 11 包，随从/经典角色动作拆包流式加载）。
- [x] **Unity 7000 客户端全量 457 动作精确切片烘焙 + 双帧动画器 + 真实 WebGL 编译**：
  - 升级 `LingfuArtRegistry.cs`、`LingfuSpriteSheetAnimator.cs`（精确脚底锚点）、`LingfuSceneBuilder.cs`（优先读取 `atlas.json` 零均分误差 + `BossPortrait` 挂帧动画器）、`LingfuGameApp.cs`（英雄/首领全动作驱动）与 `LingfuProtocolDtos.cs`（补齐自定义 PVE 与 `+35%` 破绽 DTO）；
  - 实跑 `pwsh -NoProfile -File tools/build_client.ps1 -Target SelfCheck` 退出码 **0**，`client/IntegrationReports/unity_batch_verification.json` 全项 `ok: true`：**`total_sprites_bound: 870`、`fx_clips_bound: 31`、`hero_anim_clips_bound: 22`、`boss_anim_clips_bound: 30`、`character_anim_clips_bound: 457`、`clip_frames_invalid: 0`、`audio_clips_bound: 12`、`boss_animator_wired: true`、`nine_slice_verified: 46/46`、`cdn_boot_bytes: 2691777 (< 4 MiB)`**；
  - 实跑 `pwsh -NoProfile -File tools/build_client.ps1 -Target WebGL` 退出码 **0**（`total_errors: 0`、耗时 `327.02s`，产物 `client/Builds/WebGL`，`WebGL.wasm.unityweb` 7.53 MiB、`WebGL.loader.js` 0.05 MiB、`WebGL.framework.js.unityweb` 0.08 MiB；注：当前 `WebGL.data.unityweb` 为 307.89 MiB 因 `LingfuArtRegistry.asset` 直引 870 精灵，上微信/抖音小游戏提审时须搭配 CDN 数据包托管或切换 Addressables 远端加载）；
  - **`client@d2ad4af` 新增 V4 UI 保真底座**：`Assets/Scripts/Gameplay/XuanmingV4UiRuntimePolish.cs` + `Assets/Editor/LingfuSceneBuilder.cs`（`1920x1080` `matchWidthOrHeight = 1.0` 1:1 高度整数缩放、`Image.Type.Sliced` 严格 `sprite.border > 0` 守卫、按钮/卡牌与大弹窗零额外 DrawCall 玉色接触阴影、深色控件浅色字暗玉描边+投影 V4 排版层级）。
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

> [!WARNING]
> **不要加 `--recursive` / `--recurse-submodules`**！`server-platform` 继承了上游 C++ 仓 `xuanming-server-mmo` 的 23 个 `third_party/*` 嵌套子模块，而《灵符对弈》仅使用纯 Go 的 `server-platform/go/lf_lobby`。请显式只初始化 4 个顶层子模块：`git submodule update --init art client server-platform server-battle`，可避免数 GB 无用下载和私有嵌套仓拉取失败。

```powershell
# 方式 A：新电脑已有克隆仓，直接 pull 增量同步
gh auth switch -u luyuancpp   # 若首次使用先执行 gh auth login 登录 luyuancpp
gh auth setup-git
git pull --ff-only origin main
git submodule sync
git submodule update --init art client server-platform server-battle

# 方式 B：新电脑全新 clone 拉取（art/ 已迁出 LFS，单文件均 <= 16.95 MiB，直接完整检出 1,938 份终版美术与音频）
gh auth login                 # 登录有 luyuan-cpp 私有仓权限的 luyuancpp 账号
gh auth setup-git
git clone https://github.com/luyuan-cpp/lingfuduiyi.git
cd lingfuduiyi
git submodule update --init art client server-platform server-battle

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

# 5) 启动本地联调双服（:19400 战斗服 + :19380 平台服），或用 Unity 7000 批处理自检/出包
pwsh ./tools/dev_stack.ps1
pwsh -NoProfile -File tools/build_client.ps1 -Target SelfCheck -UnityPath "$env:UNITY_EDITOR_PATH"

# 6) 生产 Linux 一键 Docker 启动（强制强密钥 + 持久化卷 + 多源免费大模型热换）
LF_SHARED_SECRET="<32位以上随机密钥>" LF_PUBLIC_WS_URL="wss://your-domain" docker compose -f deploy/docker-compose.yml up -d --build
```

## 4. 新电脑接手后继续推进任务清单

**四大成品标杆品质门禁冲刺（`AGENTS.md` §2.5，从功能完备推进至 90 分成品标杆）与渠道上线收尾：**

1. **① UI 品质门禁（基于已落地的 `XuanmingV4UiRuntimePolish` V4 底座）**：锁定 1 页视觉契约 → 通过随仓 `./tools/Invoke-ImageApi.ps1`（`gpt-image-2.6-sunburst` + `max` 画质，两级自动兜底，需先配 `$env:OPENAI_API_KEY` 或执行一次 `codex login`）定稿大厅/战斗 HUD/结算 3 张基准母图 → 同源拆件 1:1 对齐并输出实机/Editor 截屏并排对照 + 安全区/胶囊避让核验。
2. **② 场景品质门禁（`.dream-loop/target.png` + `visual-scorecard`）**：截取现有实机画面生成同构图目标图 `.dream-loop/target.png` → 落地三层明度/饱和度分离、环境粒子/水波 Shader 与色彩分级/暗角 → 输出优化前后实机截屏对比与 `visual-scorecard` 评分记录。
3. **③ 角色动作 4 段手感与 `AudioMixer` 总线实测证据**：核验并补齐关键动作 4 段节奏（前摇 → 挤压拉伸爆发帧 → 30–60ms 命中定帧 → 收招缓冲）、受击反馈与 `AudioMixer` 分贝总线/Ducking 实测分帧截屏或录屏。
4. **④ 数值与良心商业化持续门禁**：后续任何卡牌/词缀微调后复跑 `python ./tools/balance_monte_carlo.py`（维持三派系胜率差 ≤ 8%）与 `python ./tools/e2e_fullstack_test.py`（13/13 全绿，零 P2W / 反上班红线）。
5. **⑤ 微信/抖音小游戏提审与生产凭证接入**：将 `LingfuArtRegistry` 非首包精灵改为 CDN / Addressables 按需延迟加载（把 `WebGL.data.unityweb` 拆至 CDN 托管），并在云端配置正式渠道 AppID/Secret、支付验签密钥与 `LF_SHARED_SECRET`；如需开启拟人 PVE 慢脑，按 `server-battle/config/free_llm_providers.json` 配置对应免费供应商环境变量（不配则自动 0ms 回退本地快脑）。
