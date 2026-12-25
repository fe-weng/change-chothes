# 星星娃娃屋｜樱花公主 C 成品交接 · 2026-12-24

**成品目标已确认：主游戏换成樱花公主，并保留现有换装、动作、任务、拍照和离线。** 这不是再做一个 `/sakura.html` 演示页。P1.13 是新角色的造型底稿，不是美术定稿。暂停卷发、蝴蝶结等局部精修，除明显显示错误外不再单独打磨。保留已认可的后脑发流与服饰局部光影。旧 GLB、根目录 PNG 和主游戏程序化角色始终可回退。

当前停在**第 3 步第二批**：主游戏已经换成樱花公主，心愿要用的旧衣服已按原 ID 补回，背饰、上衣、下装分类已恢复。薄荷裙已改成短袖娃娃领 A 字裙，不再和樱花公主裙同款换色。第 3 步还没有做完。衣橱只露出已经能穿的单品，其余衣服以后按原 ID 补回。每套衣服要有自己的剪影，改色是单品自己的功能。不要批量假装全部衣服都已完成，也不要继续美术精修。

## 从这里开始

1. 先读 [AGENTS.md](../AGENTS.md) 和 [下一会话说明](NEXT-SESSION.md)，运行 `git status -sb` 和 `git log -3 --oneline`。当前最新提交是 `8dca781`。`14d2693` 已把 P1.13 同版 GLB 和原片接入 `/sakura.html`。文档更新尚未提交。不要重置工作区或覆盖手工修改。忽略 `dev-dist/` 的自动变化。
2. 造型对照看 [C 版正侧背原画](../sakura-princess-c-turnaround-02.png)、[P1.13 四视图](../assets/blender/p1.13/review.png) 和 [P1.13 可编辑工程](../assets/blender/p1.13/sakura-c.blend)。[风格对比图](../sakura-princess-styles-01.png) 只参考最右侧 C。
3. `npm run dev` 后按终端实际端口访问：
   - `/sakura.html`：P1.13 静态对照，旧版用「旧版回退」或 `?asset=legacy`
   - `/sakura-dress.html`：第 2 步换装与动作预览，同一角色反复换装，并可呼吸、挥手、转圈、跳跃
   - `/?autostart=1`：主游戏，默认樱花公主；`?sakuraFallback=1` 强制回到程序化角色
4. 两个网页入口都无需安装 Blender。制作新资产时才用 Blender 5.3.1。

## 成品是什么

孩子在 iPad 上打开《星星娃娃屋》，看到樱花公主；能换衣服、换发型、换鞋；能挥手、转圈、跳跃；任务、拍照、存档、断网重开都还在。新模型加载失败时回到现在的程序化娃娃，进度不丢。

当前进度：

- 第 1 步、第 2 步已通过。
- 第 3 步第一批已交出，页面加载已确认。主游戏默认樱花公主，可换第一批衣服并做动作。
- 第 3 步第二批已交出：心愿单品可穿，背饰、上衣、下装分类已恢复。除派对花纹外，其余心愿能靠真实换装完成。雨衣和波波头已按雨帽和短发发束重做，并已提交为 `8dca781`。
- 薄荷裙后来发现和樱花公主裙是同一套花瓣剪影，只换了颜色。现已改成短袖娃娃领 A 字裙，工作副本和换装 GLB 已更新，尚未提交。准备脚本：`scripts/blender/prepare_wardrobe_mint_aline.py`，只重建 `DressAlt`。
- 第二批仍未到樱花裙、双马尾同一完成度：波波头侧面仍有缝，雨衣帽沿开口还不够圆顺。第三批先补衣服，不回头精修这些，除非用户当场要求。
- 第 3 步还没完成：其余常规衣服、隐藏款、染色、花纹、发色、表情都还没迁到樱花公主身上。派对心愿的花纹条件还不能完成。
- 第 4 步还没开始：换装 GLB 70,885,316 字节，约 67.60 MiB、4,968,355 三角面、61 材质，超过 Workbox 5 MiB 单文件上限，离线预缓存和 iPad 真机都还没验收。
- P1.13 网页模型仍是一整尊站姿展示模，只用于静态对照。换装资产在 `assets/preview/wardrobe/sakura-dress.glb`。

## 推进顺序

每一步都要交出可操作页面和验收方法。中间页只用于证明离成品更近，不作为最终交付。

### 第 1 步 · 让公主能换衣服

