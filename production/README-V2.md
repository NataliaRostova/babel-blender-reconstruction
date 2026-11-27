# BABEL V2 可编辑重建工程

交付入口使用 `BABEL_Reconstruction_v2_delivery.blend`，与本轮成片对应。工作目录中的 `BABEL_Reconstruction_v2.blend` 在渲染后有后续保存，已原样保留，不随本交付包混用；交付过程没有覆盖这份后续修改。

入口是 `BABEL_Reconstruction_v2_delivery.blend`，使用 Blender 5.2 LTS / EEVEE。本轮成片为 `deliverables/BABEL_v2_1440p.mp4`：2560×1440、30 fps、595 帧。工程已完成本轮修订、技术检查与实际对照；**视觉上仍有明显差异，尚不能称为像素级一致**。十项问题的修正结果、Computer Use 验收范围和专业反馈见 `qa/acceptance-v2.md`；15 个实际编码帧对照见 `qa/comparison-v2-1.jpg` 至 `comparison-v2-3.jpg`。

V1 的视觉还原程度已被用户否决。旧版报告只能说明旧文件当时的检查历史，不能证明 V2 合格。技术检查、素材升清、封闭几何或物理材质节点均不能单独证明最终观感符合原片。

## 打开和编辑

用 Blender 5.2 LTS 打开 V2 文件，选择名称以 `BABEL V2` 开头的主场景。动画由原生对象、网格、UV、相机、材质、灯光、关键帧和合成节点组成。工程会打包使用的图片、字体与音轨；具体是否全部打包，应读取与当前工程 SHA256 对应的 `qa/rework-v2-audit.json`。

相机基础路线仍采用已确认的重建模型：隧道沿 −Y 迎面移动、绕 Y 负向滚转；相机绕 Z 正向水平转动，表现正视、向右偏转、侧视、从左侧重新出现纵深及回望。CTRL_04 增加独立的小幅位移与转动。该路线是采纳的表现方案，不是恢复的原作者相机数据。

| 内容 | 编辑入口 | 对应本轮要求 |
|---|---|---|
| 开头推进 | `CAM • Opening` 的位置曲线，晶体背景与白花的独立图层 | 问题 1：固定焦距朝场景推进，调整接近幅度与显露节奏 |
| 花瓣转场 | `WIPE_CLUSTER_`、`WIPE_V2_PETAL_` 对象、薄壳材质和关键帧 | 问题 2：小型弯曲薄瓣、多簇、错峰穿行，校对参考 140–170 帧 |
| 主 CG 玻璃 | `HERO_V2_SHARD_`、各自子边线，`TITLE_3` 文字源场景 | 问题 3：不规则切分，文字与图像共享 UV 和位移 |
| 隧道比例 | `ARCH` 网格；`config/scene-v2.json` 的 `half_width`、`half_height` | 问题 4：接近正方形，不为容纳整幅 CG 拉宽建筑 |
| CG 空间碎片 | 每组 `CG_01` 至 `CG_10` 下的 `SHARD` 对象 | 问题 5：制作目标每组 144 块，真实厚度、前后深度差、独立倾角和运动 |
| 抖动与细屑 | `CTRL_04 • 独立镜头抖动`、`CG_MICRO_`、玻璃反射条形灯 | 问题 6 及补充：制作目标 980 块带 CG 图像的微屑，具有体积和角度相关反光 |
| 2K 图像与输出 | `assets/cg-2k/`、材质图像节点、主场景渲染设置 | 问题 7：先升清素材，再原生渲染 2560×1440 |
| 组装反光 | `FINALE v2 • 组装反射光`、片尾玻璃涂层、合成辉光 | 问题 8：光照随片面姿态变化，配合组装期灯光能量曲线 |
| 片尾女性白发 | `assets/finale/background-repaired-v2-2x.png` 与图像材质 | 问题 9：修复误补衣料的白发区域，保留修复来源和原始版本 |
| 归位接缝和缺口 | `FINALE_SHARD_` 与各自子对象 `FINALE_EDGE_` | 问题 10：同一切分用于飞入、归位和最终边界；中心保留真实缺失区域 |

“每组 144 块”“980 微屑”和片尾 162 块是这版可调整的制作参数，不是从原片恢复的精确数量。各碎片使用共同原图坐标，但本身有前后表面、侧面和倒角。介电材质与真实灯光参与反射；位移和旋转仍是可重复的关键帧编排，**不是刚体碰撞或应力破坏求解**。它们最终是否形成足够密集、细小、自然的空间观感，需要看连续画面。

替换 CG 时找到对应材质的 `REPLACE_IMAGE` 图像节点，保持原图比例可延续 UV 对应。更换图片不会自动重新设计裂片轮廓。可直接修改单片关键帧，不必重新生成整个场景。片尾的暗边应随父碎片一起修改，避免重新加入一层独立随机裂纹。

## 素材来源与编辑边界

- `assets/cg/`：用户提供的 11 张原始 1280×720 CG 副本。`assets/cg-2k/` 是用户本机 waifu2x 处理的 2560×1440 衍生 PNG，来源、参数和哈希见该目录的 `provenance.json`。升清不会恢复已丢失的真实笔触。
- 开头晶簇背景和透明白花：由参考帧衍生的图片，位置、层次、透明度和运动可编辑，插画内部仍是平面像素。其升清说明见 `assets/opening/upscale-provenance.json`。
- 片尾白发背景：AI 局部修图及其 waifu2x 衍生图，**不是找回的原稿或 PSD**。生成内容仍可能偏离发丝、脸部和衣料的原画细节。前景剪影、BABEL 标题、倒影由参考静帧裁切投影成独立对象，也不是原始源图层。
- `assets/finale/reference-static-plate.png` 与 `assets/reference/EXAMPLE.mp4` 保留对照来源；旧修补图保留用于溯源。生成式处理的记录在 `assets/generated-provenance.json`。
- 音轨是原参考视频的混合 AAC，不是分轨音乐与音效工程。年代尺和文字含原生几何/字体对象；标题贴图需要在修改文字后更新。

