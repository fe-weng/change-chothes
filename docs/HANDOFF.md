# 星星娃娃屋｜樱花公主 C 美术交接 · 2026-12-23

**P2 已接入 `/sakura.html`，停在本阶段等用户验收。** P1.13 作为技术验证基线，不代表美术定稿。暂停卷发、蝴蝶结等局部精修，除明显显示错误外不再单独打磨。保留已认可的后脑发流与服饰局部光影。旧 GLB、根目录 PNG 和主游戏程序化角色仍可回退。P2 不做绑定、批量服饰迁移或主游戏替换。

## 从这里开始

1. 先读 [AGENTS.md](../AGENTS.md)，运行 `git status -sb` 和 `git log -3 --oneline`。`e4bbdd9` 已提交 P1.13 工程与渲染图，`3584738` 已修复旧 GLB 的眨眼和花束试戴。不要重置工作区或覆盖手工修改。
2. 评审看 [C 版正侧背原画](../sakura-princess-c-turnaround-02.png)、[P1.13 四视图](../assets/blender/p1.13/review.png) 和 [P1.13 可编辑工程](../assets/blender/p1.13/sakura-c.blend)。[风格对比图](../sakura-princess-styles-01.png) 只参考最右侧 C。缺少本地候选时先核对资产来源，不要用网页截图代替。
3. `npm run dev` 后按终端实际端口访问 `/sakura.html`，默认是 P1.13 的同版 GLB 与 `assets/blender/p1.13/` 原片。点「旧版回退」或打开 `/sakura.html?asset=legacy` 可回到旧 GLB 和根目录 PNG。`/?autostart=1` 才是主游戏，仍使用程序化角色。两个网页入口均无需安装 Blender。

## 后续任务与验收条件

### P1 · 暂停：以下仅作 P2 视觉回归参考

先看[卷发光影近景](../assets/blender/p1.13/curl-lighting.png)（左 P1.12、右 P1.13，上斜前、下斜后），再看[原画与两版马尾](../assets/blender/p1.13/ponytail-comparison.png)（从上到下为正、侧、背）。重开两版工程比对，1254 个网格顶点位置、相机与棚灯一致，仅 24 束马尾更换材质和顶点色。

- [ ] **卷发光影**：`tint_ponytail()` 按发束弧长绘制 `SakuraTint`，保留各束底色，共用「栗色卷尾」材质。首轮侧面高光偏橙，已收窄亮带。检查上卷高光是否跟随发流、下卷暗部是否仍有层次。侧面卷心仍窄，材质调整没有改变轮廓。

- [ ] **发结与卷尾**：对照[发型](../assets/blender/p1.13/hair-comparison.png)和[服饰](../assets/blender/p1.13/fabric-comparison.png)（上 P1.12、下 P1.13），检查斜侧收褶点与肩袖间距。
- [ ] **花冠与后脑**：对照[面部近景](../assets/blender/p1.13/face.png)、[饰品局部](../assets/blender/p1.13/accessories-comparison.png)和[后脑](../assets/blender/p1.13/back-comparison.png)，复核双面星心、后脑发流及发结处的衔接。
- [ ] **腰结与面部**：检查腰结收褶、缎面明暗与垂带投影；复核脸颊、下巴、莓色眼睛、笑容和四肢暖色过渡。
- [ ] **服饰与手脚**：复核丝绸褶皱、刺绣、手指与掌心过渡、鞋带贴合及袜口穿插。对照 [P1.3 局部图](../assets/preview/fabric-comparison.jpg)保留腰结和垂带投影、发结与腰结内衬的深浅、双层蕾丝间阴影和明亮底边。该图由上至下为正、侧、背，左网页、右 Blender，仅用于局部回归。

### P2 · 同版 GLB 与原片对照（已接入，待验收）

