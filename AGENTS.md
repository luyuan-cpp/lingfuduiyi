# 《灵符对弈》（LingfuDuiyi） AI 协作与必装游戏开发 Skills 入口

> `CLAUDE.md` 通过 `@AGENTS.md` 单行导入本文件，Codex / Claude Code / Antigravity / Copilot 共同遵守。

- **技术栈**：Unity 客户端 + Go 权威对弈服 + 平台服
- **核心品类**：道家灵符卡牌/战棋策略多人对弈

## 1. 红线与优先级（强制）

1. **优先级**：`本轮用户显式指令 > 本仓规范（README/CLAUDE/AGENTS） > 全局良心商业化与零拒审红线 > 外部 GameDev Skills`。
2. **玩家体验四条硬红线（反「像上班」/ 零 P2W / 不肝 / 零拒审）**：
   - **不像上班**：严禁每日签到、定点领体力、强制日清一条龙、滚服战力榜逼氪。
   - **不氪（0 P2W）**：严禁卖数值（商城/外观硬锁 `combat_bonus == 0`）、严禁概率抽卡赌数值；国内无版号小游戏通过 `LF_CHINA_NO_ISBN_HIDE_IAP=true` 物理隐藏实付内购与激励视频。
   - **不肝（随时玩、随时停）**：单局节奏紧凑可控（3–7 分钟，3 分钟同步极速可选），无体力卡死，支持单人秒开、暂存续局、好友随时开黑与 4 周灵玉蓄水池回归不掉队。
   - **良心高转化变现**：PC/主机低价买断 + 房主全队共享 DLC；小游戏仅周限额自愿激励视频 + 永久免广卡；纯外观 0 数值陪伴宠物/皮肤/演出 + 1 局免费试穿 + Steam 式 8.5 折缺口补齐 + 好友赠礼（带 HMAC 退款位图回收）+ 4 卷永不过期游历书架。
3. **版本安全与防掉盘铁律**：动手前先看 `git status -sb`，严禁覆盖或回退既有未提交改动；每完成一个独立功能、修复、图片/UI 产出或文档更新并验证通过后，立即按「子模块（`art` / `client` / `server-battle` / `server-platform`）→ 主控仓指针」顺序执行 `git add`、`git commit` 与 `git push`，禁止 `force push` 与破坏性 `reset --hard`；仓库文档与脚本一律使用相对路径或 `~/.agents/...`，严禁明文 Key 与写死本机盘符。

## 1.5 原版对齐、「凭什么玩我们」独创特色、45 秒零说教引导与一端三风格架构（强制）

1. **原版/品类 100% 对齐 + 「凭什么玩我们」独创杀手锏**：
   - 先 100% 完整对齐经典策略卡牌/战棋核心循环（法力曲线、随从/法术/法器、嘲讽/疾风、化劲破绽、独立的十层五行幻境牌库构筑挑战、现开三选一、异步真人镜像、1v2 斗地主、2v2 双排、3 分钟同步极速立誓倍筹、6 位码残局工坊），在此基础上重点打磨竞品没有的三大独创卖点：
     - **① 五行联机合体绝招（`wuxing_combo`）**：1–5 人共斗（及单人局由免费默认招财金蟾桌宠协同）触发五行相生连携时，一键引爆全屏「五行合体终结技」与全队共享庆典高光演出；
     - **② 活人感双脑 PVE + 6 位码整活规则工坊**：快脑 Utility AI + 慢脑多源免费大模型免重启热换路由器（`server-battle/config/free_llm_providers.json`，`/v1/models` 自动追新免费模型 + 18s TTL/战局突变拦截器）+ 玩家自创 6 位码 PVE 模板；
     - **③ 零门槛 3 分钟极速立誓 + 结算 6 位「同局挑衅码」**：每局结算自动生成 6 位同配置/同种子挑衅码，发群/发评论区一键复刻对决。
2. **45 秒零说教非阻断互动新手引导**：
   - 严禁灰屏锁死与大段弹窗说教；首局实战中通过**非阻断浮层气泡 + 目标高亮箭头** 45 秒内自然走完 4 步（① 点击灵符出牌 → ② 化劲守势触发破绽 → ③ 英雄技能/五行合体爆发 → ④ 结束回合与休闲变体入口），全程右上角常驻 **「老玩家跳过引导」**，完成后持久化 `PlayerPrefs`/云存档永不重复打扰，并支持设置按钮随时重温。
