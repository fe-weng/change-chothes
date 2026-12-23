# 樱花公主 C · Blender 静态样板

**评审 P1.13**：查看[卷发光影近景](p1.13/curl-lighting.png)、[候选四视图](p1.13/review.png)或打开[候选工程](p1.13/sakura-c.blend)。**核对现有网页**：查看[根目录四视图](review.png)和[根目录工程](sakura-c.blend)。两套文件不会自动同步。当前评审结论和迁移条件见[项目交接](../../docs/HANDOFF.md)。

用 Blender 5.3.1 打开对应工程，默认相机为正面。切到渲染视图或按 F12 查看材质与灯光。面部彩绘已打包，眼睛和嘴是贴图，不是独立表情控制器。身体、头发、花冠、服装和鞋袜分集合编辑。现有网页 GLB 是静态预览，尚未绑定骨骼或完成游戏拓扑优化。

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

[导出脚本](../../scripts/blender/export.py) 校验后台模式和工程的完整路径，只接受 `assets/blender/sakura-c.blend`，直接打开分版目录下的工程会报错。已有根目录工程可单独导出，无需重建。候选整体造型通过后，先确认导出源与对照图来自同一版，再更新网页资源。

```sh
"$BLENDER" -b assets/blender/sakura-c.blend --python-exit-code 1 -P scripts/blender/export.py
npm run dev
```

导出脚本按集合编号 `01`～`07` 合并网格，对部分部件减面，按 0.4 倍缩放并转换为 Y 向上，使用 Meshopt 压缩。它会覆盖 `assets/preview/sakura-c.glb`，不会回写 `.blend`。在开发服务器打开 `/sakura.html` 对照各视角；只查看已有预览时可跳过导出命令。

### 候选导出前检查

- **顶点色**：候选材质读取 `SakuraTint`，导出脚本另写 `FabricAO`，并以 `export_vertex_color='ACTIVE'` 导出。脚本没有显式合成这两层；需逐网格核对活动颜色层和 GLB 的 `COLOR_0`，确认发色、肤色和遮挡均保留。
- **材质名**：[网页预览](../../src/preview/sakura.ts) 按名称调整头发、绸缎和漆皮鞋。复核新增的「栗色绞束」「樱粉丝绸」是否需要对应调整，注意「樱粉丝绸」与现有「樱粉绸缎」名称不同。
- **静态阴影**：`export.py` 按对象名识别缎带、花瓣裙片、衬裙等，以当前姿态计算遮挡；`shade_limbs()` 也用 `FabricAO` 为四肢、手指、袖口和袜子补明暗。蝶翼内衬着色依赖原始薄片和加厚修改器生成的两层网格。改名、修改单位或拆件后需复核，尤其要检查卸下蝴蝶结后裙子是否残留投影。

[P1.3 局部对照图](../preview/fabric-comparison.jpg)是早一轮的人工截图，仅用于复核已认可的绿框光影，不由上述脚本生成。
