# 交接：第 3 步第二批之后，薄荷裙已改成 A 字裙

下一会话先确认薄荷裙造型。用户还没要求开始第三批。不要重做第 1 步、第 2 步、第 3 步第一批或第二批里已经交出的雨衣和波波头。

## 先读

- `AGENTS.md`
- `docs/HANDOFF.md`
- `docs/superpowers/specs/2026-12-24-sakura-main-game-step3-design.md`

进度、批次清单和通过条件以 `docs/HANDOFF.md` 为准。不要把那些清单再抄一遍。设计稿 `docs/superpowers/specs/2026-12-24-sakura-main-game-step3-design.md` 里约 7.5 MB 的换装 GLB 是第一批当时的数字，当前体积以本页和交接文档为准。

## 当前状态

- 仓库：`/Users/wengya/Documents/demo/change-chothes`
- 分支：`main`，比 `origin/main` 超前 6 个提交
- 最新提交：`8dca781` 第二批雨衣、波波头重做。薄荷裙 A 字裙改动尚未提交
- 工作区会看到文档、工作副本、换装 GLB 和 `scripts/blender/prepare_wardrobe_mint_aline.py` 的改动。不要 reset，不要覆盖这些文件
- 第 1 步、第 2 步已通过。第 3 步第一批、第二批已交出。第 3 步整体未完成。第 4 步未开始
- 换装 GLB：`assets/preview/wardrobe/sakura-dress.glb`，70,885,316 字节、4,968,355 三角面、61 材质、1 套皮肤、最低点 `y=0`

第二批可穿单品已经能换。主游戏 `/?autostart=1` 应看到短袖娃娃领 A 字薄荷裙、带帽雨衣和齐刘海短发。薄荷裙不再是樱花公主裙的换色版。

已知还没到樱花裙、双马尾同一完成度，先记着，不要回头精修，除非用户当场要求：

- 波波头侧面仍有缝
- 雨衣帽沿开口还不够圆顺
- `HairAlt` 约 163 万顶点，体积问题留到第 4 步

## 下一会话要做的事

先让用户看薄荷裙。用户确认后再按 `docs/HANDOFF.md` 的「第 3 步第三批」执行。每套新衣服都要有自己的剪影，不要再把樱花裙换色当成另一件衣服。

要补的旧单品：

- 发型：`hair-buns` `hair-princess` `hair-ponytail` `hair-braids`
- 头饰：`head-bow` `head-catears` `head-beret` `head-bunny`
- 连衣裙：`dress-tutu` `dress-pinafore` `dress-sailor` `dress-puff`
- 鞋：`shoe-sandal`

做完后交出可操作主游戏页面和验收方法。新衣服要有分层、发束和滚边，不要再交光面占位几何。剪影按各单品自己的目录造型来做，不要复用樱花裙或薄荷裙。

## 不要做

- 不要重跑 `scripts/blender/sakura.py`
- 不要覆盖 P1.13、旧版 GLB、根目录 PNG
- 不要把程序化衣服直接套到樱花骨架上
- 不要假装全部衣服都已完成
- 不要做第四批到第六批，也不要开始第 4 步
- 不要继续美术精修第二批已交出的单品
- 不要盲目重跑 `scripts/blender/prepare_wardrobe_batch2.py`。这个脚本会清空并重建 `DressAlt`、`HairAlt`、`ShoesAlt` 和第二批心愿集合，也会把薄荷裙恢复成旧的花瓣剪影
- 不要自行 commit / push
- 不要改 `vite.config.ts` 里 `DISABLE_HMR` 相关行

## 实现时必须接上的现有入口

