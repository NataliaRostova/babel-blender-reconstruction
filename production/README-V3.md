# BABEL V3 修订工程

本版按用户新增的八项反馈重做隧道连续运动、主 CG 实体玻璃与片尾衔接。V2 工程、成片和交付包保留。验收结论与仍有差异的部分以 `qa/acceptance-v3.md` 为准；结构检查不代表像素级一致。

## 工程与时间轴

打开 `BABEL_Reconstruction_v3.blend`。主场景 `BABEL V3` 使用 Blender 5.2 LTS / EEVEE，原生输出2560×1440，25fps、496制作帧。参考视频30fps、595帧，参考帧号从0开始，制作帧号从1开始：`f=(5*n+3)//6+1`。最终编码逐帧使用此映射。

`scripts/build_scene_v3.py` 从空场景重建V3，会覆盖同名V3生成文件；手工编辑请另存。它不覆盖任何V2工程。`config/scene-v3.json` 保存隧道位移速度、滚转、相机水平转向和各CG经过时刻。`scripts/prepare_v3_build.py` 用保留的V2构建器生成隔离的V3构建器与配置，重新执行前应保留对生成文件所作的手工修改。

## 编辑入口

| 内容 | 对象或源码 |
|---|---|
| 隧道运动、方形建筑 | `CTRL_01`轴向位移、`CTRL_02`滚转、`CTRL_03`相机水平转向；构建器及配置 |
| 镜头抖动 | `CTRL_04 • 独立镜头抖动`，原生逐帧关键帧 |
| CG纵深碎片 | `CG_01_SHARD_`至`CG_10_SHARD_`，对应材质的`REPLACE_IMAGE`节点；`rework_tunnel_v3.py` |
| 主CG开裂和飞离 | `HERO_V3_SHARD_`，前后图像面、玻璃断面、倒角、位置及转角关键帧；`rework_opening_v3.py` |
| 人物周围白色粒子 | `HERO_V3_MOTE_`，独立位移、透明径向材质与尺寸关键帧 |
| 隧道烟尘 | `ATMOSPHERE • 三维薄烟空间`，连接至Volume的程序化密度材质 |
| 片尾持续存在的碎片 | `FINALE_V3_SHARD_`与`CTRL • 片尾玻璃在隧道中的连续轨迹`；`rework_finale_v3.py` |
| 片尾前景人物、标志、倒影 | `FINALE_V3_OVERLAY_`，裁切并附着于对应实体碎片，共同移动 |
| 文字 | 独立`TITLE_`场景；主CG文字与开场文字渲染至`assets/titles-v3/`，修改后重新渲染并重载、打包 |

片尾保持同一隧道摄像机，碎片提前存在于空间中。建筑没有在15.2秒被整组隐藏；背景柔亮空气在拼合覆盖画面之后渐显。永久缺口是实际缺失的玻璃，保留用户说明的女性角色死亡叙事含义。

三维动画是确定性的原生关键帧编排，材质用真实表面法线、介电反射与透射；**不声称恢复了原片工程，也不声称使用了刚体碰撞或应力破坏模拟**。

## 素材及验证边界

沿用已处理的用户原CG与waifu2x 2560×1440衍生图。开场图层由参考衍生；片尾白发背景包含之前披露的AI修补。保留原图、处理参数和来源记录，详见`README-V2.md`的素材章节。插画内部仍是栅格图像，碎片网格、UV、材质、摄像机、灯光、文字源和动画可独立编辑。

逐项要求与实测依据：`docs/rework-v3.md`。结构与连续性检查：`qa/v3-continuity-audit.json`。该报告只适用于其中记录的工程SHA256，不代表画面已通过。实际渲染比较与连续播放结果以`qa/acceptance-v3.md`为准。

本轮工程内嵌说明保留生成阶段的“待验收”状态，避免构建脚本自行宣称验收通过；交付报告独立记录后续实际检查。每次手工修改或重新构建后，原验收结论不自动沿用。

## 渲染

在项目根目录运行（可替换为本机Blender路径）：

```powershell
& 'D:\steam\steamapps\common\Blender\blender.exe' --background production/BABEL_Reconstruction_v3.blend --python-exit-code 1 --python production/scripts/render_sequence.py -- --start 1 --end 496 --scale 100 --samples 32 --folder v3-full
& C:\Python314\python.exe production/scripts/encode_video.py --folder v3-full --output BABEL_v3_1440p.mp4
```

渲染读取当前保存的工程，不重建场景。修改工程后请使用新的帧目录，避免混合新旧帧。

也可在解压目录运行 `./Render-V3.ps1 -CheckOnly` 检查依赖，再运行 `./Render-V3.ps1` 渲染。可用 `-BlenderPath`、`-PythonPath`、`-FFmpegPath` 指定本机工具。启动器每次创建新帧目录，不覆盖手工修改的工程。

本轮成片使用32采样；工程和启动器默认64采样用于后续输出。25fps制作帧映射为30fps，包含99次制作帧复用，因此不是每个输出帧都有新的运动采样。原作者工程帧率未知。

打开已打包工程无需安装Python包。重新构建主要使用Blender内置Python；参考分析和比较脚本另需外部Python的 `opencv-python-headless`、`Pillow`、`numpy`。视频编码需FFmpeg。waifu2x工具不随包分发，已处理图像与处理来源记录随包保留。

离线对照：在解压后的 `BABEL_V3` 目录执行 `python scripts/serve_review.py --port 8766`，打开 `http://127.0.0.1:8766/qa/review-v3.html`。服务脚本控制台仍会显示历史V2页地址，应使用这里的V3链接。