从已提交的 P1.13 工程另存工作副本，不运行 `sakura.py` 重建。建议按需使用 `blender-clothing`、`blender-export-pipelines`、`blender-asset-qa`。

- [x] 拆分身体、头发、头饰、裙装、鞋和手持物。补上衣服挡住的胸腰臀，保证脱衣后不缺面。
- [x] 先约定挂点和预留骨骼名，这一步不做蒙皮权重。建议节点：`Body` `Face` `Hair` `Headwear` `DressSakura` `DressAlt` `Shoes`；挂点：`HairMount` `HeadwearMount` `DressMount` `ShoesMount` `HandMount`；预留骨骼：`hips` `torso` `head` `leftArm` `rightArm` `leftElbow` `rightElbow` `leftLeg` `rightLeg` `handR`。
- [x] 现有 `FabricAO` 是按当前穿戴姿态烘进去的静态颜色。拆件后必须处理残留投影，脱掉蝴蝶结或换裙时，皮肤和衬裙上不能留着旧影子。
- [x] 默认樱花裙能脱能穿。再做第二套能穿上身的衣服，用来证明换装成立；这套衣服要能穿，不要求先做完整美术。
- [x] 在独立预览里先跑通两套裙来回切换并还原，再验证换发、换鞋和花束穿脱。花束改挂到 `HandMount`。同一角色反复换装，不整人替换，不靠刷新页面。

工作副本：`assets/blender/wardrobe/sakura-c.blend`。准备脚本 `scripts/blender/prepare_wardrobe.py`，导出脚本 `scripts/blender/export_wardrobe.py`。第二套是薄荷试穿裙，另有短发和便鞋，只证明能穿。验收页：`/sakura-dress.html`。

**通过条件**：同一角色可反复换装并还原，无明显穿模、缺面或残留投影。P2 的旧版回退继续保留。

### 第 2 步 · 让公主能做动作

- [x] 身体和衣服共用骨架，检查蒙皮权重。导出时把灯笼袖和袖口绑到手臂，裙身仍跟髋和躯干。
- [x] 验证呼吸、挥手、转圈和跳跃，重点看袖口、裙摆和头发。
- [x] 花束改挂右手骨骼，动作中复查跟随。脸部 UV 未改，继续沿用原眨眼范围。
- [x] 静态预览已完成：花茎握点对齐掌心；按面部 UV 眨眼；连续点击后能恢复睁眼。

工作副本仍是 `assets/blender/wardrobe/sakura-c.blend`。导出脚本 `scripts/blender/export_wardrobe.py` 在合并减面后蒙皮，不回写工程。验收页：`/sakura-dress.html`。第 2 步当时的 GLB 是 7,486,412 字节、1 套皮肤、389,355 三角面、最低点 `y=0`。当前主游戏换装 GLB 见下方「现有成果与修改入口」。

**通过条件**：换装与动作中服装不脱节、手持物跟手、无明显穿模或残影，闭眼不露虹膜。通过后再安排更多服饰。

### 第 3 步 · 换进真正的游戏

第 3 步要让主游戏里的樱花公主穿上现有衣橱，并保住任务、拍照和回退。第一批只证明主游戏能换上樱花公主。后面按批把衣服补回，每批都交主游戏页面和验收方法。

#### 第 3 步第一批 · 主游戏先换成樱花公主

- [x] 主游戏改用樱花公主。适配角色创建、衣橱挂载和动作驱动，保留程序化角色回退。
- [x] 第一批可穿：`hair-pigtails` `hair-bob` `head-sakura` `head-none` `dress-sakura` `dress-mint` `shoe-maryjane` `shoe-plain` `hand-none` `hand-bouquet`。
- [x] 旧存档能打开，星星、相册、场景不丢。暂时穿不上的旧 ID 留在存档里，画面先显示该槽位的樱花默认件。
- [x] 任务和拍照已接上。任务按画面上实际穿的衣服判定。模型失败时回到程序化角色，并恢复完整旧衣橱。
- [x] 页面加载已确认。验收页：`/?autostart=1`。回退页：`/?autostart=1&sakuraFallback=1`。

这一批还不能做的：上衣、下装、背饰、表情肤色分类不出现；染色和花纹不出现；隐藏款宝库不出售还不能穿的单品。

#### 第 3 步第二批 · 先让 6 个心愿能完成