- [ ] 保留旧 GLB、根目录 PNG 和预览配置，确保整套可回退。直接使用已提交的 P1.13 工程和原图，不运行 `sakura.py` 重建。建议按需使用 `blender-export-pipelines`、`blender-asset-qa`。
- [ ] [export.py](../scripts/blender/export.py) 保留默认根目录导出和后台校验，同时支持 `-- --version p1.13` 独立输出，并记录源文件、体积、网格、三角面、材质数及最低点。现有合并、减面和静态阴影仅用于展示，不直接用作换装资产。
- [ ] 在 [sakura.ts](../src/preview/sakura.ts) 中成套切换 GLB 与同版 PNG。核对 `SakuraTint` 和 `FabricAO` 如何合成到 `COLOR_0`，检查「栗色卷尾」「栗色绞束」「樱粉丝绸」映射，避免全局提亮掩盖丢色或重复着色。
- [ ] 复核材质名、脸部 UV 和皮肤网格坐标。连续眨眼能完全闭合并复原；试戴、旋转和摘下花束时不悬空、不穿裙。只有实时模型响应，原片静止。
- [ ] 提前记录性能基线：同设备同视角对比新旧版本加载时间、旋转帧率、绘制调用和可测内存，注明设备、系统、浏览器。优先目标 iPad；无真机时明确标注待测，不用模拟结果替代。
- [ ] 在 `/sakura.html` 切换正、侧、背、特写，拖到斜侧检查接缝。对照模式左为实时 GLB、右为 Blender PNG，窄屏上下排列。

**通过条件**：来源同版、旧版可回退，四视角及斜侧无明显断层，鞋底在 `y=0`，保留已认可的局部光影，眨眼与试戴通过。交付访问地址、对照截图、性能记录和待测项，停在 P2 等用户验收。

本轮交付记录（2026-12-23，待用户勾选上方清单）：

- 默认预览：`/sakura.html` 加载 `assets/preview/p1.13/sakura-c.glb` 与 `/assets/blender/p1.13/{front,side,back,face}.png`。
- 回退：`/sakura.html?asset=legacy` 仍使用 `assets/preview/sakura-c.glb` 与根目录 PNG。旧文件未覆盖。
- 导出：`assets/blender/p1.13/sakura-c.blend` → `assets/preview/p1.13/sakura-c.glb`，报告见 [export-report.json](../assets/preview/p1.13/export-report.json)。8,081,896 字节、7 网格、379,724 三角面、21 材质、最低点 `y=0`。`SakuraTint` 与 `FabricAO` 相乘写入 `COLOR_0`；读取 `SakuraTint` 的材质底色改为白色，避免重复着色。
- 本机对照：Mac / macOS 25.6 / Cursor 内置 Chromium，1920×1080。正、侧、背、特写及斜侧可对照；连续眨眼可闭合后复原；花束可试戴、随旋转、可摘下。窄屏 390×844 对照为上下排列。
- 性能基线（同机缓存关闭后的本地开发服务器，不能代替 iPad）：P1.13 GLB 本地传输约 22 ms、8,081,896 字节、34 个 primitive；旧版约 17 ms、3,994,676 字节、31 个 primitive。旋转约 60.7 / 60.5 fps。JS 堆约 60.7 / 74.9 MB。**iPad 真机待测。**
- 未做：美术精修、绑定、换装拆件、主游戏替换。P1.13 GLB 超过 5 MiB，仅用于独立预览，不进入生产包。

### P3 · 最小换装实验

- [ ] 拆分身体、头发、头饰、裙装、鞋和手持物，补齐服装遮挡下必要的人体网格。提前约定骨架、关节名和挂点接口。
- [ ] 制作第二套简易服装，在独立预览先跑通两套裙装来回切换，再验证换发、换鞋和花束穿脱。

**通过条件**：同一角色可反复换装并还原，无需整人替换或刷新页面，无明显穿模、缺面或残留投影。

### P4 · 骨骼绑定与动作

- [ ] 身体和一件服装共用骨架，检查蒙皮权重，验证呼吸、挥手、转圈和跳跃，重点看袖口、裙摆及头发。
- [x] 现有静态 GLB：花茎握点对齐皮肤网格掌心；按面部 UV 绘制眨眼，检查正面、斜侧闭眼和连续点击后的睁眼恢复。
- [ ] 绑定后把花束挂到手骨，在挥手和转圈时复查跟随；若脸部 UV 变化，重新校准眼睑范围。

**通过条件**：换装与动作中服装不脱节、手持物跟手、无明显穿模或残影，闭眼不露虹膜。通过后再安排批量服饰迁移。

