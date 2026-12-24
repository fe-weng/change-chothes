# 交接：第 3 步第三批，补齐常规发型、头饰、裙子和鞋

下一会话直接执行第 3 步第三批。不要重做第 1 步、第 2 步、第 3 步第一批或第二批。

## 先读

- `AGENTS.md`
- `docs/HANDOFF.md`
- `docs/superpowers/specs/2026-12-24-sakura-main-game-step3-design.md`

进度、批次清单和通过条件以 `docs/HANDOFF.md` 为准。不要把那些清单再抄一遍。

## 当前状态

- 仓库：`/Users/wengya/Documents/demo/change-chothes`
- 分支：`main`，比 `origin/main` 超前 4 个提交
- 最新提交：`6a3ef76` 第 3 步进度文档
- 未提交：第 3 步第二批代码、换装 GLB 和工作副本。当前可换衣服已按樱花裙密度重做。不要丢，也不要 reset
- 第 1 步、第 2 步已通过。第 3 步第一批、第二批已交出。第 3 步整体未完成。第 4 步未开始

## 下一会话要做的事

按 `docs/HANDOFF.md` 的「第 3 步第三批」执行。

要补的旧单品：

- 发型：`hair-buns` `hair-princess` `hair-ponytail` `hair-braids`
- 头饰：`head-bow` `head-catears` `head-beret` `head-bunny`
- 连衣裙：`dress-tutu` `dress-pinafore` `dress-sailor` `dress-puff`
- 鞋：`shoe-sandal`

做完后交出可操作主游戏页面和验收方法。

## 不要做

- 不要重跑 `scripts/blender/sakura.py`
- 不要覆盖 P1.13、旧版 GLB、根目录 PNG
- 不要把程序化衣服直接套到樱花骨架上
- 不要假装全部衣服都已完成
- 不要做第四批到第六批，也不要开始第 4 步
- 不要继续美术精修
- 不要自行 commit / push
- 不要改 `vite.config.ts` 里 `DISABLE_HMR` 相关行

## 实现时必须接上的现有入口

- 工作副本：`assets/blender/wardrobe/sakura-c.blend`
- 第二批准备脚本：`scripts/blender/prepare_wardrobe_batch2.py`
- 导出：`scripts/blender/export_wardrobe.py`，输出 `assets/preview/wardrobe/sakura-dress.glb`
- 可穿清单：`src/game/sakuraWardrobe.ts` 的 `SAKURA_WEARABLE_IDS`、`SAKURA_CATEGORIES`、`resolveSakuraDisplayOutfit`
- 主游戏加载与换装：`src/three/sakuraCharacter.ts`、`src/three/DollhouseViewport.tsx`
- 任务判定：`src/game/catalog.ts` 的 `MISSIONS`。樱花在场时按画面衣服判定，见 `src/App.tsx`
- 验收页：`/?autostart=1`
- 回退页：`/?autostart=1&sakuraFallback=1`

当前可穿 ID：`hair-pigtails` `hair-bob` `head-sakura` `head-none` `head-strawhat` `dress-sakura` `dress-mint` `dress-raincoat` `dress-none` `top-pajama` `bot-pajama` `shoe-maryjane` `shoe-plain` `shoe-sneaker` `shoe-rainboot` `shoe-slipper` `back-none` `back-jetpack` `hand-none` `hand-bouquet` `hand-wand` `hand-plush` `hand-lollipop`。

`resolveSakuraDisplayOutfit` 会把未迁移槽位显示成该槽位当前可穿的默认件。第三批每加一件，就要让对应原 ID 真正显示，不能继续被默认件盖掉。

新衣服要能穿在同一套 `SakuraRig` 上，并在呼吸、向前挥手、转圈、跳跃、跳舞时不脱节。挥手必须继续向前挥，不要改回侧向抬臂。花束继续挂 `handR`。

程序化旧衣服网格在 `src/three/outfitMeshes.ts` 和 `src/three/hairMeshes.ts`，只作造型参考。樱花衣服要按樱花身体重做或改装，不能直接挂旧网格。

## 建议技能

- `blender-core`
- `blender-clothing`
- `blender-character-rigging`
- `blender-export-pipelines`
- `blender-asset-qa`

Blender：`/Applications/Blender.app`，版本 5.3.1。

## 验收

1. `/?autostart=1` 仍是樱花公主，第一批和第二批衣服还能换
2. 第三批单品能穿上，动作中不脱节
3. 这些常规单品按原 ID 显示，旧存档里对应衣服能穿回身上
4. 旧存档和 `sakuraFallback=1` 回退仍可用
5. 桌面和 390×844 可操作，控制台无错误
6. `npm run lint`、`npx --yes tsx --test src/game/wardrobeLogic.test.ts`、`npm run build` 通过

开发服务器若已在 3000 端口运行，直接用现有服务，不要再起一个抢端口。

## 可直接发给下一会话

> 先读 AGENTS.md、docs/HANDOFF.md 和 docs/NEXT-SESSION.md。成品目标是把主游戏换成樱花公主，并保留换装、动作、任务、拍照和离线。当前停在第 3 步第二批。请直接执行第 3 步第三批：补齐常规发型、头饰、裙子和鞋。不要做后面批次，不要假装全部衣服都已完成，也不要继续美术精修。不要 reset。
