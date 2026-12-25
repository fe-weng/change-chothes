# 星星娃娃屋 (*Starlight Dollhouse*)

专为 5 岁小女孩打造的 **3D 电子娃娃屋换装 PWA 应用**（主要面向 iPad 与移动端触屏体验，同时兼容桌面浏览器）。人物采用 **奇迹暖暖风格二次元 2.5D 卡通渲染（Cel-Shading）**，支持自由换装、马卡龙染色与布料花纹、表情肤色切换、主题心愿走秀、贴纸收集、隐藏款解锁、明信片拍照相册与离线畅玩。

---

## 美术升级进度

**当前任务：把主游戏做成可换装、可动作的樱花公主，并保留任务、拍照和离线。** `/sakura.html` 仍可用于 P1.13 静态对照和旧版回退。现在停在第 3 步第二批：心愿衣服已补回，雨衣和波波头已重做，薄荷裙已改成短袖娃娃领 A 字裙。其余常规衣服、隐藏款和染色表情还没做完。完整顺序见[项目交接](docs/HANDOFF.md)。

P1.13 工程与渲染图已提交。制作步骤见 [Blender 说明](assets/blender/README.md)。

运行 `npm run dev` 后可打开这些入口，均无需安装 Blender：

- `/?autostart=1`：主游戏，默认樱花公主，可换第一批和第二批衣服并做动作。`/?autostart=1&sakuraFallback=1` 强制回到程序化角色。
- `/sakura.html`：开发用独立预览，默认同版对照 [P1.13 GLB](assets/preview/p1.13/sakura-c.glb) 与 [P1.13 原片](assets/blender/p1.13/front.png)；`/sakura.html?asset=legacy` 回退到[旧静态 GLB](assets/preview/sakura-c.glb) 和根目录渲染图。该页不包含完整换装，也不随主游戏发布。
- `/sakura-dress.html`：第 2 步换装与动作预览。同一角色可切换樱花裙 / 薄荷裙、短发、便鞋和花束，并可呼吸、挥手、转圈、跳跃，不替换主游戏。

## 核心功能

- **3D 二次元换装舞台**：基于 Three.js 构建 4 头身萌系娃娃骨架与马卡龙多层展示台，支持 360° 拖拽旋转、缩放、点击娃娃互动跳舞/撒花、自然眨眼与 4 套可切换 3D 场景（阳光卧室、魔法花园、彩虹派对、星空露台）。
- **丰富衣橱分类（目录仍保留原 9 大类；主游戏目前只露出已能穿上樱花公主的单品）**：
  - 发型（7 款，含 1 隐藏款）+ 8 种发色
  - 头饰（7 款 + 无头饰，含 2 隐藏款）
  - 连衣裙（7 款 + 上下分体开关，含 2 隐藏款）
  - 上衣（6 款，含 1 隐藏款）与下装（6 款，含 1 隐藏款），支持 14 种马卡龙色与 5 种程序化布料花纹（纯色 / 波点 / 条纹 / 星光 / 格纹）
  - 鞋子（7 款，含 2 隐藏款）
  - 背饰（5 款 + 无背饰，含 2 隐藏款）
  - 手持物（7 款 + 空手，含 2 隐藏款）
  - 表情肤色（6 种手绘二次元表情、5 种肤色、腮红开关）
- **魔法心愿与贴纸系统**：6 个带中文语音朗读（Web Speech API）的走秀任务，完成可赚取星星积分并解锁 8 枚纪念贴纸；积分可在“隐藏款宝库”兑换 13 件隐藏单品。
- **穿搭明信片相册**：一键截取 3D 画布生成 PNG 明信片（最多保留最近 12 张于本地 `localStorage`），支持预览与下载。
- **PWA 离线支持**：基于 `vite-plugin-pwa` + Workbox，支持 iPad Safari “添加到主屏幕”引导与 Chrome/Edge 一键安装、离线提示条。

---

## 技术栈

- **前端框架**：React 19 + TypeScript + Vite 8 + Tailwind CSS v4
- **3D 引擎**：Three.js (`^0.187.0`)、`OrbitControls`、`RoomEnvironment`
- **图标与音频**：`lucide-react`、Web Audio API 合成音效 + `speechSynthesis` (`zh-CN`)
- **PWA**：`vite-plugin-pwa` (`^2.0.0`)
- **单测**：Node.js 内置 `node:test`（通过 `tsx` 运行）

---

## 本地开发与验证

```bash
# 安装依赖
npm install

# 启动开发服务器（http://localhost:3000）
npm run dev

# TypeScript 类型检查
npm run lint

# 运行核心换装与任务逻辑单元测试
npx --yes tsx --test src/game/wardrobeLogic.test.ts

# 构建生产包与 Service Worker
npm run build
```

> 调试快捷参数：访问 `http://localhost:3000/?autostart=1` 可跳过标题页直接进入换装主舞台。
>
> 生产构建只打包主游戏，Workbox 未预缓存 GLB。构建和逻辑测试通过不代表独立预览、iPad 真机或断网重启已通过验收。

## GitHub Pages

仓库 Settings → Pages → Source 选 **GitHub Actions**。之后可以在 Actions 里手动运行 **Deploy GitHub Pages**，或把 `main` 推上去自动构建。发布地址是 `https://fe-weng.github.io/change-chothes/`。工作流会用 `/change-chothes/` 作为资源前缀；本地 `npm run dev` 和默认 `npm run build` 仍走 `/`。

---

## 目录速览

```text
├── AGENTS.md                 # 给 AI 开发者的架构约定、3D 建模坐标规范与扩展手册
├── docs/ARCHITECTURE.md      # 完整数据结构、衣橱全量清单、渲染管线与存储说明
├── docs/HANDOFF.md           # 樱花公主成品目标、迁移顺序与验收条件
├── assets/blender/           # 根目录工程与渲染图，另有本地分版候选
├── assets/preview/           # 网页静态 GLB 与历史光影对照图
├── scripts/blender/          # 建模、拼图与导出脚本
├── sakura.html               # 独立预览的开发入口
├── vite.config.ts            # Vite 与 PWA Manifest / Workbox 配置
├── public/                   # PWA 图标资源
└── src/
    ├── App.tsx               # 主状态调度、HUD、弹窗与本地持久化
    ├── components/           # 标题页、衣橱面板、心愿/收藏/相册/解锁弹窗
    ├── game/                 # 类型定义、全量图鉴目录、纯逻辑函数与单元测试
    ├── preview/              # 独立预览的加载、材质与交互
    ├── pwa/                  # 安装检测 Hook、安装引导与离线提示组件
    ├── three/                # 3D 舞台、二次元娃娃骨架、发型/服饰建模与程序化贴图
    └── utils/                # 合成音效与中文语音朗读管理
```

---

## 文档导航

- **继续美术迁移**：先读[项目交接](docs/HANDOFF.md)，再按 [Blender 制作与导出说明](assets/blender/README.md)选择操作。
- **想让 AI 模型继续开发或修改模型/UI**：请先阅读根目录的 [`AGENTS.md`](./AGENTS.md)。
- **想了解所有单品 ID、星星数值、3D 坐标与存储格式**：请查阅 [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)。
