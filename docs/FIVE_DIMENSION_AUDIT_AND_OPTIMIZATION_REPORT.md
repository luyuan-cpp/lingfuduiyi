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
| P0-1 | ④ 动画/客户端 | `client/Assets/Editor/LingfuArtAssetPostprocessor.cs` + `client/Assets/Editor/LingfuSceneBuilder.cs` + `client/Assets/Resources/LingfuArtRegistry.asset` | `LingfuArtAssetPostprocessor` 将 `animations/` PNG 从 `1536x1536` / `1536x1026` 压至 `maxTextureSize = 1024`，但 `BakeHeroAnimClips` 直接使用相对原图的 `runtimeScaleFromMaster` 计算 UV，导致部分帧越界后回退为未缩放 `1344x1344`（超出 `1024x684` 贴图），且最新生成的 `LingfuArtRegistry.asset` 仅绑定 19/22 段剪辑，`unity_batch_verification.json` 当前为 `ok: false`。 | 保留 `animations/` 合理尺寸上限并由 JSON 帧包围盒动态推导实际贴图缩放比例，补齐全部 22/22 段英雄动作烘焙（含 `hero-01/front3q/attack`、`hero-01/portrait/attack` 与 `hurt`），在 `RunSelfChecks` 增加每帧像素矩形边界校验与 `hero_anim_clips_bound >= 22` 断言。 | 待修复并验证 |
| P0-2 | ① 对弈规则 | `server-battle/internal/sim/engine.go` | PvP 首回合开局时所有玩家统一初始化 `MaxMana = 1, Mana = 1`，随后切换到 P2 时 `advanceSeatTurnLocked` 再次 `MaxMana++`，导致 P2 从第 1 回合起永久比 P1 多 1 点法力上限（叠加后手 `4` 牌 + 抽 1 牌 + `借气符` 形成极端后手碾压）。 | PvP 模式（`r.Boss == nil`）下为 `idx > 0` 的后手玩家开局初始化 `MaxMana = 0, Mana = 0`（等待轮到自己回合时自增至 1），并核查 PvP 先手第 1 回合抽牌与词缀对齐；补单元测试覆盖。 | 待修复并验证 |
| P0-3 | ① 对弈安全 | `server-battle/internal/sim/engine.go` | `mulligan` 未对 `ReplaceIndices` 去重，同一索引重复提交可被连续替换并循环洗入/抽出多张牌；`coop_raid` / 多人 `arena_table` 认输未推进回合，可能导致对局永久卡死（Soft-lock）；`dealDamageToTargetLocked` 中 `bm.Def.Taunt \|\| bm.InstanceID == targetID` 的遍历顺序允许绕过讽刺护卫直击后排或主将。 | 换牌索引严格去重；认输后根据合作/乱斗状态检查并推进回合；嘲讽存在时强制只能命中嘲讽目标（未指定嘲讽则落到首个嘲讽目标），杜绝绕过护卫。 | 待修复并验证 |
| P0-4 | ① 平台安全/并发 | `server-platform/go/lf_lobby/internal/lobby/service.go` + `expansion_handlers.go` + `meta_handlers.go` | 1) `settle_callback_url` 允许客户端传入任意 URL，存在 SSRF 与 HMAC 签名 Oracle 风险；2) HTTP JSON 解码缺少 `io.LimitReader`，易受超大请求体内存耗尽攻击；3) `handleSaveDeck` / `handleSaveLoadout` 在 `s.mu.Unlock()` 后读取 `p.ActiveDeckID` / `p.ActiveLoadoutSlot` 存在竞态；4) 购买接口对 `cashAmountCents <= 0` 与跨渠道 `ReceiptID` 键隔离不够严格。 | 校验 `settle_callback_url` 仅允许空值（回落同源）或本机/同 Host 的 `/api/v1/match/settle`；增加有上限的 `decodeJSON` 解码辅助与集合上限；锁定范围内快照玩家激活槽位；校验现金价 `> 0` 并用 `provider\|receiptID` 隔离回执。 | 待修复并验证 |

---

### P1（重大体验短板 / 数值失衡 / WebGL 合批与架构缺陷）

