# 樱花公主 C · Blender 静态样板

**当前任务**：第 3 步第二批已把心愿衣服补进樱花换装。雨衣和波波头已重做。薄荷裙已改成短袖娃娃领 A 字裙，准备脚本是 `scripts/blender/prepare_wardrobe_mint_aline.py`，只重建 `DressAlt`。工作副本是 [wardrobe/sakura-c.blend](wardrobe/sakura-c.blend)，不要运行 `sakura.py` 重建 P1.13。不要重跑会重建第二批集合的 `prepare_wardrobe_batch2.py`，它会把薄荷裙恢复成旧的花瓣裙。后续按[项目交接](../../docs/HANDOFF.md)分批补衣服。**核对网页**：`/?autostart=1` 看主游戏；`/sakura-dress.html` 仍可验证换装和动作；`/sakura.html` 仍默认使用 P1.13 同版 GLB 与本目录原片。

用 Blender 5.3.1 打开对应工程，默认相机为正面。切到渲染视图或按 F12 查看材质与灯光。面部彩绘已打包，眼睛和嘴是贴图，不是独立表情控制器。身体、头发、花冠、服装和鞋袜分集合编辑。`/sakura.html` 用的 P1.13 和旧版 GLB 仍是静态预览。主游戏换装 GLB `assets/preview/wardrobe/sakura-dress.glb` 已绑定 `SakuraRig`。

三视图使用相同正交尺度和固定棚灯，分辨率为 1200 × 1800。切换到 `face` 相机时将输出设为 1500 × 1500。源工程采用 Blender Z 向上、面朝 −Y。导出时校正鞋底，当前 GLB 的最低点为 `y=0`。

## 试渲染：只写缓存

以下命令均从项目根目录运行。只看现有图片或网页时无需运行 Blender。试改造型时先用低采样检查：

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --python-exit-code 1 -P scripts/blender/sakura.py -- --preview
```

输出到 `.wecode/runtime/cache/work/sakura/`，包含正、侧、背、面部、斜前和斜后六张 PNG，不保存 `.blend`。只看脸可用 `-- --preview --portrait`。`--preview` 会覆盖 `--study` 的目录选择；[拼图脚本](../../scripts/blender/review.py) 不读取缓存。

## 生成 P1.13 候选与评审图

**以下重建操作会覆盖目标目录的同名工程和图片。** [建模脚本](../../scripts/blender/sakura.py) 从零生成工程，不会保留手工修改。先另存需保留的版本，再按顺序运行，两条命令都要带 `-- --study`：

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P scripts/blender/sakura.py -- --study
"$BLENDER" -b --factory-startup --python-exit-code 1 -P scripts/blender/review.py -- --study
```

1. 第一步写入 `assets/blender/p1.13/`：`sakura-c.blend`、`front.png`、`side.png`、`back.png`、`face.png`、`front-quarter.png` 和 `rear-quarter.png`。
2. 第二步拼出 `review.png`。若 `p1.12/` 存在，还会读取其中的正、侧、背、斜前、斜后原图和项目根目录的 `sakura-princess-c-turnaround-02.png`。目录不存在时跳过对比图；目录存在但原图不全时会读取失败。
   - [卷发光影近景](p1.13/curl-lighting.png)：左 P1.12、右 P1.13，上斜前、下斜后，按原分辨率裁切。
   - [发结与双马尾](p1.13/ponytail-comparison.png)（从上到下为正、侧、背）、[饰品局部](p1.13/accessories-comparison.png)和[后脑](p1.13/back-comparison.png)：左原画、中 P1.12、右 P1.13。
   - [发型对比](p1.13/hair-comparison.png)和[服饰对比](p1.13/fabric-comparison.png)：上 P1.12、下 P1.13。

这两步都不会改动网页 GLB 或网页对照图。

## 默认重建：覆盖根目录工程与网页对照图