- 工作副本：`assets/blender/wardrobe/sakura-c.blend`
- 薄荷裙准备脚本：`scripts/blender/prepare_wardrobe_mint_aline.py`，只重建 `DressAlt`
- 第二批准备脚本：`scripts/blender/prepare_wardrobe_batch2.py`。第三批应另写准备脚本，或只新增第三批集合，不要用它重建已提交的雨衣、波波头，也不要用它重建现在的薄荷裙
- 导出：`scripts/blender/export_wardrobe.py`，输出 `assets/preview/wardrobe/sakura-dress.glb`
- 可穿清单：`src/game/sakuraWardrobe.ts` 的 `SAKURA_WEARABLE_IDS`、`SAKURA_CATEGORIES`、`resolveSakuraDisplayOutfit`
- 主游戏加载与换装：`src/three/sakuraCharacter.ts`、`src/three/DollhouseViewport.tsx`
- 短发材质：`心愿 · 短发丝`、`心愿 · 短发亮` 已列入头发材质
- 任务判定：`src/game/catalog.ts` 的 `MISSIONS`。樱花在场时按画面衣服判定，见 `src/App.tsx`
- 验收页：`/?autostart=1`
- 回退页：`/?autostart=1&sakuraFallback=1`

当前可穿 ID：`hair-pigtails` `hair-bob` `head-sakura` `head-none` `head-strawhat` `dress-sakura` `dress-mint` `dress-raincoat` `dress-none` `top-pajama` `bot-pajama` `shoe-maryjane` `shoe-plain` `shoe-sneaker` `shoe-rainboot` `shoe-slipper` `back-none` `back-jetpack` `hand-none` `hand-bouquet` `hand-wand` `hand-plush` `hand-lollipop`。

`resolveSakuraDisplayOutfit` 会把未迁移槽位显示成该槽位当前可穿的默认件。第三批每加一件，就要让对应原 ID 真正显示。`shoe-sandal` 目前只在程序化回退里作为 `shoe-plain` 的替身，第三批要让原 ID 在樱花公主身上真正穿上。

新衣服要能穿在同一套 `SakuraRig` 上，并在呼吸、向前挥手、转圈、跳跃、跳舞时不脱节。挥手必须继续向前挥，不要改回侧向抬臂。花束继续挂 `handR`。袖子、袖口、雨衣帽要继续走现有蒙皮前缀。

程序化旧衣服网格在 `src/three/outfitMeshes.ts` 和 `src/three/hairMeshes.ts`，只作造型参考。樱花衣服要按樱花身体重做或改装，不能直接挂旧网格。

## 建议技能

- `blender-core`
- `blender-clothing`
- `blender-hair-grooming`
- `blender-character-rigging`
- `blender-export-pipelines`
- `blender-asset-qa`

Blender：`/Applications/Blender.app`，版本 5.3.1。

## 验收

1. `/?autostart=1` 仍是樱花公主，第一批和第二批衣服还能换。薄荷裙是短袖娃娃领 A 字裙，雨衣和波波头仍是重做后的样子
2. 第三批单品能穿上，动作中不脱节
3. 这些常规单品按原 ID 显示，旧存档里对应衣服能穿回身上
4. 旧存档和 `sakuraFallback=1` 回退仍可用
5. 桌面和 390×844 可操作，控制台无错误
6. `npm run lint`、`npx --yes tsx --test src/game/wardrobeLogic.test.ts`、`npm run build` 通过

开发服务器若已在 3000 端口运行，直接用现有服务，不要再起一个抢端口。

## 可直接发给下一会话

> 先读 AGENTS.md、docs/HANDOFF.md 和 docs/NEXT-SESSION.md。成品目标是把主游戏换成樱花公主，并保留换装、动作、任务、拍照和离线。当前停在第 3 步第二批。雨衣、波波头已重做并提交。薄荷裙已改成短袖娃娃领 A 字裙，尚未提交。每套衣服要有自己的剪影，改色是单品自己的功能。先给用户看薄荷裙，第三批等用户确认后再做。不要重跑会重建第二批集合的准备脚本，不要做后面批次，不要假装全部衣服都已完成，也不要继续美术精修。不要 reset。
