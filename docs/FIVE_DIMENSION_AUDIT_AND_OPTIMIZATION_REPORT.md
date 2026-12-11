# 《灵符对弈》5 维度深度审计与优化报告

> 依据项目根目录 `AGENTS.md` 与 `gamedev-skills-hub` / 专项 GameDev Skills（`card-game`、`gamedev-balance-check`、`ai-behavior-trees-utility-ai`、`multiplayer-networking`、`gamedev-security-audit`、`manage-sprite-atlas`、`optimize-web`、`game-ui-ux`、`optimize-text-mesh-pro`、`unity-animation`、`game-feel`、`create-vfx-effects`、`shader-programming`、`audio-design`、`input-systems`、`optimize-audio`）对全仓四子模块进行系统审查。
>
> **总控已完成项（本次不重复改动）**：
> - `client/Assets/link.xml` IL2CPP/WebGL 防裁剪规则；
> - `client/ProjectSettings/ProjectSettings.asset` 开启 `runInBackground: 1`；
> - `client/Assets/Scripts/Input/LingfuSafeAreaFitter.cs` 补齐 `Screen.width`/`Screen.height` 变更检测与 `<= 0` 守卫。

---

## 一、优先等级总览（P0 / P1 / P2）

### P0（阻塞验收 / 破坏核心公平性 / 高危安全漏洞）

| 编号 | 维度 | 位置 | 问题描述 | 修复方案 | 状态 |
|---|---|---|---|---|---|
| P0-1 | ④ 动画/客户端 | `client/Assets/Editor/LingfuArtAssetPostprocessor.cs` + `client/Assets/Editor/LingfuSceneBuilder.cs` + `client/Assets/Resources/LingfuArtRegistry.asset` | `LingfuArtAssetPostprocessor` 将 `animations/` PNG 从 `1536x1536` / `1536x1026` 压至 `maxTextureSize = 1024`，但 `BakeHeroAnimClips` 直接使用相对原图的 `runtimeScaleFromMaster` 计算 UV，导致部分帧越界后回退为未缩放 `1344x1344`（超出 `1024x684` 贴图），且最新生成的 `LingfuArtRegistry.asset` 仅绑定 19/22 段剪辑，`unity_batch_verification.json` 当前为 `ok: false`。 | 保留 `animations/` 合理尺寸上限（原生/移动 2048，WebGL 1024）并读取源 PNG 尺寸作为参考画布烘焙 UV，补齐全部 22/22 段英雄动作（含 `hero-01/front3q/attack`、`hero-01/portrait/attack` 与 `hurt`），在 `RunSelfChecks` 增加每帧像素矩形边界校验（`clip_frames_invalid == 0`）与 `hero_anim_clips_bound >= 22` 断言。 | 已完成并验证 |
| P0-2 | ① 对弈规则 | `server-battle/internal/sim/engine.go` | PvP 首回合开局时所有玩家统一初始化 `MaxMana = 1, Mana = 1`，随后切换到 P2 时 `advanceSeatTurnLocked` 再次 `MaxMana++`，导致 P2 从第 1 回合起永久比 P1 多 1 点法力上限（叠加后手 `4` 牌 + 抽 1 牌 + `借气符` 形成极端后手碾压）。 | PvP 模式（`r.Boss == nil`）下为 `idx != r.ActiveIdx` 的后手玩家开局初始化 `MaxMana = 0, Mana = 0`（等待轮到自己回合时自增至 1），并为先手补齐第 1 回合抽牌；已补单测覆盖。 | 已完成并验证 |
| P0-3 | ① 对弈安全 | `server-battle/internal/sim/engine.go` | `mulligan` 未对 `ReplaceIndices` 去重，同一索引重复提交可被连续替换并循环洗入/抽出多张牌；`coop_raid` / 多人 `arena_table` 认输未推进回合，可能导致对局永久卡死（Soft-lock）；`dealDamageToTargetLocked` 中 `bm.Def.Taunt \|\| bm.InstanceID == targetID` 的遍历顺序允许绕过讽刺护卫直击后排或主将。 | 换牌索引严格去重；认输后按 `prep`/`mulligan`/`battle` 合作与多人座位状态推进回合；提取 `pickBoardTargetLocked` 强制嘲讽优先，杜绝绕过护卫。 | 已完成并验证 |
| P0-4 | ① 平台安全/并发 | `server-platform/go/lf_lobby/internal/lobby/service.go` + `expansion_handlers.go` + `meta_handlers.go` | 1) `settle_callback_url` 允许客户端传入任意 URL，存在 SSRF 与 HMAC 签名 Oracle 风险；2) HTTP JSON 解码缺少 `io.LimitReader`，易受超大请求体内存耗尽攻击；3) `handleSaveDeck` / `handleSaveLoadout` 在 `s.mu.Unlock()` 后读取 `p.ActiveDeckID` / `p.ActiveLoadoutSlot` 存在竞态；4) 购买接口对 `cashAmountCents <= 0` 与跨渠道 `ReceiptID` 键隔离不够严格。 | 校验 `settle_callback_url` 仅允许空值（回落同源）或本机/同 Host 的 `/api/v1/match/settle`；增加有上限的 `decodeJSONBody` 解码辅助与集合上限；锁定范围内快照玩家激活槽位；校验现金价 `> 0` 并用 `provider\|receiptID` 隔离回执。 | 已完成并验证 |