仅在确定要更新 `assets/blender/` 根目录时使用。**不带 `--study` 并非导入候选工程**，而是用当前脚本重建根目录工程和正、侧、背、面部原图，再拼出 `review.png`。

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P scripts/blender/sakura.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P scripts/blender/review.py
```

此时网页对照 PNG 已改变，GLB 仍是旧版。两者同版前不要据此调整网页灯光或材质。

## 从根目录工程导出网页 GLB

[导出脚本](../../scripts/blender/export.py) 校验后台模式和工程的完整路径。默认只接受 `assets/blender/sakura-c.blend`，并写入 `assets/preview/sakura-c.glb`。已有根目录工程可单独导出，无需重建。

```sh
"$BLENDER" -b assets/blender/sakura-c.blend --python-exit-code 1 -P scripts/blender/export.py
npm run dev
```

## 从 P1.13 工程独立导出

直接打开分版工程且不加版本参数会报错，避免覆盖旧 GLB。P1.13 使用已提交工程，不要运行 `sakura.py` 重建：

```sh
"$BLENDER" -b assets/blender/p1.13/sakura-c.blend --python-exit-code 1 -P scripts/blender/export.py -- --version p1.13
```

输出 `assets/preview/p1.13/sakura-c.glb` 和 `export-report.json`，记录源文件、体积、网格、三角面、材质数和最低点。导出脚本按集合编号 `01`～`07` 合并网格，对部分部件减面，按 0.4 倍缩放并转换为 Y 向上，使用 Meshopt 压缩。它不会回写 `.blend`。在开发服务器打开 `/sakura.html` 对照各视角；只查看已有预览时可跳过导出命令。现有合并、减面和静态阴影只用于展示，不能直接当作换装资产。

## 第 2 步换装与动作工作副本

从 P1.13 另存 `assets/blender/wardrobe/sakura-c.blend` 后：

```sh
"$BLENDER" -b assets/blender/wardrobe/sakura-c.blend --python-exit-code 1 -P scripts/blender/prepare_wardrobe.py
"$BLENDER" -b assets/blender/wardrobe/sakura-c.blend --python-exit-code 1 -P scripts/blender/export_wardrobe.py
```

输出 `assets/preview/wardrobe/sakura-dress.glb`。导出时身体和衣服共用 `SakuraRig`，灯笼袖和袖口跟手臂，花束在预览里挂到 `handR`。开发服务器打开 `/sakura-dress.html`。不要覆盖 P1.13 或旧版 GLB。

第 3 步第二批衣服用下面命令写入工作副本后再导出。`prepare_wardrobe_batch2.py` 会清空并重建 `DressAlt`、`HairAlt`、`ShoesAlt` 和第二批心愿集合。第三批补衣不要拿它当增量入口。薄荷裙现在用单独脚本只重建 `DressAlt`：

```sh
"$BLENDER" -b assets/blender/wardrobe/sakura-c.blend --python-exit-code 1 -P scripts/blender/prepare_wardrobe_mint_aline.py
"$BLENDER" -b assets/blender/wardrobe/sakura-c.blend --python-exit-code 1 -P scripts/blender/export_wardrobe.py
```

### 导出时的顶点色与材质

- **顶点色**：P1.13 材质读取 `SakuraTint`，导出脚本另写 `FabricAO`。导出前把两层相乘写入 `ExportColor`，再作为 `COLOR_0` 导出。没有 `SakuraTint` 的网格只保留 `FabricAO` 或白色，旧版根目录工程仍可按默认命令导出。
- **材质名**：[网页预览](../../src/preview/sakura.ts) 按名称调整头发、绸缎和漆皮鞋。「栗色卷尾」「栗色绞束」「樱粉丝绸」已纳入对应映射。读取 `SakuraTint` 的材质在导出时把底色改为白色，避免网页再乘一次材质色。P1.13 预览不再对这些已烘焙材质做全局 HSL 偏移。
- **静态阴影**：`export.py` 按对象名识别缎带、花瓣裙片、衬裙等，以当前姿态计算遮挡；`shade_limbs()` 也用 `FabricAO` 为四肢、手指、袖口和袜子补明暗。蝶翼内衬着色依赖原始薄片和加厚修改器生成的两层网格。改名、修改单位或拆件后需复核，尤其要检查卸下蝴蝶结后裙子是否残留投影。

[P1.3 局部对照图](../preview/fabric-comparison.jpg)是早一轮的人工截图，仅用于复核已认可的绿框光影，不由上述脚本生成。