- [x] 补齐心愿单品：`head-strawhat` `hand-wand` `dress-raincoat` `shoe-rainboot` `back-jetpack` `shoe-sneaker` `dress-none` `top-pajama` `bot-pajama` `shoe-slipper` `hand-plush` `hand-lollipop`。
- [x] 恢复背饰、上衣、下装分类。选上衣或下装会换下连衣裙。
- [x] 野餐、舞会、雨天、太空、睡衣心愿能靠换装完成。派对可以拿到棒棒糖，花纹条件仍留到第六批。
- [x] 验收页：`/?autostart=1`。回退页：`/?autostart=1&sakuraFallback=1`。
- [x] 雨衣、波波头已按雨帽和短发发束重做并导出。准备脚本：`scripts/blender/prepare_wardrobe_batch2.py`。这个脚本会重建 `DressAlt`、`HairAlt`、`ShoesAlt` 和第二批心愿集合，第三批不要拿它当增量补衣入口。
- [x] 薄荷裙已改成短袖娃娃领 A 字裙。准备脚本：`scripts/blender/prepare_wardrobe_mint_aline.py`。不要重跑 `prepare_wardrobe_batch2.py`，否则薄荷裙会回到旧的花瓣剪影。

#### 第 3 步还没做

- [ ] 把其余旧衣服按原 ID 做成能穿在樱花骨架上的资产，并加回衣橱。
- [ ] 其余上下分体单品还没迁完。睡衣分体已经能换下连衣裙。
- [ ] 隐藏款能解锁、能穿上。
- [ ] 6 个心愿都能靠真实换装完成。
- [ ] 染色、花纹、发色、表情和肤色在樱花公主身上生效。

**第 3 步通过条件**：主游戏里樱花公主能穿上现有衣橱的全部单品并完成换装和动作；6 个心愿可完成；旧存档可打开；模型失败时回到程序化角色且不丢进度。第一批通过不等于第 3 步通过。

### 第 4 步 · 按 iPad 收口并决定发布

- [ ] 根据已有性能记录和绑定后实测确定减面、材质与纹理预算，在同一台 iPad 复测。无真机时明确标注待测，不用模拟结果替代。
- [ ] 核对生产包中的模型和解码资源、Workbox 匹配规则及 5 MiB 单文件上限。当前 P1.13 展示 GLB 约 7.71 MiB，不能直接当发布资产。
- [ ] 验证首次联网加载、断网重启、版本更新和模型加载失败回退。
- [ ] 在桌面 1440×900、手机 390×844 和 iPad 真机横竖屏复核换装、动作、拍照与存档恢复。记录设备、构建版本、结果和控制台错误。使用隔离环境，不清除玩家存档。

**通过条件**：目标设备上新旧存档均可使用，断网重启仍能换装，模拟模型加载失败时可回到程序化角色，不丢失进度。整理搭配覆盖范围和未通过项后再决定发布。

## 后续规划

每批都只做该批衣服，做完就加回 `SAKURA_WEARABLE_IDS`，主游戏衣橱立刻能换。不把程序化衣服直接套到樱花骨架上。工作副本仍是 `assets/blender/wardrobe/sakura-c.blend`，导出仍走 `scripts/blender/export_wardrobe.py`。

### 第 3 步第三批 · 补齐常规发型、头饰、裙子和鞋

- 发型：`hair-buns` `hair-princess` `hair-ponytail` `hair-braids`
- 头饰：`head-bow` `head-catears` `head-beret` `head-bunny`
- 连衣裙：`dress-tutu` `dress-pinafore` `dress-sailor` `dress-puff`
- 鞋：`shoe-sandal`

**通过条件**：这些常规单品按原 ID 显示，旧存档里对应衣服能穿回身上。

### 第 3 步第四批 · 补齐常规分体、背饰和手持

- 上衣：`top-tee` `top-cardigan` `top-hoodie` `top-blouse`
- 下装：`bot-pleated` `bot-shorts` `bot-overalls` `bot-leggings`
- 背饰：`back-bearpack` `back-ribbon`
- 手持：`hand-camera`

**通过条件**：选上衣或下装会换下连衣裙；分体和背饰在挥手、转圈、跳跃、跳舞时不脱节。

### 第 3 步第五批 · 隐藏款

`hair-mermaid` `head-crown` `head-unicorn` `dress-fairy` `dress-starprincess` `top-astronaut` `bot-tulle` `shoe-ballet` `shoe-crystal` `back-angelwings` `back-butterfly` `hand-lantern` `hand-scepter`

**通过条件**：隐藏款能用星星解锁并穿上；已解锁记录继续有效。