3. **一端三风格架构（UI + 角色 + 地图三版本可切换 + 横/竖屏两套独立 UI + 每 UI 独立锚点契约 + 构建标志物理裁剪）**：
   - **玩法、数值、碰撞/棋盘规则与联机协议 100% 共用**，三套独立视觉风格归档于 `art/themes/<dao_q|coc_cartoon|native>/{ui/landscape, ui/portrait, characters, boards}/`，统一由 **`config/theme_delivery.json`** 驱动出包与切换（不再把三套全塞进同一本地包）：出包时按配置的 `primary_theme`/`builtin_themes`（或 `-GameTheme dao_q|coc_cartoon|native|all` + `-Orientation landscape|portrait|both`）仅将优先版本物理内置进本地包（首包严格 ≤ 4 MiB），同时由 `tools/build_cdn_bundles.py` 从 `art/` 为三套风格各自生成独立横/竖屏远端 zip 源包并写入 `StreamingAssets/theme_delivery.json`（含专属 `source_url`/CDN 地址、字节数与 SHA-256）；玩家运行时切到非内置版本时，由 `LingfuRemoteAssetLoader.EnsureThemeDownloaded` 按配置从对应源拉取、校验 SHA-256、解压缓存并热注入 `LingfuThemeResolver` 实现无缝切换：
     - **`dao_q`**：道家 Q 版新春国风（朱砂/鎏金/青玉/宣纸/飞檐灯笼）；
     - **`coc_cartoon`**：欧美明亮卡通奇幻风（高饱和日景、粗轮廓 Q 比例、暖木石砖草地与立体圆角按钮，100% 原创无侵权）；
     - **`native`**：青瓷星澜轻奢仙侠风（冰裂青瓷/琉璃月白/星砂鎏金/悬空星坛，与 `dao_q` 暖金节庆风形成鲜明视觉反差）。
   - **无原画/无预览图必须先重做定稿再往下做（硬前置门禁）**：凡原本没有角色/场景原画或没有完整 UI 预览图（或画质平淡/走样）的模块，严禁无图盲拼，必须先用本地已登录 Codex（`gpt-image-2.6-sunburst` + `max`）补齐/重做完整原画与 **横屏版 (`1920×1080` / 浮窗 `1680×944`) + 竖屏版 (`1080×1920` / 浮窗 `960×1568`) 两套独立 UI 预览母图**并目检定稿，后续全部切图、骨骼、图集与装配一律严格沿该定稿基准推进。
   - **横/竖屏 UI 严格分开制作 + 每 UI 独立锚点契约（Per-UI Anchor Contract）**：严禁横屏硬缩充当竖屏；两套布局各自输出 `layout.landscape.json` / `layout.portrait.json` 与独立 `CanvasScaler`（`scale=1.000`），并共用同一风格的 `SpriteAtlas V2` 图标图集（零重复占包体）；每个 UI 根节点与子控件必须各自显式声明 `anchorMin`、`anchorMax`、`pivot` 与 `safeAreaZone`（全屏遮罩 `StretchFull (0,0)-(1,1)`、顶栏 `TopCenter`/`TopStretch` 避让刘海与小游戏胶囊、角落控件 `TopLeft`/`TopRight`、底栏/手牌槽 `BottomCenter`/`BottomStretch` 避让 HomeBar、浮窗 `MiddleCenter` 内部按相对左上 `(0,1)` 整像素落位），确保 16:9 / 16:10 / 21:9 与 9:16 / 9:19.5 / 折叠屏均不偏位、不裁边、不重叠。
   - **2D/2.5D 角色与 3D 策略**：2D/2.5D 角色优先 2D 骨骼动画（Spine 2D / Unity 2D Animation `SpriteSkin` 分部件换装）与精确脚底锚点图集；若未来扩展 3D 模型优先检测本机 Tripo，能换材质贴图复用原骨骼动画的直接换贴图，结构/UV 不兼容则保持原样不强行硬换。
   - **同源拆件 + Unity `SpriteAtlas V2` 图集 Icon 模式**：按 `xuanming-ui-1to1-fidelity` 同源拆件（`staticMaxDiff == 0`）并合入独立 **Unity `SpriteAtlas V2` 图集 Icon 模式**（`Padding >= 4px`、`Allow Rotation = Off`、`Tight Packing = Off`、关 Mipmap、运行时统一经 `SpriteAtlas.GetSprite(key)` 读取，大底壳与高频小图标图集分层不挤爆 2048）。