用户说明的“中心破口代表女性角色死亡”作为叙事约束保留；不能把该缺口补回一张完整图，也不能用白色形状替代实际缺失的玻璃。此含义来自用户提供的剧情信息。

## 时间和字幕

参考视频为 30 fps、595 帧；制作时间轴依据重复帧节奏采用推断的 25 fps、496 帧。原作者工程帧率未知。参考帧从 0 开始，Blender 帧从 1 开始：

```text
Blender 帧 f = (5 × 参考帧 n + 3) // 6 + 1
```

不要直接把工程时间轴改为 30 fps；编码脚本会按映射生成 595 帧。开头两个 `TITLE_` 场景及主 CG 的 `TITLE_3` 场景保存原生可改文字。改字后把相应场景以透明 PNG、2560×1440 渲染到原路径，再重新载入主场景引用的图片并重新打包保存：开头在 `assets/titles-v2/`，主 CG 在 `assets/titles/hero-lines-v2.png`。仅渲染主场景不会自动更新文字贴图。

## 渲染当前保存的工程

命令在包含本 README 的目录执行。需要外部 Blender、Python 3.11 或更新版本和 FFmpeg；运行时不会随项目压缩包附带。默认路径对应当前 Windows 机器，换机器时传入本机路径。渲染和编码只需要 Python 标准库；可选的重新升清需要 Pillow，视频检查中的独立解码分支需要 OpenCV 和 NumPy。先检查路径而不启动渲染：

```powershell
.\Render-V2.ps1 -CheckOnly
```

原生 1440p 渲染：

```powershell
.\Render-V2.ps1 -BlenderPath 'C:\Apps\Blender\blender.exe' -PythonPath 'python' -FFmpegPath 'C:\Apps\ffmpeg\ffmpeg.exe' -Scale 100 -Samples 64
```

启动器读取当前保存的 `BABEL_Reconstruction_v2_delivery.blend`，为每次运行新建带时间戳的帧目录和输出视频，不重建或覆盖手工编辑的工程。低于 100 的 `Scale` 只适合预览。若需检查单帧，可直接运行：

```powershell
& 'C:\Apps\Blender\blender.exe' --background BABEL_Reconstruction_v2_delivery.blend --python-exit-code 1 --python scripts/render_sequence.py -- --start 310 --end 310 --scale 100 --samples 64 --folder v2-single-check
```

完整编码需要 1–496 帧全部存在。编码脚本检查 PNG 块 CRC 并在解码错误时终止；修改工程后使用新的帧目录，防止新旧画面混用。

## 从脚本重建

重建会从空场景覆盖同名 V2 工程，不会合并手工编辑；先另存需要保留的副本。

```powershell
& 'C:\Apps\Blender\blender.exe' --background --python-exit-code 1 --python scripts/build_scene_v2.py -- --scale 100
```

基础参数在 `config/scene-v2.json`，开头/主 CG、隧道、片尾分别由 `rework_opening.py`、`rework_tunnel.py`、`rework_finale.py` 构造。构建器还会应用 `refine_v2_petals.py` 和 `refine_v2_hero_separation.py` 的视觉修正。当前包括510片花瓣、94片主CG裂片、1440片隧道CG和980微屑、162片片尾玻璃。脚本以自身位置查找项目资产，搬迁时保留整个目录结构。预处理后的图片已保存；正常重建不需要重新运行 waifu2x 或连接图像生成服务。

## 对照、证据和打包

```powershell
python scripts/serve_review.py
```

在浏览器打开 `http://127.0.0.1:8766/qa/review-v2.html`，同步观看原片和 V2。该服务支持 HTTP Range，可逐帧定位。视频尚未生成或路径不正确时，页面的加载失败不应被当作播放完成。

`validate_rework_v2.py` 只读检查保存的工程结构；`validate_video_v2.py` 检查编码视频。报告必须与对应文件的 SHA256 一致。实际浏览器播放、关键帧、白发局部对照与原生 Blender 编辑持久化的覆盖范围，分别记录在本轮报告中。几何检查通过不能替代视觉评价。`make_comparison_v2.py` 是可选 QA 脚本，需要 OpenCV 与 Pillow；成片渲染本身不需要这两个库。UI编辑持久化报告使用的测试副本不随交付包提供，该历史测试脚本也不随包提供。

`scripts/package_delivery_v2.py --check-only` 仅列出当前可打包内容及缺失文件，不生成压缩包。真正打包时会保留 V2 工程、媒体、原图与衍生图、相对目录源代码、配置、文档、技能和已存在证据；排除旧版工程/视频、测试工程、探针和渲染缓存。ZIP 内 `manifest-v2.json` 记录每个文件的相对路径、大小与 SHA256；ZIP 旁有整体哈希。

```powershell
python scripts/package_delivery_v2.py --verify deliverables/BABEL_v2_editable_package.zip
```

校验压缩包只证明字节完整性，不证明换路径后的 Blender 行为或视觉质量。项目图谱中的 V1 节点作为历史保留，旧工程和旧成片不随 V2 包重复提供。研究用仓库的说明和许可保留在 `tools/vendor/`，运行本工程不需要安装 BlenderMCP。具体未达成之处以本轮实际质量报告为准。
