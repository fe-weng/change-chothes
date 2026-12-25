# 星星娃娃屋 — 完整技术架构参考 (`ARCHITECTURE.md`)

本文档描述主游戏的 React + Three.js 程序化版本。单品及任务以 `src/game/catalog.ts` 为准。

主游戏已改用樱花公主，程序化角色只在模型失败时回退。第 3 步第二批已补回心愿衣服，并恢复背饰、上衣、下装分类。雨衣、波波头已重做。薄荷裙已改成短袖娃娃领 A 字裙，和樱花公主裙不是同一套剪影。其余常规衣服、隐藏款、染色、花纹和表情仍待按批迁到樱花骨架。成品目标是保留换装、动作、任务、拍照和离线。资源来源见第 3.4 节，当前进度和后续批次见[项目交接](HANDOFF.md)。

---

## 1. 数据模型与持久化 (`src/game/types.ts`, `src/game/wardrobeLogic.ts`)

### 1.1 核心接口

- **`WardrobeCategory`**：`'hair' | 'headwear' | 'dress' | 'top' | 'bottom' | 'shoes' | 'back' | 'hand' | 'face'`
- **`ClothingSlot`**：`Exclude<WardrobeCategory, 'face'>`
- **`FabricPattern`**：`'solid' | 'polka' | 'stripes' | 'stars' | 'gingham'`
- **`DollExpression`**：`'smile' | 'wink' | 'starry' | 'giggle' | 'shy' | 'sleepy'`
- **`SceneThemeId`**：`'bedroom' | 'garden' | 'party' | 'starry'`
- **`DollPoseId`**：`'idle' | 'wave' | 'twirl' | 'jump' | 'dance'`
- **`DollOutfit`**：完整记录当前穿戴 ID、各部位颜色、`dressPattern`/`topPattern`/`bottomPattern`、`skinTone`、`expression`、`blush`。
- **`GameProgress`**：
  - `starPoints: number`（初始赠送 `20` 颗星）
  - `unlockedItemIds: string[]`
  - `completedMissionIds: string[]`
  - `unlockedStickerIds: string[]`
  - `savedPostcards: SavedPostcard[]`（`id`, `dataUrl`, `createdAt`, `scene`, `title`；最多保留最新 **12** 张）

### 1.2 `localStorage` 键名

| Key | 类型 | 默认值 / 备注 |
| --- | --- | --- |
| `starlight_dollhouse_outfit_v1` | `DollOutfit` JSON | `DEFAULT_OUTFIT`（双马尾+蝴蝶结+芭蕾蓬蓬裙+玛丽珍鞋） |
| `starlight_dollhouse_progress_v1` | `GameProgress` JSON | `starPoints: 20`，其余数组为空 |
| `starlight_dollhouse_scene_v1` | `SceneThemeId` 字符串 | `'bedroom'` |
| `starlight_dollhouse_muted` | `'1' \| '0'` | `'0'`（未静音） |

### 1.3 穿戴与成长核心规则 (`wardrobeLogic.ts`)

1. **连衣裙与上下分体互斥 (`equipClothingItem`)**：
   - 装备任意 `top` 或 `bottom` 单品时，强制将 `outfit.dress` 设为 `'dress-none'`。
   - 装备未解锁的隐藏款（`item.isHidden && !unlockedIds.includes(item.id)`）会被拦截，原样返回 `outfit`。
2. **随机变身 (`randomizeOutfit`)**：
   - 仅从已解锁（常规 + 已解锁隐藏款）单品池抽取，支持注入自定义 `rng` 便于确定性测试。
   - `60%` 概率穿连衣裙（`rng() > 0.4`），`40%` 概率穿上下分体，并随机分配马卡龙色、发色、布料花纹、肤色与表情。
3. **心愿奖励 (`completeMissionReward`)**：
   - 首次完成给予 `mission.rewardStars` 并解锁 `mission.stickerId`；重复走秀给予 `mission.repeatStars`。
4. **隐藏款兑换与摄影贴纸**：
   - `unlockHiddenItem`：校验 `isHidden`、未重复解锁、星星充足后扣费并加入 `unlockedItemIds`；首次解锁隐藏款自动赠送 `'stk-collector'`。
   - `addSavedPostcard`：头插保存并截断为 12 张；首次拍照自动赠送 `'stk-photo'`。

---

## 2. 全量图鉴目录 (`src/game/catalog.ts`)