## 2. 本项目 5 维度优化优先调用的 GameDev Skills

> 所有 38 仓游戏开发 Skills 已统一安装到 **Codex (`~/.codex/skills`)、Claude Code (`~/.claude/skills`)、Antigravity (`~/.gemini/config/skills`)、Copilot (`~/.copilot/skills`) 与 `~/.agents/skills`**；全量仓库缓存位于 `~/.agents/gamedev-skills-repos/`，跨仓检索优先调用总路由 **`gamedev-skills-hub`**。

| 优化维度 | 本项目优先调用 Skills | 核查重点 |
|---|---|---|
| **① 代码、联机与客户端性能** | `claude-code-game-studios`、`unity-csharp-scripting`、`unity-build-pipeline`、`optimize-web`、`multiplayer-networking`、`game-arch-patterns`、`game-perf-patterns`、`gamedev-security-audit`、`gamedev-perf-profile`、`gamedev-soak-test` | GC 热路径、合批/图集、WebGL/IL2CPP 裁剪、服务端输入校验与限体、断线重连与压测/Soak |
| **② 策划文档与数值平衡** | `gamedev-balance-check`、`card-game`、`ai-behavior-trees-utility-ai`、`game-ai`、`level-design`、`gamedev-launch-checklist` | 数值成长曲线、产出/消耗闭环、防退化策略、类人 PvE AI 节奏、反上班合规与上线清单 |
| **③ UI / UX 与字体排版** | `game-ui-workflow`（全套 8 件）、`game-ui-ux`、`ui-ux-pro-max`、`create-ui`、`optimize-text-mesh-pro` | 安全区/小游戏胶囊避让、事件驱动 HUD、手柄/键鼠焦点导航、TMP 字体回退与 1:1 视觉还原 |
| **④ 角色、骨骼动画与特效** | `sprite-gen`、`spine-animation-ai`、`unity-animation`、`sprite-editor`、`manage-sprite-atlas`、`pixelfx`、`create-vfx-effects`、`create-game-assets` | 角色骨骼/状态机过渡、SpriteAtlas V2 合批、受击闪白与命中粒子特效、像素/道家 Q 版画风统一 |
| **⑤ 场景、手感、相机与音频** | `game-feel`、`camera-systems`、`shader-programming`、`audio-design`、`optimize-audio`、`route-audio-to-mixer-groups`、`craft-game-floors`、`input-systems` | 帧率无关指数相机跟随、`trauma^2` 震屏与顿帧、移动端 Shader 精度、AudioMixer 总线与分贝音量滑块 |

## 2.5 成品标杆四大品质门禁（强制，2026-12-10 负责人定）

> **当前定位**：本项目**核心代码逻辑均已实现**，现阶段唯一目标是从“60 分功能 Demo”打磨至**「90 分成品游戏标杆」**。严禁把 38 仓 Skills 仅当“顺手参考”，必须将其作为**强制质量门禁**——没有实机截屏对照、视觉评分卡或 Python 万局仿真数据，一律不得宣称品质过关。

