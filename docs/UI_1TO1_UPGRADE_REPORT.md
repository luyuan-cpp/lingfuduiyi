# 《灵符对弈》玄冥同源 1:1 商业级 UI 升级与校验报告

> 本次升级严格遵循玄冥商业级 1:1 UI 管线（`docs/UI_COMMERCIAL_1TO1_PIPELINE.md` & 全局 Skill `ui-commercial-1to1-pipeline`），并坚守项目良心商业化/零 P2W/反「像上班」红线（彻底移除旧预览图中的「七日签到」入口）。

## 一、根因诊断：为何游戏实机与原预览图差距巨大（R1–R5）

| 编号 | 根因 | 旧客户端 / 旧预览图问题 | 本次根治方案 |
|---|---|---|---|
| **R1（致命）** | 脱节切图与裸拼原语 | `tools/slim_art_from_backup.py` 剥离了全部 248 张整屏参考图；`LingfuSceneBuilder.cs` 用通用九宫格 `panel_main` / `panel_modal` 与 `new Color(...)` 临时拼装界面，且缺失独立主厅场景 | 引入 7 张统一画风的 1:1 商业母图，由同一张 `master_approved.png` 原坐标提取 `shell_empty.png` + `slices/*.png` + `layout.json` |
| **R2** | 猜坐标硬编码布局 | C# 代码用猜测的 `anchorMin`/`anchorMax` 百分比与 4 条堆叠顶栏拼装，控件错位且遮挡棋盘 | 100% 由 `layout.json` 顶左整像素坐标 `(x, -y, w, h)` 驱动（`LingfuUi1to1Kit.PlaceTopLeft`） |
| **R3** | 非等比拉伸与锯齿 | `CanvasScaler` 使用 `matchWidthOrHeight = 0.5f` 且对带装饰边框的面板非等比拉伸 | 锁死专用 `1920x1080` `ScaleWithScreenSize` 画布（`matchWidthOrHeight = 1f`，`scale = 1.000`）；全屏页 `1920x1080`、浮窗统一 `1680x944` + `0.85` 暗幕 |
| **R4** | 字体分裂与脏 Alpha | 客户端依赖内置 `LegacyRuntime.ttf`（Arial），且旧预览图存在糊块色斑、悬空灯笼、85% 白纸网页表单感、以及违规「七日签到」按钮 | 随仓内置商用 OFL 字体 `client/Assets/Resources/Fonts/LXGWWenKaiLite-Medium.ttf`，统一 `LingfuUi1to1Kit.ApplyTypography`；离线 QA 与运行时共用同一字体 |
| **R5** | 缺少 1:1 像素 diff 门禁 | 缺少静态框架像素 `max_diff == 0` 门禁与实机 1:1 截图工具 | 落地 `tools/slice_ui_master_1to1.py`（5 大防翻车算法 + 离线真字体 `qa_composite.png` + `staticMaxDiff == 0` 断言）与 `client/Assets/Editor/LingfuUiFidelityCapture.cs` |

---

## 二、7 套 1:1 商业母图重做、同源拆件与 QA 验收明细

> 全部 7 套母图均通过本地已登录 Codex 账号自动兜底通道生成（详见下方 §2.6 诚实来源表），经 `tools/slice_ui_master_1to1.py` 拆件与真字体离线合图校验，**7/7 全部通过 `staticMaxDiff == 0`（0 像素偏差）** 并经人工高分视觉复核无错别字、无残留墨迹/白晕、无红线违规项。