---

### P1（重大体验短板 / 数值失衡 / WebGL 合批与架构缺陷）

| 编号 | 维度 | 位置 | 问题描述 | 修复方案 | 状态 |
|---|---|---|---|---|---|
| P1-1 | ② 卡牌策划/平衡 | `tools/generate_card_catalog.py` + `server-battle/internal/sim/cards_data.go` + `server-platform/go/lf_lobby/internal/fairplay/cards_data.go` | 1) 三派系 `build_starter_decks` 清一色生成 30 张灵侍、0 法术、0 法器，与新手关卡引导及 `stance_shift` 机制脱节；2) 部分中立法器存在“5 费 2/2、6 费 2/3 被 4 费 4/3 严格完爆”的费用倒挂；部分高费过牌/群伤性价比偏低；3) 词缀 `affix_fire_forge` 破盾反震与 PvP `affix_wood_bloom` / `affix_metal_sharp` 未全分支闭合。 | 重构初始套牌构筑为 18 灵侍 + 10 法术（含派系破盾/回响/群伤/回生）+ 2 法器；修正中立法器随费用单调递增及高费过牌/群伤曲线；补齐词缀触发与 PvP AoE 清场逻辑并重生成 121 卡双端目录，通过洗牌均匀性与 40 局 AI 镜像对弈仿真单测。 | 已完成并验证 |
| P1-2 | ① WebGL 合批与画质 | `client/ProjectSettings/EditorSettings.asset` + `QualitySettings.asset` + `Assets/Editor/LingfuArtAssetPostprocessor.cs` + `LingfuUiSpriteAtlasPrebuild.cs` + `LingfuBuildPipeline.cs` | 1) `EditorSettings.asset` 原 `m_SpritePackerMode` 为关闭状态，未启用 `SpriteAtlasV2` UI 合批；2) `QualitySettings.asset` 将 WebGL 默认画质设为 `3 (High)`，加重低端小游戏机型负担；3) 音频导入缺少压缩/单声道优化。 | 启用 `SpriteAtlasV2` 并生成 `Assets/Atlases/LingfuUIControls.spriteatlasv2` 独立 UI 控件图集（与 CDN 卡牌/棋盘包隔离，首包保持 `2.57 MiB < 4 MiB`）；WebGL 默认质量调为 `1 (Low)`（`vSyncCount: 0`）；补齐音频导入策略（BGM `Streaming/Vorbis`、SFX `forceToMono + ADPCM`）与 WebGL `ManagedStrippingLevel.Medium`。 | 已完成并验证 |
| P1-3 | ① Battle Server 健壮性 | `server-battle/internal/server/http_ws.go` + `ws.go` + `sim/engine.go` + `ai_strategy.go` | `BattleRoom` 未持久化局内洗牌 `Seed`；创建房间未校验空 `RoomID` 与重名覆盖；WS 读取缺少截止超时与较紧的服务器端单帧上限；残留在局中的僵尸 Socket 会阻止房间被闲置回收；AI 斩杀评估遗漏 `copy_last_spell`。 | 保存 `Seed` 方便复盘定位；拒绝空（400）或冲突（409）的 `RoomID`；设置 120s WS 读超时与 256 KiB 服务端帧上限；闲置超 `2*RoomIdleTTL` 强制清理；完善 AI `copy_last_spell` 斩杀判定。 | 已完成并验证 |
| P1-4 | ③ UI/UX 与小游戏适配 | `client/Assets/Editor/LingfuSceneBuilder.cs` + `LingfuGameApp.cs` + `LingfuUiFocusNavigator.cs` + `LingfuPlatformBridge.jslib` | 1) `LoadLocalCardCatalog` 仅支持本地路径 `File.ReadAllText`，WebGL 下无法直接加载 `StreamingAssets`；2) 手牌区仅固定 4 个槽位（上限为 10 张）；3) `TabBtn_4` 与静音按钮紧贴右上角 `x=0.89~0.98`，小游戏端会被微信/抖音胶囊按钮遮挡；4) 部分正文 `fontSize` 为 `16-17` 偏小且缺乏对比度描边；5) `LingfuUiFocusNavigator` 切换页签时未跳过隐藏控件。 | 增加 WebGL `UnityWebRequest` 协程加载目录；手牌区扩展为 10 槽动态扇形弧度排布、法力可施放高亮与空槽隐藏；顶栏与静音按钮整体左移留出右上角 `0.86~1.00` 胶囊避让区（含 jslib `LF_GetCapsuleRightInsetRatio`）；UI 正文提升至 `19~24` 号并添加 `Shadow`；焦点导航跳过失活/不可交互节点并在切页后自动聚焦首个可用控件。 | 已完成并验证 |
| P1-5 | ⑤ 动画/手感/Shader/音频 | `LingfuGameApp.cs` + `LingfuAudioManager.cs` + `LingfuSpriteSheetAnimator.cs` + 新建 `LingfuGameFeelController.cs` & `LingfuDaoistSprite.shader` | 1) AI 出牌节奏使用受 `timeScale` 影响的 `WaitForSeconds`；2) 在线对战未持续驱动 `heroAnimator` 播放 `cast` / `attack` / `hurt` / `victory` / `defeat` 并在单次播放后恢复 `idle`；3) 缺统一低耗道家闪白/流光自定义 Shader、受击 `trauma^2` 震屏与飞符抛射反馈、`reduceMotion` 开关；4) `AudioManager` 缺少感知分贝曲线、并发 SFX 池（含微调音高/音量防连击机械感）与结算音效压低背景乐（Ducking）。 | 改用 `WaitForSecondsRealtime`；扩展 `LingfuSpriteSheetAnimator` 支持 `hideTargetOnStop` 与 `autoReturnClipKey` 并在联网/人机全流程驱动英雄动作；新增移动端/WebGL 安全 Built-in Shader `Lingfu/DaoistSprite` 与 `LingfuGameFeelController`（`trauma^2` 震屏、贝塞尔飞符、无障碍 `reduceMotion`）；升级音频管理器支持平方感知增益、6 声道池化限流与非破坏性 BGM Ducking。 | 已完成并验证 |