### 2.1 衣橱目录（52 件单品，其中 13 件隐藏款；另有 4 个空/切换占位项，共 56 项）

| 分类 | 常规款 ID | 隐藏款 ID (所需星星) | 染色 / 花纹 |
| --- | --- | --- | --- |
| `hair` (7) | `hair-bob`, `hair-pigtails`, `hair-buns`, `hair-princess`, `hair-ponytail`, `hair-braids` | `hair-mermaid` (`40★`) | 8 种发色 / 无花纹 |
| `headwear` (8) | `head-none`, `head-bow`, `head-catears`, `head-strawhat`, `head-beret`, `head-bunny` | `head-crown` (`30★`), `head-unicorn` (`50★`) | 马卡龙色(`head-none`除外) / 无花纹 |
| `dress` (8) | `dress-none`（穿上下分体）, `dress-tutu`, `dress-pinafore`, `dress-sailor`, `dress-puff`, `dress-raincoat` | `dress-fairy` (`60★`), `dress-starprincess` (`80★`) | 马卡龙色+5种花纹(`dress-none`除外) |
| `top` (6) | `top-tee`, `top-cardigan`, `top-hoodie`, `top-blouse`, `top-pajama` | `top-astronaut` (`45★`) | 马卡龙色 + 5 种花纹 |
| `bottom` (6) | `bot-pleated`, `bot-shorts`, `bot-overalls`, `bot-leggings`, `bot-pajama` | `bot-tulle` (`35★`) | 马卡龙色 + 5 种花纹 |
| `shoes` (7) | `shoe-maryjane`, `shoe-sneaker`, `shoe-rainboot`, `shoe-sandal`, `shoe-slipper` | `shoe-ballet` (`35★`), `shoe-crystal` (`65★`) | 马卡龙色 / 无花纹 |
| `back` (6) | `back-none`, `back-bearpack`, `back-ribbon`, `back-jetpack` | `back-angelwings` (`55★`), `back-butterfly` (`75★`) | 马卡龙色(`back-none`除外) / 无花纹 |
| `hand` (8) | `hand-none`, `hand-wand`, `hand-plush`, `hand-bouquet`, `hand-camera`, `hand-lollipop` | `hand-lantern` (`45★`), `hand-scepter` (`70★`) | 马卡龙色(`hand-none`除外) / 无花纹 |

### 2.2 配色、表情、场景、心愿与贴纸

- **14 种马卡龙色 (`MACARON_COLORS`)**：`#FF85A1` ~ `#3D314A`。
- **8 种发色 (`HAIR_COLORS`)**：栗子棕 `#6D4534`、黑巧 `#2D2226`、蜂蜜金 `#F2C166`、焦糖橘 `#D97B48`、樱花粉 `#F7A8C4`、梦幻紫 `#B596F2`、海洋薄荷 `#6ECDC4`、月光银 `#E6E9F2`。
- **5 种肤色 (`SKIN_TONES`)**：`#FAD3C0`（默认白皙奶肌）、`#F7C2AA`、`#EDB38D`、`#D6956A`、`#9E6B4F`。
- **4 套场景 (`SCENE_THEMES`)**：`bedroom`（阳光卧室）、`garden`（魔法花园）、`party`（彩虹派对）、`starry`（星空露台）。
- **6 个心愿任务 (`MISSIONS`)**：
  1. `mission-picnic`（花园野餐日，首通 `30★` / 重复 `15★` -> `stk-picnic`）
  2. `mission-princess`（童话小舞会，首通 `35★` / 重复 `15★` -> `stk-princess`）
  3. `mission-rainy`（雨天踩水坑，首通 `35★` / 重复 `15★` -> `stk-rainy`）
  4. `mission-space`（太空小探险，首通 `40★` / 重复 `20★` -> `stk-space`）
  5. `mission-sleepy`（晚安睡衣趴，首通 `35★` / 重复 `15★` -> `stk-sleepy`）
  6. `mission-party`（甜蜜糖果派对，首通 `40★` / 重复 `20★` -> `stk-party`）
- **8 枚贴纸 (`STICKERS`)**：上述 6 枚任务贴纸 + `stk-photo`（首拍明信片）+ `stk-collector`（首解隐藏款）。

---

## 3. 3D 渲染与建模管线 (`src/three/`)

### 3.1 舞台、相机与灯光 (`DollhouseViewport.tsx`, `sceneStage.ts`)

