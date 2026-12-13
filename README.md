# Wandering Earth 550W / MOSS — Pro Parametric CAD & Interactive WebGL Studio

《流浪地球》**550W / MOSS 便携式量子计算机**工业级参数化 CAD 装配、Blender Cycles 4K 静帧与旋转动画、以及本地离线可交互浏览器棚拍工作台（实时 PBR 光栅 + WebGL2 路径追踪）。

![550W Hero Studio](renders/01_550W_4K_Hero_Studio.png)

## 亮点与实测指标

- **全参数化 B-rep 工业装配**（`src/` → `STEP/moss_550w_pro.step` + `.step.json`）
  - 5 大模块化子装配：`chassis_armor`（主机壳与装甲）、`moss_optics`（MOSS 红眼镜头模组与 OLED 屏）、`handle_rollcage`（提手与防滚架）、`side_latches`（侧锁扣机构）、`rear_cooling_io`（后部散热格栅与 I/O 接口）
  - **173** 个实体、**13** 种 PBR 材质、**7** 个交互关节、**4** 种机构姿态（`rest` / `field_carry` / `stowed_compact` / `service_open`）
  - 几何自检（`checks/check_moss_550w_pro.py`）：187 对包围盒重叠检查 **0 干涉**，根装配体积与子装配之和守恒
- **浏览器交互棚拍（`studio/`）**
  - 零外部 CDN，本地离线运行（`three@0.187.0` + `three-gpu-pathtracer@0.0.27`）
  - **双渲染模式一键切换**：60 FPS 实时光栅 PBR 与 WebGL2 物理路径追踪（面光源柔光箱、物理折射、软阴影、景深点击对焦）
  - 内置 6 预设机位、5 套灯棚、材质检视器、PNG 导出（当前 / 2K / 4K）、转盘旋转与离线 4K 成片画廊
- **Blender Cycles 离线成片（`blender/`、`renders/`）**
  - 3 张 4K（3840×2160）静帧 + 1080p 旋转视频（`renders/550W_MOSS_Cycles_Turntable_1080p.mp4`）

| MOSS 红眼光学微距 | 后部核心散热与接口 |
|---|---|
| ![Macro MOSS Optics](renders/02_550W_4K_Macro_MOSS_Optics.png) | ![Rear Core Engineering](renders/03_550W_4K_Rear_Core_Engineering.png) |

## 快速启动浏览器棚拍

需要 Node.js（用于安装本地前端依赖）与 Python 3.10+：

```bash
git clone https://github.com/Hitchcock-Traveller/wandering-earth-550w.git
cd wandering-earth-550w

# 1. 安装本地前端依赖（Three.js + three-gpu-pathtracer）
cd studio && npm ci && cd ..

# 2. 启动本地离线静态服务
python studio/server.py --port 3246
```

随后浏览器打开 `http://127.0.0.1:3246/`。

> 说明：首次切入「路径追踪」模式时，着色器会在后台预热编译约 20 秒；独立显卡上内部分辨率可达 100%，核显上自动降到 50% 以保交互流畅。

## 目录结构

```text
wandering-earth-550w/
├── src/
│   ├── moss_550w_pro.py        # 根装配入口（导出 STEP / .step.json / GLB）
│   ├── lib/{pro_spec,hardware}.py
│   └── pro/                    # 5 大模块化子装配源码
├── STEP/                       # 根装配与 5 个子装配的 STEP + 材质/关节元数据
├── GLB/                        # 供浏览器棚拍加载的网格资产（高模 321,761 三角面）
├── studio/                     # 离线 WebGL2 交互棚拍工作台（实时光栅 + 路径追踪 + 画廊）
├── blender/                    # Blender 3.6 工程、材质脚本与贴图资源
├── renders/                    # 3×4K Cycles 静帧 PNG + 1080p 旋转 MP4
└── checks/                     # 几何干涉自检与 Playwright E2E 回归脚本
```