### P5 · iPad 优化、主游戏接入与离线验收

- [ ] 根据 P2 性能基线与绑定后实测确定减面、材质与纹理预算，在同一台 iPad 复测。接入染色、任务和拍照。

- [ ] 分批适配角色创建、衣橱挂载和动作驱动，保留程序化角色回退。验证衣橱 ID、连衣裙与分体互斥、隐藏款解锁、旧存档和相册读写；反复换装及切换角色时检查资源释放。
- [ ] 核对生产包中模型和解码资源、Workbox 匹配规则及 5 MiB 单文件上限。验证首次联网加载、断网重启、版本更新和模型加载失败时的回退。
- [ ] 在桌面 1440×900、手机 390×844 和 iPad 真机横竖屏复核换装、动作、拍照与存档恢复。记录设备、构建版本、结果和控制台错误，使用隔离环境，不清除玩家存档。

**通过条件**：目标设备上新旧存档均可使用，断网重启仍能换装，模拟模型加载失败时可回到程序化角色，不丢失进度。整理搭配覆盖范围和未通过项后再决定发布。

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

- `scripts/blender/sakura.py`：源模型、面部彩绘、相机和棚灯。`paint()` 负责五官；`cap()`、`parted_hair()`、`curl()`、`ponytail()`、`fringe()` 负责发型。已调整虹膜与睫毛、脸颊和笑容、深浅发丝、花冠金托、手指、胸衣领绣、袖袜花边、鞋带和小方跟。
- 裙装已有十片错落花瓣、24 道褶的上层蕾丝、28 道褶的下层杏色纱和前后腰结。`scripts/blender/export.py` 按对象名烘焙遮挡及四肢明暗到 `COLOR_0`。这是当前姿态的静态颜色，不会随换装或动作更新；拆件时必须处理残留投影。
- `assets/preview/sakura-c.glb` 为旧版网页预览，约 3.81 MiB、7 个网格、18 个材质、304,168 个三角面，最低点 `y=0`，无蒙皮和内置动画。`assets/preview/p1.13/sakura-c.glb` 为当前默认同版预览，约 7.71 MiB、7 个网格、21 个材质、379,724 个三角面。导出已有分组简化，不等于已完成性能优化。P1.13 源工程 1254 个网格对象、1,257,646 个三角面（未应用修改器，不含曲线），只用于静态评审。
- `src/preview/sakura.ts`：Meshopt 加载、实时灯光和材质、花束与眨眼原型，并按套切换 P1.13 与旧版。主游戏 `src/three/DollhouseViewport.tsx` 仍使用 `createDollRig` 和 `applyOutfitToRig`，与预览分离。生产构建不包含独立预览，Workbox 未预缓存 GLB。

## 制作与验证

- **制作**：按 [Blender 5.3.1 操作说明](../assets/blender/README.md)先用 `-- --preview` 试渲染到 `.wecode/runtime/cache/work/sakura/`。更新 P1.13 时依次运行 `sakura.py`、`review.py`，两者都加 `-- --study`，对比图依赖 P1.12 原图和 C 版三视图。**重建会覆盖同名文件，先备份手工修改。** 仅调网页灯光无需重建模型。不要将临时截图、`.blend1` 或 `dev-dist` 自动变化混入提交。
- **常规检查**：每次改动运行 `npm run lint`、`npx --yes tsx --test src/game/wardrobeLogic.test.ts` 和 `npm run build`。主游戏构建和逻辑测试不验证独立预览，生产包也不包含该入口或 GLB，详见[架构说明](ARCHITECTURE.md)。
- **历史检查**：此前已检查 Chrome 预览四视角、模拟手机正面，以及主游戏 `/?autostart=1` 在 1440×900 和 390×844 下的画面，未记录控制台错误。这不是候选模型的网页验收。iPad 真机、全部搭配和离线验收仍待完成。

## 可直接发给下一会话

> 先读 AGENTS.md 和 docs/HANDOFF.md。P2 已把 P1.13 同版 GLB 和原片接入 `/sakura.html`，旧版可回退。请按 P2 清单验收，先不要进入 P3，也不要替换主游戏或继续美术精修。