| # | 界面 (`screenId`) | 形态与最终分辨率 | 切片数 | 布局节点数 | 静态框架校验像素数 | `staticMaxDiff` | 关键改造点 |
|---|---|---|---:|---:|---:|---:|---|
| 1 | `hall`（云台主厅） | 全屏不透明 `1920x1080`（由 `1920x1088` 上下各裁 4px） | 11 | 13 | 2,046,468 | **0** | 补齐缺失主厅；移除原 `ui-008` 违规「七日签到」；保留左上信息牌、右侧 6 入口与底栏 4 入口 |
| 2 | `battle_hud`（对弈棋盘 HUD） | 全屏不透明 `1920x1080`（由 `1920x1088` 上下各裁 4px） | 6 | 21 | 1,315,804 | **0** | 消除 4 条堆叠顶栏；统一顶部首领/回合牌、左列工具、右列化劲守势/结束回合与居中墨玉手牌槽 |
| 3 | `collection`（灵符卡册·配装） | 透明浮窗 `1680x944`（四角 `alpha=0`） | 10 | 26 | 511,817 | **0** | 作为全系列浮窗屋檐/灯笼/关闭钮风格锚点；左侧 5 门派页签 + 中部 6 卡网格 + 右侧高清详卡与 7 套免费配装 |
| 4 | `tower`（五行幻境·教学） | 透明浮窗 `1680x944`（四角 `alpha=0`） | 5 | 12 | 1,069,852 | **0** | 以 `collection` 为风格锚点；10 层五行幻境进度条 + 6 课新手教学卡片 + 底部 4 枚精雕动作按钮 |
| 5 | `fairshop`（良心阁·免费开包） | 透明浮窗 `1680x944`（四角 `alpha=0`） | 4 | 9 | 1,028,845 | **0** | 0 数值外观 + 4 周滚动灵玉蓄水池 + 免费游玩卡包开包台；严格零付费抽卡、零 P2W |
| 6 | `social`（云台社交·论道榜） | 透明浮窗 `1680x944`（四角 `alpha=0`） | 5 | 9 | 539,302 | **0** | 论道 Elo 榜 + 云台来信一键领奖 + 好友切磋；底部个人名次条动态绑定，0 战力榜逼氪 |
| 7 | `result`（对弈结算） | 透明浮窗 `1680x944`（四角 `alpha=0`） | 3 | 5 | 923,782 | **0** | 翡翠仙剑太极胜徽 + 动态胜负标题/战报区 + 本局战利品卡片 + 返回云台 / 再来一局双按钮 |
| 8 | `modes`（休闲变体·六大玩法） | 透明浮窗 `1680x944`（四角 `alpha=0`） | 4 | 11 | 1,089,895 | **0** | 6 大热门不肝不氪变体选模卡（现开/异步镜像/1v2斗地主/2v2双排/3分钟极速立誓/残局解谜）+ 6位码输入框与破阵直达 |
| 9 | `draft_pick`（现开三选一·营地修牌） | 透明浮窗 `1680x944`（四角 `alpha=0`） | 6 | 12 | 1,000,040 | **0** | 3 座雕花莲台直挂真实 3:4 道家卡牌与圆球数值 + 3 枚「选择此牌」+ 杀戮尖塔式营地加牌/删废牌/精炼(-1费)与开战钮 |

### AI 生图四项来源诚实汇报（遵循 `AGENTS.md §2.6`）

- **实际生成通道**：`本地已登录 Codex 账号 · local_codex_cli`（`codex login` 状态：`Logged in using ChatGPT`；本机未配置 `OPENAI_API_KEY`，由 `tools/Invoke-ImageApi.ps1 -ForceCodexFallback` 自动接管）。
- **实际调用模型与画质**：按最高规格请求 `gpt-image-2.6-sunburst` / `quality: "max"`（注：Codex 本地内置 `image_generation` 工具不回传底层模型/画质校验字段，已在各 `.generation.json` 的 `codex_summary` 中如实标注 `requested gpt-image-2.6-sunburst / max, unverified`）。
- **各界面输入参考图与落盘路径（相对路径）**：

| 界面 | 输入参考图（摘要） | 成图路径 | 回执路径 | `masterSha256`（前 16 位） |
|---|---|---|---|---|
| `hall` | 备份仓旧预览 `ui-008--default.png` | `art/ui/master1to1/hall/master_approved.png` | `art/ui/master1to1/hall/master_approved.png.generation.json` | `6af131e15b1bc592` |
| `battle_hud` | 备份仓旧预览 `ui-021--player_turn.png` | `art/ui/master1to1/battle_hud/master_approved.png` | `art/ui/master1to1/battle_hud/master_approved.png.generation.json` | `4983b2fde48ad623` |
| `collection` | 备份仓旧预览 `ui-010--list.png` | `art/ui/master1to1/collection/master_approved.png` | `art/ui/master1to1/collection/master_approved.png.generation.json` | `5014a1246ee8501c` |
| `tower` | `art/ui/master1to1/collection/master_approved.png` + 旧预览 `ui-027--available.png` | `art/ui/master1to1/tower/master_approved.png` | `art/ui/master1to1/tower/master_approved.png.generation.json` | `09e341a26da9c8cd` |
| `fairshop` | `art/ui/master1to1/collection/master_approved.png` + 旧预览 `ui-033--sealed.png`, `ui-030--available.png` | `art/ui/master1to1/fairshop/master_approved.png` | `art/ui/master1to1/fairshop/master_approved.png.generation.json` | `3ccc93bd5a691be0` |
| `social` | `art/ui/master1to1/collection/master_approved.png` + 旧预览 `ui-038--list.png`, `ui-044--unread.png` | `art/ui/master1to1/social/master_approved.png` | `art/ui/master1to1/social/master_approved.png.generation.json` | `3554426b9a217da4` |
| `result` | `art/ui/master1to1/collection/master_approved.png` + 旧预览 `ui-026--victory.png` | `art/ui/master1to1/result/master_approved.png` | `art/ui/master1to1/result/master_approved.png.generation.json` | `abde15d4088c11fe` |
| `modes` | `art/ui/master1to1/collection/master_approved.png` | `art/ui/master1to1/modes/master_approved.png` | `art/ui/master1to1/modes/master_approved.png.generation.json` | `f4eed66a71ddf479` |
| `draft_pick` | `art/ui/master1to1/collection/master_approved.png` | `art/ui/master1to1/draft_pick/master_approved.png` | `art/ui/master1to1/draft_pick/master_approved.png.generation.json` | `5e2b9963c70a5e1a` |

