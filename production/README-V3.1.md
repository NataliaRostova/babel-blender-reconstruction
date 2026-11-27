# BABEL V3.1 光学细修工程

V3.1 基于保留的 V3 工程，集中调整主 CG 玻璃断面、开裂前的图像亮度与镜面反光，以及片尾拼合时的局部反射和强光衰减。V3 工程作为构建输入和对照基线保留，不应直接手改。日常编辑请打开 `BABEL_Reconstruction_v3_1.blend`，另存自己的工作副本。

视觉差异、连续播放和技术检查以 `qa/acceptance-v31.md` 及其中引用的实际报告为准；本说明不自行宣称验收通过。V3 的验收记录不能自动证明 V3.1 的状态。

## 工程与时间轴

主场景名称以 `BABEL V3` 开头，使用 Blender 5.2 LTS / EEVEE，输出为 2560×1440。制作时间轴为 25fps、496 帧；参考与成片为 30fps、595 帧。参考帧号从 0 开始，制作帧号从 1 开始，映射为 `f=(5*n+3)//6+1`。编码包含 99 次制作帧复用，因此并非每个成片帧都具有新的运动采样。原片的制作工程帧率未知。

插画内容仍是栅格素材。碎片网格、UV、前后表面、玻璃断面、倒角、灯光、摄像机、文字源和关键帧可独立编辑。玻璃反射来自实体几何、法线及介电材质，运动采用确定性的关键帧编排，没有执行刚体碰撞或应力破坏模拟。

## 本版编辑入口

| 内容 | 对象、材质或脚本 |
|---|---|
| 主 CG 碎片与断面 | `HERO_V3_SHARD_`、`HERO V3 • 可见玻璃断面` |
| 开裂前图像亮度与镜面反射 | `HERO V3 • 图像玻璃夹层` 的发光、镜面与涂层关键帧 |
| 主 CG 棱边掠射灯 | `03c • HERO V3.1 / 断面掠射反光` 集合 |
| 主 CG 光学补丁 | `scripts/refine_hero_optics_v31.py` |
| 片尾实体碎片与永久缺口 | `FINALE_V3_SHARD_`；缺口来自实际缺失的玻璃区域 |
| 片尾局部反射光 | `07b • FINALE V3.1 / 局部实体反射光` 集合 |
| 片尾光学补丁 | `scripts/refine_finale_optics_v31.py` |
| 隧道运动与相机转向 | `CTRL_01`、`CTRL_02`、`CTRL_03` 和 `config/scene-v3.json` |
| 镜头抖动、纵深碎屑、烟尘 | `CTRL_04`、`CG_01_SHARD_` 至 `CG_10_SHARD_`、`ATMOSPHERE • 三维薄烟空间` |

其他 V3 编辑入口和八项修订依据保留在 `README-V3.md` 与 `docs/rework-v3.md`。片尾仍使用同一隧道摄像机，碎片预先存在于空间中；女性角色处的永久缺口保留原片的叙事设计。

## 重新渲染

打开已打包的 `.blend` 无需安装外部 Python 包。使用 `Render-V3.1.ps1` 可渲染当前保存的工程，再调用 FFmpeg 编码；启动器不会重新构建或保存 Blender 工程，每次创建新的帧目录，避免混用旧帧。

在解压后的 `BABEL_V31` 目录执行：

```powershell
./Render-V3.1.ps1 -CheckOnly -PythonPath 'C:\Python314\python.exe'
./Render-V3.1.ps1 -PythonPath 'C:\Python314\python.exe' -Samples 32
```

可用 `-BlenderPath`、`-PythonPath`、`-FFmpegPath` 指定本机工具，启动器默认 64 采样。本轮输出使用 32 采样，实际设置和工程哈希见 `qa/render-provenance-v31.json`。手改工程后请重新渲染与验收，旧报告不自动适用。

## 从基线重建

交付包有意包含 `BABEL_Reconstruction_v3.blend`，它是 V3.1 两份补丁的构建输入。`scripts/build_scene_v31.py` 从这个输入应用主 CG 和片尾补丁，并另存 V3.1 工程。不要用 V3.1 工程再次作为补丁输入，也不要将自己的手改文件放在自动生成文件的位置。

从解压目录运行：

```powershell
& 'D:\steam\steamapps\common\Blender\blender.exe' --background --python-exit-code 1 --python scripts/build_scene_v31.py -- --output BABEL_v31_rebuilt.blend
```

该命令选择新的输出名；V3.1 构建脚本会拒绝覆盖输入或已存在的输出。包内的旧版 `build_scene_v3.py`、`prepare_v3_build.py` 是保留的源码，它们会生成或覆盖 V3 文件。若要从空场景重建 V3，请先将整个包复制到新的工作目录，避免改动此基线。渲染已有 V3.1 工程不需要运行这些构建脚本。

## 素材与验证范围

沿用用户提供的 CG 及 waifu2x 生成的 2560×1440 衍生图，保留原图和处理记录。开场图层由参考衍生；片尾白发背景包含已披露的 AI 修补。来源与限制见 `README-V2.md`，waifu2x 程序本身不随包分发。

`qa/v31-continuity-audit.json` 检查实体网格、连续性、素材打包等结构；`qa/video-audit-v31.json` 检查编码、解码和帧数；`qa/portability-v31.json` 检查在同一台电脑的独立目录仅用已打包工程渲染三个诊断帧。编辑持久化测试见 `qa/edit-persistence-v31.json`，具体操作方式以报告为准。它们均不能单独证明画面像素级一致，也不是跨系统或跨显卡验证。实际浏览器操作依据见 `qa/browser-v31.json`；视觉判断及残余差异见 `qa/acceptance-v31.md`。

离线对照：在 `BABEL_V31` 目录执行 `python scripts/serve_review.py --port 8766`，打开 `http://127.0.0.1:8766/qa/review-v31.html`。服务程序可能仍显示历史页地址，应使用这里的 V3.1 链接。

`scripts/package_delivery_v31.py --check-only` 只列出交付文件与缺项；正式打包会拒绝缺少必需文件的情况，生成 `manifest-v31.json` 并校验 ZIP 的 CRC 和逐文件 SHA256。打包完整不等于视觉通过。
