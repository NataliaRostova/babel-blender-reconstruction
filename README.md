# BABEL Blender Reconstruction (`V1 → V3.2`)

基于 **Blender 5.2 LTS / EEVEE** 与 **Python (`bpy` / OpenCV / NumPy / Pillow)** 的 **BABEL** 3D 镜头与玻璃破碎动画可编辑复刻工程。本仓库包含完整的参考视频逆向分析脚本、测量报告、场景程序化构建脚本、多版本迭代配置、渲染启动器与项目知识图谱。

> **大文件与可编辑工程包下载**：为保持 Git 仓库轻量易克隆，完整的 V3.2 可编辑交付压缩包（含已打包素材的 `.blend` 工程）及 1440p 成片/对照视频发布在 **[Releases (`v3.2`)](https://github.com/NataliaRostova/babel-blender-reconstruction/releases/tag/v3.2)** 中。

---

## 目录结构

```text
.
├── analysis/                  # 参考视频分析脚本、运动/相机/节拍测量数据与评审图板
│   ├── asset-matching/        # CG 素材特征匹配结果与审阅报告
│   ├── camera-study/          # 隧道透视线检测与相机朝向测量
│   ├── measurement-review/    # 测量复算脚本与校验报告
│   ├── ten-point-review/      # 十项视觉关键点对照图
│   ├── deep-analysis.md       # 第二轮深度分析与制作路线
│   ├── third-analysis.md      # 第三轮精度修正与素材对应
│   └── production-plan.md     # 生产计划与规格说明
└── production/                # Blender 自动化建场景、渲染、编码与交付打包体系
    ├── assets/                # 素材溯源与升清记录（*.json；媒体文件随 Release 交付包分发）
    ├── config/                # 场景与隧道运动参数配置（scene.json / scene-v2.json / scene-v3.json）
    ├── deliverables/          # 交付清单与校验文件（manifest*.json / *.sha256）
    ├── docs/                  # 技术调研、决策与各版本返工/精修记录
    ├── knowledge/             # 项目知识图谱（graph.json）与 V3 修订补丁
    ├── scripts/               # Blender bpy 建场景、光学补丁、渲染、编码与验收打包脚本
    ├── skills/                # 项目复刻工作流说明（reference-motion-reconstruction）
    ├── tools/                 # 依赖锁定与版本记录（dependencies.json）
    ├── Render*.ps1            # 各版本一键检查与渲染编码 PowerShell 启动器
    └── README*.md             # 各版本详细编辑与操作手册（V1 / V2 / V3 / V3.1 / V3.2）
```

---

## 版本演进

| 版本 | 核心定位与改动 | 详细文档 |
|---|---|---|
| **V1** | 初始 1080p 可编辑复刻工程，建立 25 fps（496 帧）→ 30 fps（595 帧）映射、三轴隧道控制器与基础破碎流程 | [production/README.md](production/README.md) |
| **V2** | 升级至 2560×1440（waifu2x 2K 素材）、针对十项视觉问题重构花瓣转场、方形隧道比例、实体碎片厚度、镜头抖动与片尾缺口 | [production/README-V2.md](production/README-V2.md) |
| **V3** | 重做隧道连续运动、主 CG 实体玻璃断面、三维薄烟体积与片尾持续存在的实体碎片衔接 | [production/README-V3.md](production/README-V3.md) |
| **V3.1** | 光学细修：强化主 CG 玻璃断面掠射反光、开裂前亮度/镜面曲线与片尾局部反射光 | [production/README-V3.1.md](production/README-V3.1.md) |
| **V3.2** | 片尾玻璃精修：加宽拼合间隙与光学倒角形态键、增加侧向断面扫光、修正参考 483–488 帧右侧椭圆镜面反射并优化近场细屑 | [production/README-V3.2.md](production/README-V3.2.md) |

---

## GitHub Release 交付物 (`v3.2`)

可在 [v3.2 Release 页面](https://github.com/NataliaRostova/babel-blender-reconstruction/releases/tag/v3.2) 下载以下大型文件：

- `BABEL_v3_2_editable_package.zip`（约 376.6 MB）— V3.2 完整可编辑交付包（含 `BABEL_Reconstruction_v3_2.blend`、V3/V3.1 基线工程、已打包素材与构建/渲染脚本）
- `BABEL_v3_2_editable_package.zip.sha256` — 交付包 SHA-256 校验值
- `BABEL_v3_2_1440p.mp4`（约 30.0 MB）— V3.2 2560×1440 成片输出
- `BABEL_v3_2_comparison_1440p.mp4`（约 65.1 MB）— 与参考视频的 1440p 同步对照视频

---

## 时间轴与复现说明

- **制作时间轴**：`25 fps`、`496` 帧（Blender 帧号 `f` 从 `1` 开始）；**成片/参考容器**：`30 fps`、`595` 帧（参考帧号 `n` 从 `0` 开始）。
- **帧映射公式**：`f = (5 * n + 3) // 6 + 1`（包含 99 次制作帧复用）。
- **运行环境**：
  - 打开已打包的 `.blend` 工程仅需 **Blender 5.2 LTS**。
  - 重新渲染与编码需要 **Blender 5.2 LTS**、**Python 3.11+**、**FFmpeg**。
  - 运行分析与对比脚本另需 `opencv-python-headless`、`numpy`、`Pillow`。

### 渲染已保存的 V3.2 工程

解压 Release 中的 `BABEL_v3_2_editable_package.zip` 后，在 `BABEL_V32` 目录执行：

```powershell
# 检查本机工具路径（不启动渲染）
./Render-V3.2.ps1 -CheckOnly

# 渲染 496 制作帧并编码为 1440p 30fps 视频（可自定义 -BlenderPath / -PythonPath / -FFmpegPath / -Samples）
./Render-V3.2.ps1 -Samples 32
```

### 从 V3.1 基线重建 V3.2 工程

```powershell
blender --background --python-exit-code 1 --python scripts/build_scene_v32.py -- --output BABEL_v32_rebuilt.blend
```

---

## 版权与边界声明

- 本工程为面向学习与技术复刻的可编辑重建项目，并非原片作者工程，不声称恢复原始 PSD、角色模型或原相机数据。
- 原参考视频、CG 插画、混合音轨、衍生图像及字体等第三方美术/媒体资源均保留各自原作者的权利边界，本仓库脚本与文档的公开不授予上述第三方素材任何新的再分发或商业使用许可。