### 第 3 步第六批 · 染色、花纹、发色和表情

恢复马卡龙染色、5 种花纹、8 种发色、6 种表情、5 种肤色和腮红。派对心愿的花纹条件在这一批才能完成。

**通过条件**：改颜色、花纹、发色、表情后，樱花公主身上能看出来；存档刷新后还在。

### 第 4 步 · 收口

第 3 步第六批通过后再做。重点是把换装 GLB 降到可发布体积，或调整缓存策略；补离线重启；iPad 真机待测，不用桌面模拟代替。

## 已完成、不要推倒重来

### P2 · 同版网页对照

`/sakura.html` 默认同版对照 P1.13 GLB 与 `assets/blender/p1.13/` 原片。旧版回退仍可用。用户已确认继续做成成品，P2 清单未再逐项勾选。后续若发现明显显示错误再修，不回头做美术精修。

- 默认预览：`assets/preview/p1.13/sakura-c.glb` 与 `/assets/blender/p1.13/{front,side,back,face}.png`
- 回退：`assets/preview/sakura-c.glb` 与根目录 PNG，文件未覆盖
- 导出报告：[export-report.json](../assets/preview/p1.13/export-report.json)。8,081,896 字节、7 网格、379,724 三角面、21 材质、最低点 `y=0`
- `SakuraTint` 与 `FabricAO` 已相乘写入 `COLOR_0`；读取顶点色的材质底色为白色，避免重复着色
- 本机对照：Mac / macOS 25.6 / Cursor 内置 Chromium。正、侧、背、特写、斜侧、眨眼、花束、窄屏上下对照已做过
- 性能只代表本机开发服务器：P1.13 旋转约 60.7 fps，旧版约 60.5 fps。**iPad 真机待测**

### P1 · 暂停，只作造型回归参考

先看[卷发光影近景](../assets/blender/p1.13/curl-lighting.png)、[原画与两版马尾](../assets/blender/p1.13/ponytail-comparison.png)、[发型](../assets/blender/p1.13/hair-comparison.png)、[服饰](../assets/blender/p1.13/fabric-comparison.png)、[面部近景](../assets/blender/p1.13/face.png)、[饰品局部](../assets/blender/p1.13/accessories-comparison.png)和[后脑](../assets/blender/p1.13/back-comparison.png)。用户认可 P1.9 后脑发流方向，以及此前腰结、发结内衬和双层蕾丝绿框内的局部光影。整体造型尚未确认。

## 历史参考

### P1.12

[发结与双马尾对照](../assets/blender/p1.12/ponytail-comparison.png)：前后外翼沿发束绕至侧面收紧，四片环绕蝶翼均与两端结心接触。斜向主卷与较紧的下卷按局部曲率收细急弯，24 束马尾的 78,848 个四边面面积均为正、相对截面中心朝外。

### P1.11

[饰品对照](../assets/blender/p1.11/accessories-comparison.png)中主花改为双面星心，压低冠带并移除拱托，发结和腰结增加收褶与缎面明暗。侧面仍见前后两只独立发结。

### P1.10

[后脑局部对照](../assets/blender/p1.10/back-comparison.png)从左到右为 C 版原画、P1.9、P1.10。保留连续网格和弧形宽束，错开两侧收束高度，减弱发束侧光。单独抬高发梢会导致局部翻面，已改为调整整片收束点。

### P1.8 → P1.9

用户不认可 P1.8 过平的后脑。P1.9 将孤立尖束改为从中缝弯向发结的连续宽束，颈后留出小缺口。[原画与两版对照](../assets/blender/p1.9/back-comparison.png)中的新发流方向获认可。

### P1.7

对照 [C 版原画](../sakura-princess-c-turnaround-02.png)、[P1.7 四视图](../assets/blender/p1.7/review.png) 和 [同角度局部对比](../assets/blender/p1.7/hair-comparison.png)（上排 P1.6，下排 P1.7）。[工程](../assets/blender/p1.7/sakura-c.blend) 收细了双马尾卷束，加大了卷心留白，并加宽后脑发片、错开下缘收束。检查 [背面原图](../assets/blender/p1.7/back.png) 时，留意右侧尖缝、中缝重复感和后脑下缘层叠纹。只认可过先前绿框内的局部修复。

### P1.6