| 品质板块 | 强制绑定 Skills | 核心落地动作（告别程序美术与拍脑袋调表） | 必交过关证据 |
|---|---|---|---|
| **① UI 品质** | `xuanming-ui-1to1-fidelity`、`manage-sprite-atlas`、`game-ui-workflow`、`game-ui-ux`、`optimize-text-mesh-pro` | 停掉“代码硬拼面板”：无原画/预览图先用本地 Codex `gpt-image-2.6-sunburst (max)` 重做定稿横屏 (`1920×1080`/`1680×944`) 与竖屏 (`1080×1920`/`960×1568`) 两套独立商业母图 → 同源拆件（`staticMaxDiff == 0`）、含每 UI 独立锚点的 `layout.landscape.json`/`layout.portrait.json`、9-slice、**分风格 `SpriteAtlas V2` 图集 Icon 模式** → 客户端 `scale=1.000` 1:1 落地 | 实机横屏 1920×1080 与竖屏 1080×1920 双朝向离屏截屏与基准母图并排对照 + 每 UI 锚点/`SpriteAtlas V2` 核验 + 安全区/胶囊避让全绿 |
| **② 场景品质** | `dream-loop`、`craft-game-floors`、`shader-programming`、`camera-systems` | 截取现有实机画面生成同构图成品目标图（`.dream-loop/target.png`）→ 强制**三层明度/饱和度分离**（地面远景低饱和，角色/弹幕高对比+脚底投影+边缘光）→ 补环境粒子/水波 Shader + 指数平滑相机 + 色彩分级/暗角 | 优化前后实机截屏对比 + `visual-scorecard` 逐项评分记录 |
| **③ 角色动作与手感** | `spine-animation-ai`/`sprite-gen`、`unity-animation`、`game-feel`、`create-vfx-effects`/`pixelfx`、`audio-design`、`route-audio-to-mixer-groups` | 动作补齐 **4 段节奏**（前摇 → 挤压拉伸爆发帧 → 30–60ms 命中定帧 → 收招缓冲）+ **受击三连击**（0.08s 白闪 Shader + 击退 + 命中粒子 + `trauma^2` 微震 + 弹跳跳字）+ **音效绑定**（3–5% 随机音高、`AudioMixer` 分贝总线与爆发 Ducking） | 关键动作/受击反馈实测分帧截屏或录屏 + `AudioMixer` 总线核验 |
| **④ 策划与数值品质** | `gamedev-balance-check` + 品类 Skill（`roguelike`/`card-game`/`tower-defense`/`rpg`）+ `level-design` | 先定硬体验指标（TTK、单局时长、1/3/5 分钟爽点节奏、主流流派胜率差 ≤ 8%）→ **强制写 Python 蒙特卡洛仿真跑 5,000–10,000 局**抓出退化策略与刮痧/暴毙断点 → 严守反「像上班」与零 P2W 红线 | 可复现 Python 仿真脚本 + 通关率/流派/经济曲线报告落盘 `docs/` |

**单项目 4 步推进闭环**：① 截实机 3 屏定视觉契约与 `target.png` 靶图 → ② 跑 Python 万局仿真调表并补齐动作 4 段手感与 `AudioMixer` → ③ 按靶图 1:1 换装成品 UI 与三层明暗场景 → ④ 真实编译/冒烟/截屏过关并沉淀复用。

<!-- image-gen-2tier-policy:start -->
## 2.6 模型分工与本地 Codex 2D 生图 / Tripo 3D 规范（换任意电脑可用，强制）

- **分工**：架构、协议、代码、资源接线、编译与测试由 Gemini 完成；**原 OpenAI API Key 已删除，不再依赖明文或外部 OpenAI API Key**；全部 2D UI/角色/地图生图统一调用本机已登录的 **Codex CLI（`codex exec --enable image_generation`，锁定 `gpt-image-2.6-sunburst` + `max` 最高规格）**，通过随仓 `./tools/Invoke-ImageApi.ps1 -ForceCodexFallback` 或 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1 -ForceCodexFallback` 执行（支持 Windows / macOS / Linux，零明文 Key 进仓）。
- **换电脑无缝恢复**：在新电脑仅需执行一次 `codex login` 登录本地 Codex 账号，即可无缝继续 2D 最高画质生图；若需 3D 模型则优先检测并调用本机已安装的 **Tripo**（如有）。
- **最终兜底**：仅当本机 `codex` 未安装/未登录或调用失败时停止生图，直接输出纯功能中文需求正文手动交接 Codex（Codex 仅作图切图，不碰代码与协议）；严禁静默降档画质或用其他低档生图冒充。
- **每次作图必须诚实汇报四项来源**：① 实际生成通道（`本地已登录 Codex 账号 · local_codex_cli`）；② 实际调用模型与画质（`gpt-image-2.6-sunburst` / `max`，若工具未回传核验字段须如实标注）；③ 实际传入参考图路径；④ 成图与 `.generation.json` 回执路径。
<!-- image-gen-2tier-policy:end -->

## 3. 必装游戏开发专项 Skills 清单（38 仓全量，来源于 `luyuan-cpp/gamedev-agent-skills-list`）

- **来源仓库**：`https://github.com/luyuan-cpp/gamedev-agent-skills-list`
- **换电脑一键装齐**（在主控工作区根目录运行，自动克隆全部 38 仓到 `~/.agents/gamedev-skills-repos/` 并同步 96 项核心直装 + `gamedev-skills-hub` 到 Codex / Claude Code / Antigravity / Copilot）：
  ```powershell
  pwsh -NoProfile -File scripts/install-gamedev-skills.ps1
  ```

