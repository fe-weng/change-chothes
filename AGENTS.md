# AGENTS.md — 星星娃娃屋 (*Starlight Dollhouse*) AI Developer Guide

This document gives AI coding agents the full architectural context, 3D modeling invariants, gameplay rules, and operational guardrails needed to extend or modify **星星娃娃屋** safely without breaking visual quality, iPad responsiveness, or PWA offline behavior.

---

## 1. Project Identity & Design Philosophy

美术迁移请先读 [交接文档](docs/HANDOFF.md) 和 [下一会话说明](docs/NEXT-SESSION.md)。成品目标是主游戏换成樱花公主，并保留换装、动作、任务、拍照和离线。以 C 版樱花公主三视图为准。当前停在第 3 步第二批。雨衣、波波头已重做；薄荷裙已改成短袖娃娃领 A 字裙，不再和樱花裙同款。其余衣服按交接里的批次补回。每套衣服要有自己的剪影，改色是单品自己的功能。下文的几何坐标和建模规则描述现有程序化角色，迁移期间保留该实现作为回退。

- **App Name**: 星星娃娃屋 (*Starlight Dollhouse*)
- **Target Audience**: Primarily a **5-year-old girl on iPad** (landscape & portrait), also responsive on mobile (`390x844`) and desktop (`1440x900`).
- **Visual Direction**: 2.5D **Miracle Nikki / Love Nikki** (*奇迹暖暖*) cute cel-shaded anime doll aesthetic — bright porcelain skin, large jewel-gradient eyes with specular catchlights, tapered anime hair locks, layered ruffled silhouettes, and soft pastel lighting (`MeshToonMaterial` + warm plum inverted-hull cel outlines).
- **Language & Tone**: Simplified Chinese (`zh-CN`), warm, playful, large touch targets (`min-h-[44px]`+), zero dark/scary/noisy telemetry UI.
- **Runtime Model**: **100% client-side offline-capable React + Three.js PWA**. All persistence lives in `localStorage`. No backend server, auth, database, or external AI API calls are used (ignore unused starter dependencies like `express`, `dotenv`, `@google/genai` in `package.json`).

---

## 2. Essential Commands

Run from the repository root containing `package.json`:

```bash
# Development server (port 3000; HMR controlled by DISABLE_HMR env var)
npm run dev

# TypeScript typecheck
npm run lint          # runs: tsc --noEmit

# Production Vite + Workbox PWA build
npm run build         # runs: vite build

# Pure game-logic unit tests (node:test via tsx)
npx --yes tsx --test src/game/wardrobeLogic.test.ts
```

### Browser / Visual Verification Tips
- Pass `?autostart=1` to skip `TitleScreen` and open directly in the active dressing room (`document.body.dataset.state` switches between `'title'` and `'playing'`).
- Key test hooks in DOM:
  - `[data-start="true"]` on `TitleScreen` start button.
  - `[data-testid="dollhouse-3d-canvas"]` on the WebGL viewport container.
  - `[data-testid="star-balance"]` on the star counter pill.
- In headless Chromium / software WebGL (`SwiftShader`, `llvmpipe`, `softpipe`), `DollhouseViewport.tsx` automatically switches to throttled `gl.fenceSync` rendering (`pixelRatio = 1`, shadows & antialiasing disabled) so screenshots and tests do not hang.

---

## 3. Repository Structure