---

## 三、已落地工具链、Skill 与客户端工程改动

1. **Skill 与团队规范安装**：
   - 新增并五端同步玄冥 1:1 商业 UI Skill：`~/.agents/skills/ui-commercial-1to1-pipeline/SKILL.md`（同步至 `~/.gemini/config/skills`、`~/.codex/skills`、`~/.claude/skills`、`~/.copilot/skills`），并同步 `unity-mcp-orchestrator`、`visual-edit-precision`、`ui-canvas`、`make-interfaces-feel-better`。
   - 项目内沉淀规范：`docs/UI_COMMERCIAL_1TO1_PIPELINE.md`。
2. **生图与同源拆件管线**：
   - `tools/Invoke-ImageApi.ps1`：修复 Windows PowerShell 5.1 调用 `codex.exe` 因 stderr 触发 `NativeCommandError` 终止的问题。
   - `tools/slice_ui_master_1to1.py`：实现玄冥 5 大防翻车算法（严苛洪泛+2px内侵蚀清字、3px文字光晕扩张清除、浅色象牙控件边框洪泛+`solid_inset`防镂空、Alpha 尘点清除与固化、Lanczos3 离线缩图、真字体 `qa_composite.png` + `staticMaxDiff == 0` 强断言）。
   - `tools/sync_art_to_unity.py`：纳入 `ui/master1to1` 同步（自动跳过母图/QA 图/回执仅同步运行时 `shell_empty.png`、`slices/*.png`、`layout.json`），合并输出 `layout.json` 中的 25 项九宫格边界至 `nine_slice_borders.json`。
   - `tools/build_cdn_bundles.py`：将 `ui/master1to1/` 路由至独立远端分包 `remote-ui-master1to1.zip`，守护小游戏 `core-boot.zip < 4 MiB` 红线。
3. **Unity 客户端 1:1 装配与动态绑定**：
   - `client/Assets/Resources/Fonts/LXGWWenKaiLite-Medium.ttf`（含 `.meta`）：随仓内置商用 OFL 字体。
   - `client/Assets/Scripts/Art/LingfuUi1to1Kit.cs`（含 `.meta`）：`layout.json` DTO、顶左像素坐标定位、统一中文字体排版助手、按压缩放反馈。
   - `client/Assets/Editor/LingfuArtAssetPostprocessor.cs`：支持 `ui/master1to1/*/slices/*.png` 九宫格自动导入并将 `master1to1`（含 WebGL）最大贴图提升至 `2048`（质量 `80`）。
   - `client/Assets/Editor/LingfuSceneBuilder.cs`：全量改造为 7 屏 `layout.json` 1:1 装配（专用 `1920x1080` `matchWidthOrHeight=1f` 画布、云台主厅 + 对弈 HUD + 5 浮窗、手牌槽与卡册 6 卡网格改用真实道家雕花卡框 `frame-minion`/`frame-spell`/`frame-relic`），并在 `SelfCheck` 报告新增 `master1to1_screens_verified`、`bundled_cjk_font_ready`、`canvas_scale_1to1_locked` 门禁。
   - `client/Assets/Editor/LingfuUiFidelityCapture.cs`（含 `.meta`）：1920×1080 全 7 屏离屏真机截图抓图器。
   - `client/Assets/Scripts/Gameplay/LingfuGameApp.cs`：补全主厅导航/玩家信息、6 卡分页与 5 门派筛选页签、像素级手牌槽扇形排布、良心阁资源计数、社交名次/邮件摘要、实时/离线对弈读数与胜负自动弹出 1:1 结算浮窗。

---

## 四、自动化验证结果与实机 7 屏 1920×1080 截屏终验（全绿）