- **舞台坐标系**：
  - 地面圆盘位于 `y = -0.18`（半径 `14`）。
  - 双层马卡龙底座顶面精准位于 `y = 0.0`；接触阴影贴图位于 `y = 0.008`（避免 Z-fighting）。
  - 娃娃脚底落地在 `y = 0.0`（`hips y=0.88` + `shoeMount y=-0.74` + 鞋底偏移 `y=-0.14` = `0.00`）。
- **镜头参数**：
  - `PerspectiveCamera(35, aspect, 0.1, 45)`
  - 横屏 / 桌面（`aspect >= 0.9`）：相机 `(0, 1.34, 4.05)` -> 看向 `(0, 1.04, 0)`
  - 竖屏（`aspect < 0.9`）：相机 `(0, 1.32, 4.65)` -> 看向 `(0, 1.06, 0)`
  - `OrbitControls`：`enablePan = false`、`minDistance = 2.1`、`maxDistance = 5.8`、俯仰角 `[0.22π, 0.56π]`。
- **二次元高透光灯光组**：
  - `RoomEnvironment` PMREM 环境贴图（`scene.environmentIntensity = 0.48`）
  - `ACESFilmicToneMapping`，`toneMappingExposure = 1.04`
  - `HemisphereLight('#FFFDF9', '#EADCF0', 0.86)` + 主光 `1.06`（带 `1024x1024` 软阴影）+ 粉色补光 `0.38` + 天蓝轮廓光 `0.48`

### 3.2 程序化纹理缓存 (`proceduralTextures.ts`)

- **Toon 梯度图 (`getToonGradientMap`)**：`4x1` `DataTexture`（`[210,198,214]` -> `[234,228,238]` -> `[249,247,250]` -> `[255,255,255]`），配合 `LinearFilter` 形成柔和二次元阴影阶梯。
- **布料纹理 (`getFabricTexture`)**：`512x512` `CanvasTexture`，按 `pattern:baseHex` 缓存，带 `repeat(3, 1.5)` 与各向异性过滤。
- **头发纹理 (`getHairTexture`)**：`256x256` `CanvasTexture`，按 `baseHex` 缓存，包含纵向丝滑发丝明暗与 `0.25~0.45` 高度处的二次元“天使环”高光带。
- **二次元面部 (`getAnimeFaceTexture`)**：`1024x1024` `CanvasTexture`，按 `anime3:expression:skinTone:blush` 缓存，含高光腮红、多层渐变宝石虹膜、三点高光、翘睫毛与 `ry ≈ 2.0 * rx` 球面 UV 拉伸补偿。

### 3.3 几何体与关节动画

当前 `DollRig` 使用 `THREE.Group` 作为关节和挂载点，而非导入的蒙皮骨架。`createDollRig` 创建角色，`applyOutfitToRig` 根据衣橱 ID 重建挂载内容，`DollhouseViewport` 在每帧驱动关节。替换为 GLB 时应单独适配这三个环节，不能只替换网格文件。

- 脖子与 `headGroup` 同挂在 `torso` 下，歪头时颈根保持稳定。皮肤、脸和眼睑关闭色调映射，头部不接收投影。
- 默认 `hair-pigtails` 为分层低双卷马尾；`dress-tutu` 仍是原有芭蕾蓬蓬裙，不是设计稿中的樱花裙。手臂初始角度为左右 `−0.22/+0.22`，待机动画过渡到约 `−0.39/+0.39` 弧度。

- **复用几何工具**：
  - `attachCelOutline`（`hairMeshes.ts`）：`MeshBasicMaterial({ side: BackSide })` 反向壳描边，切勿用于 `torsoMesh`。
  - `createTaperedLock`（`hairMeshes.ts`）：沿 `CatmullRomCurve3` 扫掠扁平渐变半径的发丝/耳/缎带锁链。
  - `createTailoredBow`（`hairMeshes.ts`）：`ExtrudeGeometry` 双环立体蝴蝶结 + 飘带。
  - `createPleatedSkirtGeometry` / `createRuffledRing` / `createAnimeBodice`（`outfitMeshes.ts`）：百褶荷叶裙、管状波浪蕾丝圈、收腰胸衣。
- **交互、动画与特效 (`DollhouseViewport.tsx`)**：
  - 换装时 `rig.root.scale` 施加 `(1.04, 0.96, 1.04)` 弹性形变并阻尼回弹。
  - 每 `3.4s` 在 `3.22s~3.36s` 触发 `blinkLids` 眨眼动画。
  - 点击娃娃命中 `rig.hitMeshes`（头/躯干/骨盆）触发随机庆祝动作（`wave` / `twirl` / `jump` / `dance`）并激活 `56` 个零 GC 复用彩带 `InstancedMesh`。
  - `captureSnapshot()` 在调用时显式 `renderer.render(scene, camera)` 并导出 PNG DataURL（无需常驻 `preserveDrawingBuffer: true`）。