---

### P2（体验微调 / 运维容量治理）

| 编号 | 维度 | 位置 | 问题描述 | 修复方案 | 状态 |
|---|---|---|---|---|---|
| P2-1 | ① 平台内存边界 | `server-platform/go/lf_lobby/internal/lobby/service.go` + `meta_handlers.go` | 已结算房间、已完成匹配票据、好友切磋聊天记录与玩家卡组数量缺少长期清理或数量封顶。 | 限制卡组最多 20 套、切磋聊天保留最近 50 条、邮件保留最近 100 条、`chat/history` 校验好友关系、建房失败即时清理、结算删除房号索引并清理已完成队列票据。 | 已完成并验证 |
| P2-2 | ② PvE AI 与关卡节奏 | `server-battle/internal/sim/engine.go` + `ai_strategy.go` | 阶段性副本事件与 PvP 词缀表现保持一致性校验；AI 提示文本与出牌选择可读性可进一步稳定。 | 为 PvP 补充 `affix_wood_bloom` 灵侍回血与 `affix_fire_forge` 破盾反震闭环，补齐 `copy_last_spell` 斩杀估算。 | 已完成并验证 |

---

## 二、良心商业化与零拒审红线核查

- `server-platform/go/lf_lobby/internal/fairplay/catalog.go` 中商店/外观/直购配置核查目标：`combat_bonus == 0`、`is_gacha == false`、无每日强制打卡/体力卡死/定时上线限制、无强制插屏广告与外部收款码/三方外链充值。
- 本轮新增测试与脚本均严禁引入任何盘符硬编码，仅使用仓内相对路径。

---

## 三、改动落地与实测验证记录

- **卡牌目录与初始套牌重生成**（`python ./tools/generate_card_catalog.py`）：通过，输出 `CATALOG_V2_OK cards=121 lore_filled=121`。
- **Go 单元测试（无缓存 `-count=1`）**：
  - `server-battle`：`ok internal/server 5.363s`、`ok internal/sim 5.641s`（含换牌去重、PvP 首回合双方 1 费公平、嘲讽优先防绕过、多人认输推进、空/重名房号拦截、洗牌均匀性及 40 局 AI 镜像对弈仿真）。
  - `server-platform/go/lf_lobby`：`ok internal/lobby 5.506s`、`ok internal/payment 5.284s`（含 SSRF 回调拦截、非好友聊天记录 403、卡组 20 套上限、渠道回执隔离与并发竞态修复）。
- **全栈 11 阶段真实 E2E**（`python ./tools/e2e_fullstack_test.py`）：通过，输出 `ALL_PASSED`。
- **CDN 分包与首包红线**（`python ./tools/build_cdn_bundles.py`）：通过，`CDN_OK boot=2.567MiB (<4MiB) bundles=6`。
- **Unity 7000 批处理编译与全量自检**（`pwsh -NoProfile -File tools/build_client.ps1 -Target SelfCheck`）：
  - `client/IntegrationReports/unity_batch_verification.json` 全部通过（`ok: true`）：`total_sprites_bound: 435`、`fx_clips_bound: 31`、`hero_anim_clips_bound: 22`、`clip_frames_invalid: 0`、`audio_clips_bound: 12`、`sprite_atlas_v2_ready: true`、`ui_tabs_wired: 5`、`nine_slice_verified: 46/46`、`boards_verified: 6`、`cards_catalog_count: 121`、`cards_lore_verified: 121`、`hand_card_slots_wired: 10`、`platform_adapters_verified: 4`、`fairplay_p2w_guard_blocked: true`、`json_roundtrip_ok: true`、`cdn_boot_bytes: 2691777`（`< 4 MiB`）。
  - 已生成 `client/Assets/Atlases/LingfuUIControls.spriteatlasv2` 并更新 `client/Assets/Resources/LingfuArtRegistry.asset` 与 `client/Assets/Scenes/LingfuMain.unity`。