```text
├── AGENTS.md                        # You are here — AI agent onboarding & invariants
├── README.md                        # Human/overview entrypoint
├── docs/ARCHITECTURE.md             # Full data schemas, catalog IDs & 3D specs
├── index.html                       # zh-CN SEO/iOS PWA meta tags + Google Fonts (Fredoka, Nunito)
├── metadata.json                    # App name & description metadata
├── package.json                     # Dependencies (React 19, Vite 8, Tailwind 4, Three 0.187, vite-plugin-pwa 2)
├── vite.config.ts                   # VitePWA manifest/workbox (5 MiB limit) + DISABLE_HMR handling
├── public/                          # PWA icons (icon.svg, apple-touch-icon.png, pwa-*.png)
└── src/
    ├── main.tsx                     # React root mount
    ├── index.css                    # Tailwind v4 import + global non-scrolling root + .dollhouse-scroll
    ├── App.tsx                      # Root state, HUD, modals, localStorage sync, ?autostart=1
    ├── components/
    │   ├── TitleScreen.tsx          # Custom SVG emblem + Start button + stats summary
    │   ├── WardrobePanel.tsx        # 9-tab wardrobe drawer, color swatches, 5 fabric patterns, face/skin tab
    │   ├── MissionsModal.tsx        # 6 dress-up missions, live requirement checklist, TTS voice trigger
    │   ├── CollectionModal.tsx      # 2-tab modal: Sticker album (8) + Hidden item vault (13)
    │   ├── AlbumModal.tsx           # Saved PNG postcard gallery (max 12), download & delete
    │   └── UnlockModal.tsx          # Hidden item confirmation / star deficit redirect to missions
    ├── game/
    │   ├── types.ts                 # All TypeScript interfaces & slot/theme/expression unions
    │   ├── catalog.ts               # All items, palettes, expressions, scenes, missions, stickers, DEFAULT_OUTFIT
    │   ├── wardrobeLogic.ts         # Pure state transitions (equip, unlock, mission eval, randomize) + localStorage I/O
    │   └── wardrobeLogic.test.ts    # node:test suite covering pure logic
    ├── pwa/
    │   ├── usePWAInstall.ts         # beforeinstallprompt + standalone + iOS/iPadOS detection
    │   ├── PWAInstallButton.tsx     # Direct install CTA or Safari "Add to Home Screen" guide modal
    │   └── OfflineIndicator.tsx     # Non-intrusive offline status badge
    ├── three/
    │   ├── DollhouseViewport.tsx    # WebGL lifecycle, camera/OrbitControls, poses, blink, confetti, snapshot
    │   ├── dollBuilder.ts           # Miracle Nikki anime rig hierarchy, joint mounts, outfit application
    │   ├── hairMeshes.ts            # attachCelOutline, createTaperedLock, createTailoredBow, 7 hairs, 7 headwears
    │   ├── outfitMeshes.ts          # Dress, top, bottom, shoe, back, hand 3D builders + sleeve articulation
    │   ├── proceduralTextures.ts    # 4-step toon gradient, 512px fabric, 256px hair angel-ring, 1024px anime face
    │   └── sceneStage.ts            # Macaron pedestal (y=0.0), contact shadow, 4 themed 3D stages
    └── utils/
        └── soundEffects.ts          # Web Audio API synth SFX + zh-CN SpeechSynthesis voiceover
```

---

## 4. Critical 3D Rig & Modeling Invariants

Breaking these geometric or material conventions causes floating feet, detached sleeves, texture squashing, or cel-outline artifacts.

### 4.1 Coordinate System & Proportions (`src/three/dollBuilder.ts`, `src/three/sceneStage.ts`)
The doll is an articulated ~4-head anime figure standing flush on the macaron pedestal at **`y = 0.0`**:

| Rig Node / Mount | Parent | Local Position `(x, y, z)` | Notes |
| --- | --- | --- | --- |
| `hips` | `root` | `(0, 0.88, 0)` | World hip center height |
| `leftLegPivot` / `rightLegPivot` | `hips` | `(±0.072, 0, 0)` | Leg `LatheGeometry` runs `y = 0` down to `-0.77` |
| `leftShoeMount` / `rightShoeMount` | `*LegPivot` | `(0, -0.74, 0.018)` | Shoe soles MUST sit at local `y = -0.14` (`0.88 - 0.74 - 0.14 = 0.00`) |
| `bottomMount` | `hips` | `(0, 0.04, 0)` | Skirts/pants mount here (`y = 0.92` world) |
| `torso` | `hips` | `(0, 0.04, 0)` | Slim waist `r=0.116 @ y=0.12`, chest `r=0.134 @ y=0.28`, neck base `r=0.046 @ y=0.455` |
| `topMount` / `dressMount` | `torso` | `(0, 0, 0)` | Bodice/dress attach directly to `torso` |
| `backMount` | `torso` | `(0, 0.28, -0.13)` | Wings, backpacks, bows (`-Z` is behind the doll) |
| `leftArmPivot` / `rightArmPivot` | `torso` | `(±0.148, 0.39, 0)` | Default `rotation.z = ∓0.22`; holds `left/rightUpperSleeveMount` |
| `leftElbowPivot` / `rightElbowPivot` | `*ArmPivot` | `(0, -0.22, 0)` | Default `rotation.x = -0.26 / -0.44`; holds `left/rightForearmSleeveMount` |
| `handMount` | `rightElbowPivot` | `(0, -0.20, 0.02)` | Handheld props always attach to the right forearm |
| `headGroup` | `torso` | `(0, 0.48, 0)` | Head + blink lids; neck is a sibling under torso at the same origin |
| `hairMount` / `headwearMount` | `headGroup` | `(0, 0.295, 0)` | Centered on `headMesh` (`SphereGeometry(0.255)` scaled `(0.96, 1.02, 0.93)`) |
| `blinkLids` | `headGroup` | `(±0.082, 0.268, 0.228)` | `visible = false` except during periodic 3.4s blink |
| Stage pedestal top | `stage.group` | `y = 0.0` | Floor is at `y = -0.18`; contact shadow plane at `y = 0.008` |