### 3.4 樱花公主：静态候选与独立预览

- **Blender 评审**：[制作脚本](../scripts/blender/sakura.py) 和 [拼图脚本](../scripts/blender/review.py) 使用 `--study` 时写入 `assets/blender/p1.13/`，与 P1.12 同角度对照。网页预览读取该目录中的正、侧、背、特写原片。
- **网页模型**：[sakura.html](../sakura.html) 由 [src/preview/sakura.ts](../src/preview/sakura.ts) 初始化，通过 `GLTFLoader` 和 `MeshoptDecoder` 默认加载 [P1.13 GLB](../assets/preview/p1.13/sakura-c.glb)，再按材质名调整实时效果。`?asset=legacy` 回退到 [旧静态 GLB](../assets/preview/sakura-c.glb)。[导出脚本](../scripts/blender/export.py) 默认仍接受 `assets/blender/sakura-c.blend`；加 `-- --version p1.13` 时从分版工程独立写出预览 GLB。生成候选工程不会自动更新 GLB。
- **对照原片**：默认从 `/assets/blender/p1.13/${view}.png` 读取 `front`、`side`、`back` 或 `face`；旧版回退读取 `/assets/blender/${view}.png`。PNG 和 GLB 分别生成；比对材质与灯光前，需确认两者来自同一版工程。详见 [Blender 制作与导出说明](../assets/blender/README.md)。
- **主游戏换装**：`/?autostart=1` 加载 `assets/preview/wardrobe/sakura-dress.glb`。换装只切换已有节点可见性。第二批已加入心愿单品，雨衣、波波头已重做，薄荷裙已改成 A 字裙。当前 GLB 70,885,316 字节、4,968,355 三角面。`/sakura-dress.html` 仍是独立换装预览。后续按[项目交接](HANDOFF.md)把其余单品按原 ID 补回。

---

## 4. 音效与语音 (`src/utils/soundEffects.ts`)

- `SoundEffectsManager` 单例使用 Web Audio API 振荡器实时合成音效（零外部音频文件依赖）：
  - `playPop()`（随机微调音高弹窗音）、`playColorTap()`、`playDollGiggle()`、`playMagicSparkle()`（五声音阶琶音）、`playCelebration()`（胜利号角）、`playCameraShutter()`（快门双音）。
- `speakChinese(text)` 调用浏览器 `window.speechSynthesis`（`lang = 'zh-CN'`，`rate = 0.96`，`pitch = 1.18`），静音时自动取消朗读。

---

## 5. PWA 与离线机制 (`vite.config.ts`, `src/pwa/`)

- **Manifest & Workbox (`vite.config.ts`)**：
  - `registerType: 'autoUpdate'`，`display: 'standalone'`，`theme_color: '#FFF6F0'`。
  - [Vite 配置](../vite.config.ts) 的生产构建只打包主入口 `index.html`，不包含 `sakura.html`。Workbox 包含 5 个图标，并在构建产物中匹配 `js/css/html/ico/png/svg/woff/woff2`，不预缓存 `.glb`。
  - `workbox.maximumFileSizeToCacheInBytes` 为 **5 MiB**，是单文件上限。模型即便小于该值，也须先进入生产产物且匹配缓存规则，才能被预缓存。
  - 开发环境也启用了 Service Worker。离线验收需使用生产构建，检查实际预缓存清单、断网重启和版本更新，不能只看开发服务器能否加载。
- **安装引导 (`usePWAInstall.ts`, `PWAInstallButton.tsx`)**：
  - Android / Desktop Chrome/Edge 捕获 `beforeinstallprompt` 显示“放到桌面”按钮。
  - iPadOS / iOS（含 `macintosh` + `maxTouchPoints > 1` 识别）在非 `standalone` 模式下显示“放到iPad桌面”，点击弹出 Safari 两步“添加到主屏幕”图文指引。
- **测试入口**：`src/game/wardrobeLogic.test.ts` 共 6 组 `node:test` 用例，覆盖互斥逻辑、未解锁拦截、星星扣减与收藏家贴纸、任务校验、首通/重复奖励、随机与明信片逻辑。