### 全部 38 个必装游戏开发仓库明细

| 分类 | 仓库 | 核心覆盖 |
|---|---|---|
| **一站式全流程 (5)** | `Donchitos/Claude-Code-Game-Studios` | 49 岗位 Agent + 78 工作流 Skill + 14 条分目录规则（Gameplay/Networking/UI/AI/Shader） |
| | `gamedev-skills/awesome-gamedev-agent-skills` | 79 细分 Skill + 智能路由（12 引擎 + 手感/UI/音频/相机/Shader/AI/类型模板） |
| | `htdt/godogen` | `engine-guide` + `asset-gen`（2D/3D/音频资产生成） |
| | `nexu-io/opengame` | 跨 20+ Agent 游戏模板与 3C/动画/美术 Skill |
| | `OpenDCAI/GameFactory-3A` | 3A 角色/场景/绑定/动作/VFX 全链路 QA 与生成 |
| **游戏 UI 专项 (5)** | `majidmanzarpour/threejs-game-skills` | 10 个 Three.js 游戏 UI/画面/VFX/移动端适配/QA Skill |
| | `guiguiyan930-source/game-ui-design-workflow` | 8 个中文游戏 UI 垂直工作流 Skill（PRD→规范→页生成→组件拆解→切图图集） |
| | `zimo-xiao-zheng/godot-ui-integration` | 设计稿转 Godot UI 与运行时视觉一致性比对 |
| | `winyunq/UnrealMotionGraphicsMCP` | UE5 UMG 界面与 HLSL 材质 MCP + Skill |
| | `nextlevelbuilder/ui-ux-pro-max-skill` | 通用 UI/UX 配色、排版层级与设计系统补强 |
| **场景与 3D 资产 (6)** | `arjun988/blender-skills` | 94 个 Blender 专家 Skill + `blender-director` |
| | `EL4CTEO/blender-skills` | 28 个 CI 验证 Blender 5.3 生产级 Skill |
| | `scenario-labs/skills` | 风格统一贴图/场景道具/音频/3D 资产与 DCC 管线 |
| | `achimala/dream-loop` | Blender + 生图 + Critic 多轮自检 3D 场景 |
| | `sixtysevenlf/dsh-blender-plugin` | GUI Blender 建模与事务回滚配方库 |
| | `viettranx/3dviz-pro-max` | 交互式 Three.js / Blender 3D 场景构建 |
| **角色/动画/特效 (7)** | `patch-gg/pixelfx` | 244 个代码驱动像素风游戏特效与编写 Skill |
| | `aldegad/sprite-gen` | 2D 角色精灵表与动画图集（分状态行/去底/切帧） |
| | `xikhar/pixelcore` | 分层动态光照像素风角色/动画/场景/UI |
| | `danielwh2/sprite-stacking` | 四视图像素角色转可旋转伪 3D 堆叠精灵 |
| | `GenielabsOpenSource/spine-animation-ai` | Spine 2D 角色骨骼自动绑定与动作生成 |
| | `with-pebbly/aseprite-ai-artist` | 直连 Aseprite 绘制像素角色与帧动画 |
| | `majidmanzarpour/blender-game-skills` | 概念图转可绑定 3D 游戏角色 |
| **客户端 & 引擎直连 (9)** | `IvanMurzak/Unity-MCP` | Unity Editor 直连 MCP + CLI + PlayMode 闭环测试 |
| | `Besty0728/Unity-Skills` | Unity 自动化 Skill 套件（权限分级/`dryRun`/失败回滚） |
| | `Unity-Technologies/skills` | **Unity 官方** 37 个生产级 Skill（WebGL 优化/SpriteAtlas/TMP/音频/UI/QA） |
| | `Unity-Technologies/unity-agent-plugin` | **Unity 官方** Agent 插件索引（`using-unity`） |
| | `EpicGames/unreal-engine-skills-for-claude-code-plugin` | **Epic 官方** UE5 MCP 与工具集 Skill |
| | `quodsoler/unreal-engine-skills` | 31 个 UE5 C++ 专项 Skill（GAS/Replication/多线程/UMG） |
| | `thedivergentai/Game-Dev-Agentic-Skills` | 184 个 Godot 4.7+ 与 Bevy ECS 玩法蓝图 Skill |
| | `jame581/GodotPrompter` | 70 个 Godot 4.x 架构与编码规范 Skill |
| | `op7418/guizang-game-skill` | 中文 3D 浏览器动作游戏端到端 Skill |
| **服务器与多人联机 (6)** | `FlameskyDexive/Legends-Of-Heroes` | ET 10（.NET 10 + Unity）双端实战与 YAML/AI Bridge Skill |
| | `ShrugYu/game-client-to-server-reverse` | 从 Unity/UE/Cocos 客户端反推协议并生成服务端 |
| | `HermeticOrmus/claude-code-game-development` | 跨引擎多人网络/游戏架构/性能/AI/特效插件 Skill |
| | `colyseus/skill` | Colyseus v0.18 房间制多人后端官方 Skill |
| | `sickn33/antigravity-awesome-skills` | 通用后端/工程超大索引（落盘 `CATALOG.md` 按需检索，**禁整仓盲装**） |
| | `alirezarezvani/claude-skills` | 工程与后端架构技能库（落盘 `engineering/` 按需检索） |