对照 [C 版原画](../sakura-princess-c-turnaround-02.png)、[P1.6 四视图](../assets/blender/p1.6/review.png) 和 [同角度局部对比](../assets/blender/p1.6/hair-comparison.png)（上排 P1.5，下排 P1.6）。[工程](../assets/blender/p1.6/sakura-c.blend) 调整了后脑分缝两侧的发束重叠、卷尾左右偏移和发根反光。检查 [背面原图](../assets/blender/p1.6/back.png) 时，留意右侧尖缝、中缝重复感和偏厚的卷尾。只认可过先前绿框内的局部修复。

### P1.5

对照 [C 版原画](../sakura-princess-c-turnaround-02.png)、[P1.5 四视图](../assets/blender/p1.5/review.png) 和 [同角度局部对比](../assets/blender/p1.5/hair-comparison.png)（上排 P1.4，下排 P1.5）。[工程](../assets/blender/p1.5/sakura-c.blend) 调整了后脑发流、发结收束、上下卷心的负空间、沿发束的高光和四肢的暖色过渡。检查 [斜后视角](../assets/blender/p1.5/rear-quarter.png) 时，留意卷尾与裙侧的距离、发根是否仍显生硬。只认可过先前绿框内的局部修复。

### P1.4

先看 C 版原画，再看 [新四视图](../assets/blender/p1.4/review.png) 和 [斜后近景](../assets/blender/p1.4/rear-quarter.png)。[候选工程](../assets/blender/p1.4/sakura-c.blend) 调整了后脑分缝、鬓发收束、双卷尾、皮肤暖色和发缘光。重点复核后脑中缝的规律感、发根过渡和卷尾留白。只有之前绿框内效果获认可。

## 现有成果与修改入口

- `scripts/blender/sakura.py`：源模型、面部彩绘、相机和棚灯。不要为了第 1 步重跑它。
- 裙装已有十片错落花瓣、双层蕾丝和前后腰结。`scripts/blender/export.py` 会烘焙静态遮挡。这是当前姿态的颜色，不会随换装或动作更新。
- `assets/preview/sakura-c.glb`：旧版网页预览，约 3.81 MiB、7 网格、18 材质、304,168 三角面。
- `assets/preview/p1.13/sakura-c.glb`：当前静态展示模，约 7.71 MiB、7 网格、21 材质、379,724 三角面。分组简化只服务展示，不能直接当换装或发布资产。
- P1.13 源工程 1254 个网格对象、1,257,646 个三角面，未应用修改器，不含曲线。
- `src/preview/sakura.ts`：独立预览。主游戏 `src/three/DollhouseViewport.tsx` 默认加载樱花换装 GLB；`createDollRig` 和 `applyOutfitToRig` 只在模型失败时回退。
- `assets/preview/wardrobe/sakura-dress.glb`：当前主游戏换装资产。导出报告：[export-report.json](../assets/preview/wardrobe/export-report.json)。70,885,316 字节、4,968,355 三角面、61 材质、1 套皮肤、最低点 `y=0`。`HairAlt` 仍是高密度短发，`DressAlt` 现为 101,562 顶点，`DressRaincoat` 230,501 顶点。
- 生产构建会带上主游戏用的 `sakura-dress.glb`，但 Workbox 仍不预缓存 GLB。

## 制作与验证

- **制作**：按 [Blender 5.3.1 操作说明](../assets/blender/README.md)。第 1 步从 `assets/blender/p1.13/sakura-c.blend` 另存工作副本。不要将临时截图、`.blend1` 或 `dev-dist` 自动变化混入提交。
- **常规检查**：每次改动运行 `npm run lint`、`npx --yes tsx --test src/game/wardrobeLogic.test.ts` 和 `npm run build`。主游戏构建和逻辑测试不验证独立预览。若改了预览或 3D，还要打开对应页面看桌面和窄屏，并确认控制台无错误。
- **未完成**：第 3 步其余常规衣橱、隐藏款、染色表情、派对花纹、iPad 真机、发布体积和离线验收。

## 可直接发给下一会话

> 先读 AGENTS.md、docs/HANDOFF.md 和 docs/NEXT-SESSION.md。成品目标是把主游戏换成樱花公主，并保留换装、动作、任务、拍照和离线。当前停在第 3 步第二批。雨衣、波波头已重做并提交。薄荷裙已改成短袖娃娃领 A 字裙，尚未提交。每套衣服要有自己的剪影，改色是单品自己的功能。第三批先等用户确认后再做。不要重跑会重建第二批集合的准备脚本，不要做后面批次，不要假装全部衣服都已完成，也不要继续美术精修。不要 reset。