### 4.2 Must-Follow 3D Rules
1. **Never attach `attachCelOutline` to `torsoMesh`**: Uniformly scaling the torso lathe mesh from its bottom origin creates triangular "shoulder-fin" spikes poking out above dress necklines. Keep cel outlines on head, neck, limbs, and hair locks instead.
2. **Sleeves must use `OutfitMeshBundle` mounts**: Do **not** put sleeves inside `torsoGroup`. Return `leftUpperSleeve`, `rightUpperSleeve`, `leftForearmSleeve`, `rightForearmSleeve` on `OutfitMeshBundle` so `applyOutfitToRig` mounts them to arm/elbow pivots and they bend during `wave`, `twirl`, `jump`, and `dance` animations.
3. **Cel-Shading Materials & Bright Lighting**:
   - Use `MeshToonMaterial` with `getToonGradientMap()` (bright 4-step lavender-porcelain ramp `[210,198,214]` -> `[255,255,255]`) so skin and pastel fabrics never render murky grey.
   - Reserve `MeshPhysicalMaterial` / `MeshStandardMaterial` intentionally for glossy accents: crystal shoes, pearls, vinyl raincoat (`dress-raincoat`), butterfly wings (`back-butterfly`), metallic crowns/bells, and handheld gems.
   - For patterned fabrics (`makeToonFabricMat`), pass `color: 0xffffff` with `map: getFabricTexture(...)` (and `side: THREE.DoubleSide` for skirts/ruffles).
4. **Equirectangular Face Canvas Aspect (`getAnimeFaceTexture`)**:
   - `headMesh` uses `SphereGeometry(0.255, 48, 36, -Math.PI / 2, Math.PI * 2)` so horizontal `+Z` center is `cx = 512` on the `1024x1024` canvas.
   - On UV spheres, horizontal angular scale is ~`0.5x` vertical scale. Draw eyes, irises, and mouth curves with **`ry ≈ 2.0 * rx`** (e.g., sclera `rx=30, ry=64`) so they project circular rather than horizontally squashed.
5. **Prevent Bald Gaps Between Anime Bangs**:
   - `createAnimeHairBase` renders a continuous inner `fringeCurtain` sphere slice behind `createTaperedLock` strands. Always build new hairstyles on top of `createAnimeHairBase(...)` (or preserve a continuous fringe curtain).
6. **Avoid Stretched Pattern UVs on Small Collars/Trim**:
   - Use a solid `MeshToonMaterial` (`collarMat` / `laceMat`) on flat or narrow collar flaps (e.g., sailor collar `backFlap`, lapels, cuffs) rather than patterned `mat`, which stretches UVs awkwardly on box/extrude parts.
7. **Memory & WebGL Context Discipline**:
   - `DollhouseViewport.tsx` mounts the `WebGLRenderer` **once** (`useEffect(..., [])`) and syncs `outfit`, `sceneTheme`, and `activePose` via refs/incremental effects.
   - `applyOutfitToRig` uses `clearGroup()` to dispose old geometries & materials on mount groups before attaching new clothing meshes. Cached textures in `proceduralTextures.ts` (`patternCache`, `faceCache`, `hairCache`) are shared and reused—do not dispose them inside `clearGroup()`. (Note: `clearGroup()` currently disposes materials, not cached `CanvasTexture`s; never call `texture.dispose()` on cached textures.)

---

## 5. Gameplay & State Rules (`src/game/`)

- **Categories (`WARDROBE_CATEGORIES`)**: `hair`, `headwear`, `dress`, `top`, `bottom`, `shoes`, `back`, `hand`, `face`.
- **Two-Piece vs Dress Mutual Exclusion**:
  - In `equipClothingItem()`, equipping any `top` or `bottom` item automatically sets `dress = 'dress-none'`.
  - Selecting `'dress-none'` lets the doll wear `top` + `bottom`. Selecting any real dress keeps `top`/`bottom` values preserved in `DollOutfit` state, while `applyOutfitToRig()` renders `dressMount` whenever `outfit.dress !== 'dress-none'`.