### 三端直装 96 项核心 GameDev Skills 汇总

- **聚合总路由与工作室规则（4）**：`gamedev-skills-hub`（38 仓总索引）、`claude-code-game-studios`（14 规则 + 49 岗位 + 78 技能）、`gamedev-router`、`unity-mcp`
- **跨引擎核心学科与玩法类型（19）**：`ai-behavior-trees-utility-ai`、`audio-design`、`camera-systems`、`create-game-assets`、`game-ai`、`game-feel`、`game-ui-ux`、`input-systems`、`level-design`、`physics-tuning`、`procedural-gen`、`save-systems`、`shader-programming`、`steam-publish`、`roguelike`、`card-game`、`tower-defense`、`rpg`、`create-vfx-effects`
- **Unity 官方与高星实战（24）**：`unity-animation`、`unity-build-pipeline`、`unity-csharp-scripting`、`unity-input-system`、`unity-navmesh`、`unity-physics`、`unity-scriptableobjects`、`unity-tilemap-2d`、`optimize-web`、`manage-sprite-atlas`、`optimize-text-mesh-pro`、`optimize-audio`、`route-audio-to-mixer-groups`、`craft-game-floors`、`create-ui`、`project-auditor-fixes`、`configure-2d-pixel-perfect`、`sprite-editor`、`implement-in-app-purchases`、`instrument-game-telemetry`、`build-multiplayer-game`、`using-unity`、`unity-skills`、`unity-yaml-editing`
- **Unreal Engine 5（14）**：`unreal-mcp`、`unreal-skill`、`ue-networking-replication`、`ue-gameplay-abilities`、`ue-actor-component-architecture`、`ue-async-threading`、`ue-ui-umg-slate`、`umg-mcp-authoring`、`umg-material-mcp`、`unreal-behavior-trees`、`unreal-cpp-gameplay`、`unreal-enhanced-input`、`unreal-niagara`、`unreal-packaging`
- **游戏 UI / 美术 / 动画 / 特效 / Web（25）**：`game-ui-workflow`、`game-ui-product-design`、`game-ui-specification`、`game-ui-page-generator`、`game-ui-extension`、`game-ui-component-breakdown`、`game-ui-sprite-sheet-splitter`、`game-ui-asset-pipeline`、`ui-ux-pro-max`、`godot-ui-integration`、`asset-gen`、`engine-guide`、`pixelfx`、`sprite-gen`、`pixelcore`、`sprite-stacking`、`spine-animation-ai`、`blender-image-to-3d`、`dream-loop`、`blender-modeling`、`3dviz-pro-max`、`guizang-game-skill`、`threejs-game-director`、`threejs-aaa-vfx-builder`、`threejs-qa-release`
- **多人联机与工作室质量门禁（10）**：`multiplayer-networking`、`game-arch-patterns`、`game-perf-patterns`、`game-client-to-server-reverse`、`colyseus-multiplayer`、`gamedev-balance-check`、`gamedev-perf-profile`、`gamedev-security-audit`、`gamedev-soak-test`、`gamedev-launch-checklist`
