# 《灵符对弈》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 更新时间：2026-12-08 · 所有仓库统一归属美术对应账号 **`luyuan-cpp`**。

## 1. 仓库矩阵与远端核验 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 当前核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/lingfuduiyi` | Public | `main` | 随本次主控仓提交更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/lingfuduiyi-art` | **Private** | `main` | `ce605b92990513202ceb10ca2727763d62427b66` |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/lingfuduiyi-client` | Public | `main` | `c80faf9175128e5a96ac66d660ce17d82f6e51b9` |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/lingfuduiyi-server-platform` | Public | `main` | `e9879a788b13e8b0f96202378cb74520abb822d3` |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/lingfuduiyi-server-battle` | Public | `main` | `a9c77126e01fc0c03081b3e3e111958d86191330` |

- **美术源私库进展**：`art/` 当前已同步 `luyuan-cpp/lingfu-duiyi-art-backup@bbcf454d`（静态 772/772 全通过）；另实查上游美术备份已推进至 `d6d2d80f`（累计 **313/456** 套角色动作封包通过，剩余 143 套动作待 Codex 侧收尾后统一增量合入 `art/`）。
- **平台服上游基线**：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `921f7e89ce37e5382bf6974b1b87fd76a054f088`（零修改任何上游文件）。

## 2. 已完成并实机验证的功能项