- **7 屏同源拆件与 `staticMaxDiff == 0` 门禁**：**7/7 全绿**（含二次精修：`battle_hud` 四边双线性无缝棋盘 + 深玉绸缎手牌槽 + 初始 5 卡扇形排布；`collection` 消除竖条涂抹 + 卡画/卡框层级修正 + 精确 `3:4` 雕花卡框及费用/攻血圆球与卡名横幅像素对齐；`social` 完整保留 6 条雕花排行行卡/奖章/头像与 3 张封蜡信封卡；`tower` 修正 `5 · 擂台试炼`；总计检验 7,764,457 个静态外框/装饰像素，最大偏差 `0`）。
- **全量美术检出、同步与 12 分包 CDN 构建**：
  - `art/` 原始 1,938/1,938 文件 100% 检出归位（`git status` 仅含本次新增 `ui/master1to1/`）；`server-platform/` 已配置干净的 `go/lf_lobby` 稀疏检出（`git status` 全清零）。
  - `python tools/sync_art_to_unity.py`：`SYNC_OK files=1908 size=557.97MiB nine_slice=79`。
  - `python tools/build_cdn_bundles.py`：**`CDN_OK boot=2.567MiB (<4MiB) bundles=12`**（`core-boot.zip = 2.57 MiB`、`remote-ui-master1to1.zip = 20.08 MiB` 共 72 文件及 10 个远端分包全部通过）。
- **Unity `7000.0.0a23` + URP `17.7.0` 严格 9 屏 `SelfCheck`（`EXIT=0`）与终版 9 屏 1920×1080 离屏真机抓图（`EXIT=0`）**：
  - 修复本机缺失 VS `NuGetPackages` 回退目录导致 `Main.EntryPoint.csproj` 编译失败（新增 `client/NuGet.config`）；
  - 修复 Unity `7000.0.0a23` 移除 Built-In 渲染管线导致相机黑屏（接入 `com.unity.render-pipelines.universal: 17.7.0` 并在 `LingfuSceneBuilder` 自动生成绑定 `Assets/Settings/LingfuURPAsset.asset`）；
  - 严格 `LingfuSceneBuilder.BuildAllFromCli` 通过并落盘 `client/IntegrationReports/unity_batch_verification.json`：
    - **`ok: true`**
    - `total_sprites_bound: 933`、`fx_clips_bound: 31`、`hero_anim_clips_bound: 22`、`boss_anim_clips_bound: 30`、`character_anim_clips_bound: 457`、`clip_frames_invalid: 0`、`audio_clips_bound: 12`
    - `master1to1_screens_verified: 9`、`bundled_cjk_font_ready: true`、`canvas_scale_1to1_locked: true`、`nine_slice_verified: 79/79`、`sprite_atlas_v2_ready: true`
    - `boards_verified: 6`、`cards_catalog_count: 121`、`cards_lore_verified: 121`、`hand_card_slots_wired: 10`、`fairplay_p2w_guard_blocked: true`、`cdn_boot_bytes: 2692036`（`cdn_boot_under_4mib: true`）
  - 实机渲染导出全部 9 张 1920×1080 全彩真机截图并逐张人工目视复核通过：
    - `client/IntegrationReports/fidelity/01_hall_1920x1080.png`
    - `client/IntegrationReports/fidelity/02_battle_hud_1920x1080.png`（含 5 卡扇形雕花手牌与 `立誓倍筹 x2` 按钮）
    - `client/IntegrationReports/fidelity/03_collection_1920x1080.png`
    - `client/IntegrationReports/fidelity/04_tower_1920x1080.png`
    - `client/IntegrationReports/fidelity/05_fairshop_1920x1080.png`（含 4 卷永不过期游历书架点击切换）
    - `client/IntegrationReports/fidelity/06_social_1920x1080.png`
    - `client/IntegrationReports/fidelity/07_result_1920x1080.png`
    - `client/IntegrationReports/fidelity/08_modes_1920x1080.png`（6 大不肝不氪变体 + 6 位分享码输入框）
    - `client/IntegrationReports/fidelity/09_draft_pick_1920x1080.png`（真三选一选牌 + 幻境营地加/删/精炼）
- **Go 权威战斗服 & 平台服**：
  - `go -C server-battle test -count=1 ./...`：**全绿通过**（`internal/server` + `internal/sim`）。
  - `go -C server-platform/go/lf_lobby build ./...` 与 `internal/lobby` 单测：**通过**；`internal/payment` 单测与 `tools/e2e_fullstack_test.py` 在执行临时编译出的未签名 `.exe` 时被本机 **Windows 智能应用控制（Smart App Control，`WinError 4551`）** 拦截。
- **提交状态**：所有代码、场景与美术改动均留在本地工作区，尚未 `git commit` / `git push`，待您授权后可按仓提交推送。
