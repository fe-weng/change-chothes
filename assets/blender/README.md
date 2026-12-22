# 樱花公主 C · Blender 静态样板

![Cycles 正面、侧面、背面、面部](review.png)

用 Blender 5.3.1 打开 `sakura-c.blend`，默认相机为正面。切到渲染视图或按 F12 查看材质与灯光。面部彩绘已打包，眼睛和嘴是贴图，不是独立表情控制器。身体、头发、花冠、服装和鞋袜分集合编辑。已导出静态预览 GLB，尚未绑定骨骼或完成游戏拓扑优化。

三视图使用相同正交尺度和固定棚灯，分辨率为 1200 × 1800。切换到 `face` 相机时将输出设为 1500 × 1500。源工程采用 Blender Z 向上、面朝 −Y。导出时校正鞋底，当前 GLB 的最低点为 `y=0`。

从项目根目录复现。**正式生成会从零重建并覆盖同名工程和图片，手工精修前请另存为其他文件名。**

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --python-exit-code 1 -P scripts/blender/sakura.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P scripts/blender/review.py
```

建议先在第一条 Blender 命令末尾追加 `-- --preview`，低采样试渲染至本项目的 `.wecode/runtime/cache/work/sakura/`，不会覆盖正式工程。只看脸部可追加 `-- --preview --portrait`。第二条只拼接正式 PNG，不读取试渲染结果。正式重建后须再执行下方导出命令，否则网页仍会显示旧模型。

## 从现有工程导出预览

无需重新建模。沿用上面的 `BLENDER` 变量，从仓库根目录执行：

```sh
"$BLENDER" -b assets/blender/sakura-c.blend --python-exit-code 1 -P scripts/blender/export.py
npm run dev
```

导出脚本按集合编号 `01`～`07` 合并网格，对部分部件减面，按 0.4 倍缩放并转换为 Y 向上，使用 Meshopt 压缩。它会覆盖 `assets/preview/sakura-c.glb`，不会回写 `.blend`。在开发服务器打开 `/sakura.html` 对照各视角；只查看已有预览时可跳过导出命令。

导出前会按对象名称识别缎带、花瓣裙片、衬裙等部件，使用当前姿态计算遮挡，写入 `FabricAO` 顶点颜色（GLB 的 `COLOR_0`）。修改部件名称或模型单位时需同步检查 `export.py`。蝶翼内衬着色依赖原始薄片和加厚修改器生成的两层网格。换装或绑定后应重评跨部件投影，避免移除蝴蝶结后裙子仍留阴影。

`shade_limbs()` 也使用该颜色通道为手臂、腿、手指、袖口和袜子补明暗。`src/preview/sakura.ts` 按材质名调整头发、绸缎和漆皮鞋，改名后要复查实时效果。[局部对照图](../preview/fabric-comparison.jpg)是早一轮的人工截图，仅用于绿框回归，不由上述脚本生成。