- [x] **Git LFS 瘦身与无损/高清核验**：`art/` 纳入全部 772 项静态验收成果（6 套棋盘 24 正式图层、6 幅场景+9 教学节点物件、121 张 HD 卡图与 39 张卡框/卡背/肖像、3 英雄与 6 首领肖像/技能图、81 项春节 UI 控件及 46 项精确九宫格边距、30 套透明 FX 图集、4 牌包、Clean Logo、开源中文字体及 3 英雄核心动作图集）；较 6,249.77 MiB 原始 `delivery/` 瘦身 **96.98%** 至 **188.57 MiB**（563 项正式运行文件，398 项核心 PNG 保持 SHA-256 零失真，513/513 Git LFS 对象 100% 推上远端，`git lfs status` 零残留）。
- [x] **小游戏 `< 4 MiB` 首包与远端 CDN 分包**：`tools/sync_art_to_unity.py` 精选同步 452 项运行美术（124.86 MiB，自动生成 46 项九宫格配置）；`tools/build_cdn_bundles.py` 生成 **2.567 MiB**（2,691,777 B < 4 MiB 硬红线）首包与 5 个 CDN 分包清单 `client/Assets/StreamingAssets/cdn_manifest.json`。
- [x] **平台服上游零侵入隔离（`server-platform/go/lf_lobby/`）**：零第三方依赖、零修改上游文件；内置 `fairplay.Validate()` 启动红线硬校验、全局 CORS 预检放行、Unity `JsonUtility` 扁平数组协议、121 张卡牌目录与 30 张牌组严格校验/粉尘合成、多端登录、版本化云存档（409 冲突保护）、按端分层良心商城（`receipt_id` 幂等、Steam 式 8.5 折系列补齐与防多扣校验、好友赠礼、房主共享 DLC）、永久免广告卡自动跳过、多卷永不过期游历通行证、4 周滚存灵玉蓄水池、5 周五行轮换与 10 季免费溢出徽章追忆、1–5 人弹性房号开黑与 2–4 人不可拆整队弹性补位匹配、全队春节视觉共鸣、HMAC-SHA256 建房/重连票据与 `room_id` 幂等结算、原子持久化（`LF_STATE_FILE` fsync+rename）与 `LF_ENV=production` 强密钥拦截；`go test -v ./...` 全绿。
- [x] **独立 Go 1–5 人弹性多人实时卡牌战斗服（`server-battle/`）**：零第三方依赖、内置 RFC 6455 WebSocket + CORS、HMAC 签名建房与 3 次退避重试结算回调、断线重连并发安全（`trySend` + `closeOnce`）与空闲房间回收；完整支持 **1 人单刷秒开**、**1–5 人弹性秘境共斗（6 位道家首领按人数动态缩放血盾）**、**1v1 实时 PvP（含先 3 后 4+借气符与手牌隐私隔离，1 人开局自动配 AI 切磋）**、**2–5 人论道擂台桌**、第 2/4 回合秘境奇遇重随/跳过与春节同乐烟花；`go test -v ./...` 全绿。
- [x] **Unity 7000 跨平台客户端实机批处理编译与自检全通**：3 大运行时底座 + `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区 + WebGL/小游戏 `.jslib` WSS 桥接 + 线程安全 `ClientWebSocket` + 离线单人沙盒 + 主场景 5 个交互按钮完整接线；真实 `Unity.exe -batchmode` 退出码 **0**，绑定 **413** 张运行贴图、**46/46** 春节 UI 九宫格边框非零核验、**6/6** 棋盘图层、**121/121** 卡牌目录、**4/4** 平台适配器、0-P2W/0-抽卡守卫拦截、`JsonUtility` 往返与 `< 4 MiB` 首包全部 `ok: true`。
- [x] **`xuanming` 精华玩法与高毛利 0 数值增收闭环全栈落地（v2）**：
  - **121 卡小传台词 + 进阶战术**：全部 121 张卡/3 英雄/6 首领补齐道家小传与出场台词，并新增 `copy_last_spell`（玄镜映法）、`rebirth_blessing`（九转回生）、`shield_break`（破盾断脉）；
  - **免费战术深度**：4 枚免费单槽道印（`破阵锐印/固阵守印/聚息援印/玄镜映印`）+ 5 套免费阵法（`天覆金/地载土/风扬木/云垂水/虎翼火`）+ 7 套三合一免费流派预设（`/api/v1/loadouts*`）+ 3/6/9 回合五行相生合击 + 战前 15 秒明牌变阵/高阶同步暗 Ban + 首领提前一整轮点名重劈与 `defend_guard` 化劲破绽（+25% 易伤）+ 公平轮换双模式（`stance_shift` 两回合易势 / `escort_rescue` 护卫防误杀）+ 5 人竞技池拒收 4 黑与 500 分差上限护栏；
  - **高曝光 0 数值拉收货架**：鎏金剪纸动效卡框、全桌共享斩杀终结演出（金蟾镇印/万剑归宗）、棋盘角招财桌宠（三足金蟾/聚宝盆）、全桌招财红包雨/仙茶耗材（`/api/v1/social/celebrate`，周软顶防挂机）、4 卷永不过期书架手记（一键全领+满卷自动顺延）、0 打卡轻享月/季卡（开卡直赠灵玉 + 每周 3 次高端外观试用 `/api/v1/trials/start`）与每周 14 次池自愿激励视频；
  - **Unity 客户端表现与自检升级**：主场景接入 4 个带实图的点击手牌槽（出牌播报人物台词）、首领点名预告/易势/破绽横幅、化劲守势/模式切换/招财桌宠/红包雨按钮，`Unity.exe -batchmode` 退出码 **0**（121/121 卡牌小传、4 手牌槽、46/46 九宫格、v2 协议往返全 `ok: true`），跨仓生产模式 E2E 全部 9 阶段 `ALL_PASSED`。
- [x] **v3 完整长线玩法、社交闭环与客户端 5 页签/31 套 FX 逐帧播放器全栈落地**：
  - **十层《五行幻境》轻肉鸽周常爬塔（平台服 + 战斗服双端权威）**：15 枚局内五行符印（5 行 × 3 档：凡/灵/仙，出塔/重开即清空，0 局外永久数值溢出）、10 层首通位图、通关后确定性三选一符印、服务端防篡改注入层数与符印（`POST /api/v1/tower/{start,launch_floor,pick_sigil}`、`GET /api/v1/tower/{state,leaderboard}`）、战斗服层数血攻盾动态缩放与 15 符印确定性物理生效、Top-20 周最速榜并持久化；
  - **完整社交、系统邮件、免费 5 连开包、6 关教学与论道 Elo 榜**：好友申请/同意/私聊/切磋邀战（`/api/v1/friends/*`、`/api/v1/chat/*`）、新号自动派发欢迎邮件与一键幂等领奖（`/api/v1/mail/*`）、纯游玩赠送 5 连免费开包（`/api/v1/packs/open`，溢出自动分解尘灰、硬校验 `paid_gacha == false` 严禁商城卖卡包）、6 关新手教学进度（`/api/v1/tutorial/*`）及仅限 PvP 竞技局变动 Elo 的论道榜（`/api/v1/rank/leaderboard`），全部随 `LF_STATE_FILE` 原子持久化；
  - **战斗服 31 套 FX 事件钩子 + Unity 7000 客户端 5 页签交互与真实帧动画播放器**：战斗快照新增 `last_fx_key`；客户端新增 `LingfuSpriteSheetAnimator.cs`，由 `LingfuSceneBuilder` 烘焙全部 **31** 套已验收 FX 图集（顶左坐标自动转 Unity 底左 UV，零运行期磁盘 IO，全平台/WebGL 原生安全），主场景落地「对弈棋盘 / 收藏构筑(121卡+7配装) / 幻境教学(10层爬塔+6关教学) / 良心阁开包(0数值商城+5连免费开包) / 社交榜单(一键领邮+Elo榜)」5 大交互页签；真实 `Unity.exe -batchmode` 退出码 **0**（`fx_clips_bound: 31`、`ui_tabs_wired: 5`、`fx_animator_wired: true`、`nine_slice_verified: 46/46`、`cards_lore_verified: 121/121`、`cdn_boot_bytes: 2.57 MiB < 4 MiB`，全项 `ok: true`）；
  - **跨仓真实全栈生产模式 10 阶段 E2E 全通**：`python ./tools/e2e_fullstack_test.py` 在 `LF_ENV=production` 下全部 10 阶段断言 `ALL_PASSED`（含五行幻境真实 WS+FX+三选一符印、好友私聊切磋邀战、一键领邮、免费 5 连开包、6 关教学、Elo 论道榜及进程重启后全量 v3 持久化核验）。
- [x] **拟人化双脑 PvE 策略引擎落地（快脑效用 AI + 可选异步免费 LLM 慢脑，`server-battle/`）**：
  - **本地快脑（`ai_strategy.go`，`< 1ms`、零依赖、无需行为树）**：1v1 切磋 AI 升级为 3 派人格与平衡牌组（剑修快攻 / 符师控场 / 丹修节奏），具备斩杀优先检测、满血不瞎交回春奶、按需留用「借气符」、嘲讽优解、单次法器挥击、化劲守势、Top-2 近分柔和采样（消除固定出牌机械感）及道家情境台词；6 大秘境首领升级差异化人格权重与读局记忆（残血追杀、高伤仇恨、铺场补盾、回春被压制后变招、化劲弹反记忆），保留首回合及后续提前一轮点名预告的公平反制节奏；
  - **可选异步慢脑与过期状态守卫（`llm_advisor.go` + `http_ws.go`，默认关闭）**：仅在人类思考期通过独立 goroutine 异步预取宏观倾向（`bias` / `focus_player_id` / 短台词，严禁泄露暗牌），受 `stateEpoch` 守卫保护——若返回时回合已推进或对局已结束则直接丢弃过期结果，超时/限流 0ms 回退快脑；兼容本机 Ollama / llama.cpp 及任意免费 OpenAI 兼容接口（`LF_LLM_ENDPOINT` / `LF_LLM_MODEL` / `LF_LLM_API_KEY` / `LF_LLM_TIMEOUT_MS`）；
  - **Unity 7000 客户端拟人化分步回放与 11 阶段全栈 E2E 闭环**：战斗快照新增扁平 `ai_turn_steps`（`AITurnStepView` / `AITurnStepDto`），服务端 0 阻塞结算、Unity `LingfuGameApp.PlayAITurnStepsCoroutine` 按 450–560ms 自然节奏逐步演播 AI 思考→出牌→进攻→台词与对应 FX（玩家抢先操作立即打断回放，绝不卡手）；实跑 `Unity.exe -batchmode` 退出码 `0`（`ok: true`、`json_roundtrip_ok: true`）及 11 阶段生产模式 E2E（含真进程异步调用 OpenAI 兼容慢脑 HTTP 服务、solo 切磋 `ai_turn_steps` 与 slow/429 非阻塞快脑回退）全部 `ALL_PASSED`。

## 3. 换电脑一键接续步骤

```powershell
# 1) 克隆主控仓及全部子模块与 LFS 实图
git clone --recurse-submodules https://github.com/luyuan-cpp/lingfuduiyi.git
cd lingfuduiyi

# 2) 配置 server-platform 的 upstream 上游同步远端
pwsh ./tools/setup_remotes.ps1

# 3) 同步运行美术并生成 < 4 MiB 小游戏首包与 CDN 分包清单
python ./tools/sync_art_to_unity.py
python ./tools/build_cdn_bundles.py

# 4) 验证全栈真实 E2E（需 Go 1.24+ 与 Python 3.11+）
python ./tools/e2e_fullstack_test.py

# 5) 启动本地联调双服（:19400 战斗服 + :19380 平台服），再打开 Unity 7000 client/ 运行 LingfuMain.unity
pwsh ./tools/dev_stack.ps1

# 6) 生产 Linux 一键 Docker 启动（强制强密钥 + 持久化卷）
LF_SHARED_SECRET="<32位以上随机密钥>" LF_PUBLIC_WS_URL="wss://your-domain" docker compose -f deploy/docker-compose.yml up -d --build
```

## 4. 后续接续待办

- **剩余 143 套角色动作补齐（Codex 侧）**：上游 `luyuan-cpp/lingfu-duiyi-art-backup` 已从 239/456 推进至 **313/456**；待剩余 143 套动作全量验收后，拉取最新备份并运行 `python ./tools/slim_art_from_backup.py --source <art-backup-dir>` 一键增量合入 `art/` 并推送。
- **真机与多渠道 SDK 签收**：在 PC（Steam/WeGame）、移动/鸿蒙及微信/抖音小游戏真机环境核验包体、帧率与渠道正式支付/登录回调。
- **后续新增 UI/美术作图规范**：优先调用本机多 Key 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 `gpt-image-2.6-sunburst` + `max` 画质，汇报四项来源与 `.generation.json` 回执；全部 Key 失效时转交 Codex 仅作图切图）。