| 编号 | 维度 | 位置 | 问题描述 | 修复方案 | 状态 |
|---|---|---|---|---|---|
| P1-1 | ② 卡牌策划/平衡 | `tools/generate_card_catalog.py` + `server-battle/internal/sim/cards_data.go` + `server-platform/go/lf_lobby/internal/fairplay/cards_data.go` | 1) 三派系 `build_starter_decks` 清一色生成 30 张灵侍、0 法术、0 法器，与新手关卡引导及 `stance_shift` 机制脱节；2) 部分中立法器存在“5 费 2/2、6 费 2/3 被 4 费 4/3 严格完爆”的费用倒挂；部分高费过牌/群伤性价比偏低；3) 词缀 `affix_fire_forge` 破盾反震与 PvP `affix_wood_bloom` / `affix_metal_sharp` 未全分支闭合。 | 重构初始套牌构筑为均衡比例（灵侍 + 派系核心法术含破盾/回响/身法 + 2 法器）；修正中立法器身材随费用单调递增及高费法术数值曲线；补齐词缀触发路径并重新生成双端目录与 1,000 局模拟回归检验。 | 待修复并验证 |
| P1-2 | ① WebGL 合批与画质 | `client/ProjectSettings/EditorSettings.asset` + `QualitySettings.asset` + `Assets/Editor/LingfuArtAssetPostprocessor.cs` + `Assets/Editor/LingfuBuildPipeline.cs` | 1) `EditorSettings.asset` 当前 `m_SpritePackerMode` 为关闭状态，未启用 `SpriteAtlasV2` UI 合批；2) `QualitySettings.asset` 将 WebGL 默认画质设为 `3 (High)`，加重低端小游戏机型负担；3) 音频导入缺少压缩/单声道优化。 | 开启 `m_SpritePackerMode: 2` 并打包 UI 控件 `SpriteAtlasV2`（严格独立于 CDN 卡牌图集，确保首包保持 `< 4 MiB`）；WebGL 默认质量调为 `1 (Low)`；补齐音频导入策略（BGM Vorbis / SFX ADPCM + mono）；设置 WebGL Managed Stripping Medium。 | 待修复并验证 |
| P1-3 | ① Battle Server 健壮性 | `server-battle/internal/server/http_ws.go` + `ws.go` + `sim/engine.go` + `ai_strategy.go` | `BattleRoom` 未持久化局内洗牌 `Seed`；创建房间未校验空 `RoomID` 与重名覆盖；WS 读取缺少截止超时与较紧的服务器端单帧上限；残留在局中的僵尸 Socket 会阻止房间被闲置回收；AI 斩杀评估遗漏 `copy_last_spell`。 | 保存 `Seed` 方便复盘定位；拒绝空或冲突的 `RoomID`；设置 120s WS 读超时与 256 KiB 服务端帧上限；闲置超时房间强制清理；完善 AI `copy_last_spell` 斩杀判定。 | 待修复并验证 |
| P1-4 | ③ UI/UX 与小游戏适配 | `client/Assets/Editor/LingfuSceneBuilder.cs` + `LingfuGameApp.cs` + `LingfuUiFocusNavigator.cs` + `LingfuPlatformBridge.jslib` | 1) `LoadLocalCardCatalog` 仅支持本地路径 `File.ReadAllText`，WebGL 下无法直接加载 `StreamingAssets`；2) 手牌区仅固定 4 个槽位（上限为 10 张）；3) `TabBtn_4` 与静音按钮紧贴右上角 `x=0.89~0.98`，小游戏端会被微信/抖音胶囊按钮遮挡；4) 部分正文 `fontSize` 为 `16-17` 偏小且缺乏对比度描边；5) `LingfuUiFocusNavigator` 切换页签时未跳过隐藏控件。 | 增加 WebGL `UnityWebRequest` 协程加载目录；手牌区扩展为支持最多 10 张的扇形弧度动态排布、可施放高亮与焦距浮起；小游戏平台自动让出右上角胶囊避让区；UI 正文提升至 `>= 20` 号并加 `Shadow`；焦点导航跳过失活/不可交互节点并在切页后自动聚焦首个可用控件。 | 待修复并验证 |
| P1-5 | ⑤ 动画/手感/Shader/音频 | `LingfuGameApp.cs` + `LingfuAudioManager.cs` + 新建 `LingfuGameFeelController.cs` & `LingfuDaoistSprite.shader` | 1) AI 出牌节奏使用受 `timeScale` 影响的 `WaitForSeconds`；2) 在线对战未持续驱动 `heroAnimator` 播放 `cast` / `attack` / `hurt` / `victory` / `defeat` 并在单次播放后恢复 `idle`；3) 缺统一低耗道家闪白/流光自定义 Shader、受击 `trauma^2` 震屏与飞符抛射反馈、`reduceMotion` 开关；4) `AudioManager` 缺少感知分贝曲线、并发 SFX 池（含微调音高/音量防连击机械感）与结算音效压低背景乐（Ducking）。 | 改用 `WaitForSecondsRealtime`；绑定联网与人机全流程英雄动作触发及自动回正；增加移动端安全 Built-in Shader 与可关闭震动的手感控制器；升级音频管理器支持平方分贝曲线、6 声道池化限流与非破坏性 Ducking。 | 待修复并验证 |

---

### P2（体验微调 / 运维容量治理）

| 编号 | 维度 | 位置 | 问题描述 | 修复方案 | 状态 |
|---|---|---|---|---|---|
| P2-1 | ① 平台内存边界 | `server-platform/go/lf_lobby/internal/lobby/service.go` + `meta_handlers.go` | 已结算房间、已完成匹配票据、好友切磋聊天记录与玩家卡组数量缺少长期清理或数量封顶。 | 限制卡组最多 20 套、切磋聊天保留最近 50 条并校验好友关系、房间创建失败即时回滚清理、定期清理已结算房间与过期匹配票据。 | 待修复并验证 |
| P2-2 | ② PvE AI 与关卡节奏 | `server-battle/internal/sim/engine.go` + `ai_strategy.go` | 阶段性副本事件与 PvP 词缀表现保持一致性校验；AI 提示文本与出牌选择可读性可进一步稳定。 | 为 PvP 补充 `affix_wood_bloom` 与 `affix_metal_sharp` 处理，强化 AI 破盾/复制优先级单元测试。 | 待修复并验证 |

---

## 二、良心商业化与零拒审红线核查

- `server-platform/go/lf_lobby/internal/fairplay/catalog.go` 中商店/外观/直购配置核查目标：`combat_bonus == 0`、`is_gacha == false`、无每日强制打卡/体力卡死/定时上线限制、无强制插屏广告与外部收款码/三方外链充值。
- 本轮新增测试与脚本均严禁引入任何盘符硬编码，仅使用仓内相对路径。

---

## 三、改动落地与实测验证记录（待后续步骤完成并如实回填）

- Go 单元测试（`server-battle`、`server-platform/go/lf_lobby`）：待执行。
- 卡牌目录生成与全量 E2E 校验（`tools/generate_card_catalog.py`、`tools/e2e_fullstack_test.py`）：待执行。
- CDN 资源包体预算（`tools/build_cdn_bundles.py`）：待执行。
- Unity 7000 批处理自检与构建（`tools/build_client.ps1 -Target SelfCheck`）：待执行。
