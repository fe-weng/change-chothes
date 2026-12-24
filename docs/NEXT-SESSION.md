# 交接：第 3 步第二批，先补心愿衣服

下一会话直接执行第 3 步第二批。不要重做第 1 步、第 2 步或第 3 步第一批。

## 先读

- `AGENTS.md`
- `docs/HANDOFF.md`
- `docs/superpowers/specs/2026-12-24-sakura-main-game-step3-design.md`

进度、批次清单和通过条件以 `docs/HANDOFF.md` 为准。不要把那些清单再抄一遍。

## 当前状态

- 仓库：`/Users/wengya/Documents/demo/change-chothes`
- 分支：`main`，比 `origin/main` 超前 3 个提交
- 最新提交：`ccaefe0` 第 3 步第一批，主游戏已换成樱花公主
- 未提交：`AGENTS.md`、`README.md`、`assets/blender/README.md`、`docs/ARCHITECTURE.md`、`docs/HANDOFF.md`、`docs/NEXT-SESSION.md`。这是上一会话整理的进度文档，不要丢，也不要 reset
- 用户已确认：主游戏页面加载没问题
- 第 1 步、第 2 步已通过。第 3 步第一批已交出。第 3 步整体未完成。第 4 步未开始

## 下一会话要做的事

按 `docs/HANDOFF.md` 的「第 3 步第二批」执行。目标是先让心愿能靠真实换装完成，除派对花纹外。

要补的旧单品：

- 野餐：`head-strawhat`
- 舞会：`hand-wand`
- 雨天：`dress-raincoat`、`shoe-rainboot`
- 太空：`back-jetpack`、`shoe-sneaker`，并恢复背饰分类
- 睡衣：`dress-none`、`top-pajama`、`bot-pajama`、`shoe-slipper`、`hand-plush`，并恢复上衣、下装分类
- 派对：`hand-lollipop`。花纹仍留到第六批

做完后交出可操作主游戏页面和验收方法。

## 不要做

- 不要重跑 `scripts/blender/sakura.py`
- 不要覆盖 P1.13、旧版 GLB、根目录 PNG
- 不要把程序化衣服直接套到樱花骨架上
- 不要假装全部衣服都已完成
- 不要做第三批到第六批，也不要开始第 4 步
- 不要继续美术精修
- 不要自行 commit / push
- 不要改 `vite.config.ts` 里 `DISABLE_HMR` 相关行

## 实现时必须接上的现有入口

- 工作副本：`assets/blender/wardrobe/sakura-c.blend`
- 导出：`scripts/blender/export_wardrobe.py`，输出 `assets/preview/wardrobe/sakura-dress.glb`
- 可穿清单：`src/game/sakuraWardrobe.ts` 的 `SAKURA_WEARABLE_IDS`、`SAKURA_CATEGORIES`、`resolveSakuraDisplayOutfit`
- 主游戏加载与换装：`src/three/sakuraCharacter.ts`、`src/three/DollhouseViewport.tsx`
- 任务判定：`src/game/catalog.ts` 的 `MISSIONS`。樱花在场时按画面衣服判定，见 `src/App.tsx`
- 验收页：`/?autostart=1`
- 回退页：`/?autostart=1&sakuraFallback=1`

当前第一批可穿 ID 只有：`hair-pigtails` `hair-bob` `head-sakura` `head-none` `dress-sakura` `dress-mint` `shoe-maryjane` `shoe-plain` `hand-none` `hand-bouquet`。

`resolveSakuraDisplayOutfit` 现在会把未迁移槽位强行显示成第一批默认件，背饰固定为 `back-none`。第二批每加一件，就要让对应原 ID 真正显示，不能继续被默认件盖掉。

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

1. `/?autostart=1` 仍是樱花公主，第一批衣服还能换
2. 第二批单品能穿上，动作中不脱节
3. 野餐、舞会、雨天、太空、睡衣心愿能靠换装完成
4. 派对心愿可以拿到棒棒糖，但花纹条件仍不能完成
5. 旧存档和 `sakuraFallback=1` 回退仍可用
6. 桌面和 390×844 可操作，控制台无错误
7. `npm run lint`、`npx --yes tsx --test src/game/wardrobeLogic.test.ts`、`npm run build` 通过

开发服务器若已在 3000 端口运行，直接用现有服务，不要再起一个抢端口。

## 可直接发给下一会话

> 先读 AGENTS.md、docs/HANDOFF.md 和 docs/NEXT-SESSION.md。成品目标是把主游戏换成樱花公主，并保留换装、动作、任务、拍照和离线。当前停在第 3 步第一批，页面加载已确认。请直接执行第 3 步第二批：补齐心愿要用的旧衣服，并恢复背饰、上衣、下装分类。不要做后面批次，不要假装全部衣服都已完成，也不要继续美术精修。工作区里有未提交的进度文档，不要 reset。
