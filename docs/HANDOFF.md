# 星星娃娃屋｜美术升级交接 · 2026-12-18

**下一步只做一个可评审的 Blender 樱花公主样板。** 用户已选 C，不需要重新选风格。上一轮程序化模型虽然能运行，但用户明确认为与目标差距很大。先用实际渲染验证造型，不要继续批量微调 Three.js 几何体，也不要先替换整套衣橱。

## 先看这两张图

1. [C 版正面、侧面、背面](../sakura-princess-c-turnaround-02.png)：建模主参考。对照脸颊和下巴、莓色眼睛、刘海、低双卷马尾、后脑分缝、花瓣外裙和双层蕾丝的轮廓。
2. [三种风格对比](../sakura-princess-styles-01.png)：只参考最右侧 C 的柔和立体光影和材质。左侧插画和中间实体玩偶不是目标。

两张都是概念图，不是可旋转模型或实机截图。交接时两张 PNG 均在仓库根目录、尚未被 Git 跟踪。换工作区前应一并保留，若缺失先找回原图。无需重新上传或生成。

## 当前基线

- 工作区：`/Users/wengya/Documents/demo/change-chothes`。先跑 `git status --short`。交接前已有 `.gitignore`、`dev-dist/sw.js` 和以下五个源码文件的未提交改动；不要重置或覆盖。`dev-dist` 是开发生成物，不是业务入口。
- `src/three/dollBuilder.ts`：调整脸颊、鼻子、下巴、颈部、腿部和手指；`src/three/proceduralTextures.ts`：重画虹膜、睫毛、腮红和笑容。
- `src/three/hairMeshes.ts`：默认低双卷马尾；`src/three/outfitMeshes.ts`：调整泡泡袖覆盖范围；`src/three/DollhouseViewport.tsx`：调整待机手臂角度。
- 上轮通过类型检查、生产构建和 6 项逻辑测试；检查过桌面 1440×900 和模拟手机 390×844 的默认正面。**不等于美术验收通过**，也未验证真机 iPad、所有动作和搭配。原截图中的草帽背面缺失、发壳接缝、袜口穿模仍需复查。
- 本机 `/Applications/Blender.app` 的应用元数据标示版本 5.3.1，可执行文件存在，但 `blender` 不在当前 PATH。未验证后台启动、`bpy` 或 GLB 导出。仓库中未发现 `.blend`、`.glb` 或 `.gltf` 资产，尚未搭建 Blender 流程。

## 下一会话的第一轮工作

1. 在仓库根目录读 `AGENTS.md` 和本页，打开三视图。先验证本机工具，不要重复安装：

   ```sh
   BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
   "$BLENDER" --version
   "$BLENDER" --background --factory-startup --python-exit-code 1 --python-expr "import bpy; print(bpy.app.version_string)"
   ```

2. 建议在 `scripts/blender/` 建立可重复执行的 `bpy` 脚本，先做头脸、发型与穿基础裙装的全身比例样板。先看正侧背轮廓，再打磨花冠、丝带、刺绣和材质。不要照搬旧模型的球体拼接方法。脚本能辅助制作，不保证自动达到原画品质。
3. 建议将可编辑 `.blend` 放在 `assets/blender/`，用相同尺度、正交相机和中性灯光输出正侧背 PNG 与面部近景，标明是 Blender 渲染。**让用户看图确认方向后**，再扩展服饰和迁移运行时。上述目录是建议，不是现有产物。
4. 样板经过确认后再导出一个 GLB，在独立预览入口对比真实 Three.js 画面；保留旧角色作为回退。不要把 Blender 专属着色节点、毛发或模拟效果当作能原样导出的结果。

## 接入时不能丢的能力

- 运行时仍是面向 5 岁儿童的中文、纯前端、离线可用的 iPad 换装游戏。保留 `src/game/catalog.ts` 的 ID、`wardrobeLogic.ts` 的穿戴互斥与解锁规则、既有存档和相册，不要求玩家安装 Blender。
- 身体、头发、头饰、衣服、鞋和配饰可独立替换；染色主布料与固定金饰、蕾丝应分材质。先验证一件衣服共用骨架、一个配饰挂点、一个眨眼表情，再批量迁移。保持脚底 `y=0`、面朝 `+Z`，检查四周、挥手和转圈时的穿模，以及点击、拍照和换装后的资源释放。
- `vite.config.ts` 的 Workbox 预缓存目前不包含 GLB，单文件上限 5 MiB。接入时决定哪些资产预缓存、哪些按需缓存，并实测首次加载后断网刷新、切换衣服和拍照。不要改动 `DISABLE_HMR` 逻辑。
- 运行 `npm run dev`，按终端实际端口访问 `/?autostart=1`。建议用独立浏览器上下文查看默认穿搭，不要清空用户存档。改动后运行 `npm run lint`、`npm run build`、`npx --yes tsx --test src/game/wardrobeLogic.test.ts`；涉及画面时复查桌面、手机和控制台。最终性能以 iPad 实测为准。

## 可直接贴给新会话

> 先读 AGENTS.md 和 docs/HANDOFF.md，查看根目录 C 版三视图。请验证本机 Blender 后台运行，然后做可编辑的樱花公主样板，先交付可复现脚本、.blend、正侧背渲染和面部近景供我评审。保留现有未提交改动和游戏实现，暂不批量迁移服饰。