- **Hidden Items & Economy**:
  - Starter balance in `createInitialProgress()` is **`20★`**.
  - Locked items (`isHidden: true`) cannot be equipped via `equipClothingItem()` until `item.id` is in `progress.unlockedItemIds`.
  - Unlocking any first hidden item automatically awards sticker `'stk-collector'`.
  - Capturing the first postcard awards `'stk-photo'` (and `savedPostcards` is capped at the latest **12** entries to stay well under `localStorage` limits).
  - Completing a mission awards `rewardStars` + `mission.stickerId` on first clear, and `repeatStars` on subsequent clears.
- **Persistent `localStorage` Keys**:
  - `starlight_dollhouse_outfit_v1` (`DollOutfit`)
  - `starlight_dollhouse_progress_v1` (`GameProgress`)
  - `starlight_dollhouse_scene_v1` (`SceneThemeId`: `'bedroom' | 'garden' | 'party' | 'starry'`)
  - `starlight_dollhouse_muted` (`'1' | '0'`)

---

## 6. Extension Playbooks

### A. Adding a New Dress / Top / Bottom / Shoe / Back / Hand Item
1. **Catalog (`src/game/catalog.ts`)**: Add a `WardrobeItem` entry to `WARDROBE_ITEMS` under the matching section comment. Pick unique `id` prefixed by slot (`hair-*`, `head-*`, `dress-*`, `top-*`, `bot-*`, `shoe-*`, `back-*`, `hand-*`), set `supportsColor`, `supportsPattern`, `tags`, and optional `isHidden: true, unlockCost: number`.
2. **3D Mesh (`src/three/outfitMeshes.ts` or `src/three/hairMeshes.ts`)**:
   - Add an `else if (id === '...')` branch in the corresponding builder (`buildHairMesh`, `buildHeadwearMesh`, `buildDressMesh`, `buildTopMesh`, `buildBottomMesh`, `buildShoeMesh`, `buildBackMesh`, `buildHandMesh`).
   - Fit bodice/bottom radii around the torso (`waist ~0.125`, `chest ~0.144`) and attach any sleeves to `leftUpperSleeve` / `rightUpperSleeve` / `leftForearmSleeve` / `rightForearmSleeve`.
   - For shoes, align sole bottom at local `y = -0.14`.
3. **Tests (`src/game/wardrobeLogic.test.ts`)**: If adding hidden items or mission tags, add assertions verifying `equipClothingItem`, `unlockHiddenItem`, or `evaluateMission`.

### B. Adding a New Mission or Sticker
1. Add the `StickerItem` to `STICKERS` in `src/game/catalog.ts`.
2. Add the `DressUpMission` to `MISSIONS` referencing `stickerId`, `recommendedScene`, child-friendly `speechText` (read aloud via `soundFX.speakChinese`), and `requirements` callbacks.

### C. Modifying UI / Modals
- Remember to keep `CollectionModal` tab state synced with `initialTab` when opened (`useEffect` on `[isOpen, initialTab]`).
- Never place `backdrop-filter: blur(...)` overlays directly over the WebGL canvas (hurts software/mobile GPU compositing; use solid/translucent `#FFFDF9/95` instead).
- Preserve `min-h-[40px]`/`44px` touch targets and compact mobile HUD labels (`sm:inline` progressive labels on `<sm` viewports).

---

## 7. Build, Vite & PWA Constraints

- **HMR Disabled**: `vite.config.ts` intentionally disables HMR and file watching when `DISABLE_HMR=true`. **Do not modify those lines.**
- **Workbox Size Cap**: `vite.config.ts` sets `workbox.maximumFileSizeToCacheInBytes: 5 * 1024 * 1024` because the Three.js production bundle exceeds Workbox's default 2 MiB limit. Keep this >= 5 MiB.
- **No `window.alert` / `window.open`**: Use in-app modals/toasts (`toastMsg` in `App.tsx`) and anchor download (`AlbumModal.tsx`).
- **Verification before finishing any change**: Always run `npm run lint`, `npm run build`, and `npx --yes tsx --test src/game/wardrobeLogic.test.ts`; if UI or 3D meshes changed, visually inspect the running app on desktop + mobile with `?autostart=1` and check for zero console errors.
