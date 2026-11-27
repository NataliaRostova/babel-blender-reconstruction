# BABEL 可编辑复刻工程

主工程为 `BABEL_Reconstruction.blend`，使用 Blender 5.2.2 LTS / EEVEE。它以原生网格、相机、关键帧、材质和合成节点重建镜头与破碎动画。总体目标是保留参考的构图、节奏和空间转向；隧道中的局部碎片按已采纳的要求近似重建。

本工程不是原片的作者工程，也没有恢复原始 PSD、角色模型或原相机数据。开头与片尾采用分层图片合成，具体范围见下表。不要把“可编辑动画工程”理解为“所有插画内容均可逐笔编辑”。

## 打开与编辑

用 Blender 5.2.2 LTS 打开 `BABEL_Reconstruction.blend`。主场景名称以 `BABEL` 开头；文字源场景以 `TITLE_` 开头。文件内还附有 `START HERE • 编辑说明` 文本。

工程中的 17 张图片、字体和参考混合音轨已打包；编辑与重新打开检查见 `qa/acceptance.md`。保留整个 `production` 目录可同时保留原图副本、脚本、参数和溯源记录。

| 内容 | 可编辑入口 | 边界 |
|---|---|---|
| 隧道整体运动 | `CTRL_01 • 隧道轴向位移 −Y`、`CTRL_02 • 隧道逆时针滚转 Y`、`CTRL_03 • 相机水平转向 Z` | 三个控制器彼此独立；当前路线是已采纳的重建模型 |
| 隧道结构 | `01 • TUNNEL / 三轴控制与建筑` 中网格、材质与灯光 | 框架尺寸、间距和动画可在脚本 / 配置中调整后重建 |
| CG 碎片 | 各 CG / SHARD 对象的位置、旋转、缩放与显隐关键帧 | 每张 CG 保持共同原图 UV；图片内角色绘画仍是平面 JPG |
| 主 CG 与裂纹 | HERO 对象、裂纹曲线、相机和文字对象 | 裂纹及飞散为重建动画，不是源视频的精确拓扑 |
| 开头 | `04b • OPENING / 分层摄影合成` 的晶体背景、透明白花、相机及独立前景花瓣 | 背景与花朵是参考衍生图片；`04a` 保留关闭的原生 3D 备用方案 |
| 开头字幕 | 两个 `TITLE_` 场景中的 `TITLE_TEXT` 字体对象 | 改字后需要重渲染文字贴图并重新载入主场景合成节点 |
| 片尾 | FINALE 碎片、前景角色、标题贴片、倒影、年代尺、裂纹与粒子 | 背景大幅角色画为修补后的平面图；标题和角色剪影也包含源图像素 |
| 后期与画幅 | `COMPOSITE • 微量辉光` 节点组、LETTERBOX 对象 | 可调整辉光和动态黑边；不包含原片的全部后期参数 |

相机以隧道中央为基准。坐标约定为 X 向右、Y 沿初始纵深、Z 向上：隧道沿 −Y 迎面移动并绕 Y 负向滚转，相机绕 Z 正向水平转动，形成正视、右偏、侧视、从左侧重新出现纵深及回望的过程。此约定对应用户采纳的表现方案，不声称是原作者的真实布置。

修改贴图时，在材质中找到 `REPLACE_IMAGE • 替换此处图片` 节点。尽量保持 16:9 图片比例；更换源图不会自动重新划定碎片轮廓。修改单片运动直接编辑对象关键帧即可，不必重新生成整个工程。

## 时间与输出

参考是 1920 × 1080、30 fps、595 帧，时长约 19.833 秒。依据重复帧节奏，制作时间轴采用推断的 25 fps、496 帧；这不是已经获得的原作者帧率。

参考帧编号 `n` 从 0 开始，Blender 帧编号 `f` 从 1 开始：

```text
f = (5 × n + 3) // 6 + 1
```

最终编码脚本按此映射生成 595 帧、30 fps 视频，并复用参考视频的混合 AAC 音轨。完整映射保存在 `qa/frame-map.json`。不要直接把 25 fps 工程改成 30 fps 再渲染，否则关键帧时间会改变。

## 重建与渲染

以下命令在本目录 `production` 中执行。示例使用本机已验证存在的 Blender 路径。其他机器需修改可执行文件路径；编码脚本当前还包含本机 FFmpeg 路径。

先保留手工修改后的工程副本。`build_scene.py` 会从空场景重建并覆盖本目录的 `BABEL_Reconstruction.blend`，不会自动合并手工修改。

```powershell
& 'D:\steam\steamapps\common\Blender\blender.exe' --background --python scripts/build_scene.py -- --scale 100
```

基于当前保存的 `.blend` 渲染，而不重新建场景：

```powershell
& 'D:\steam\steamapps\common\Blender\blender.exe' --background BABEL_Reconstruction.blend --python scripts/render_sequence.py -- --scale 100 --samples 32 --folder revised
python scripts/encode_video.py --folder revised --output BABEL_revised_1080p.mp4
```

渲染脚本会跳过目标文件夹内头尾完整的 PNG，损坏缓存会重渲；编码前校验全部 PNG 块 CRC，遇到输入解码错误立即终止。每次修改后使用新的 `--folder` 名称，避免把旧画面误认为新渲染。只检查某一帧可加 `--start 310 --end 310`，但编码整片需要全部 1–496 帧。

`config/scene.json` 控制随机种子、隧道速度、滚转 / 偏航时刻和 CG 出场顺序。局部裂纹、开头分层、片尾布局等细节在 `scripts/build_scene.py` 中。固定随机种子使几何和局部运动可重复生成。

开头字幕的具体更新流程：切换到相应 `TITLE_` 场景，编辑 `TITLE_TEXT`，以透明 PNG、1920 × 1080 渲染至 `assets/titles/opening-line-1.png` 或 `opening-line-2.png`，然后在主场景合成编辑器重新载入对应图片并打包保存。单独 F12 渲染主场景不会自动重新生成字幕。

## 文件位置

- `deliverables/`：编码视频；以最终验收报告中指定的文件为准，`draft` 文件属于中间稿。
- `assets/`：CG 副本、音轨、字体、衍生图片与字幕贴图。
- `assets/generated-provenance.json`：生成式图片的来源、处理目的、哈希及编辑边界。
- `scripts/`、`config/`：自动化建场景、渲染、编码和参数。
- `knowledge/graph.json`：源视频、用户决策、资产、镜头和验证证据的项目图谱。
- `tools/dependencies.json`、`tools/vendor/`：依赖锁定记录与下载的仓库。
- `docs/research-and-decisions.md`：调研结果与实际技术选择。
- `qa/`：渲染、文件检查和 computer use 验收证据。

## 已知差异与验收状态

局部碎片的形状、轨迹、转速和遮挡并未逐片精确匹配。开头背景及白花是参考衍生的二维分层，透视变化范围有限；片尾角色绘画并非完整源图层。生成式修补可能引入局部绘画差异。字体字形、裂纹细节、景深、粒子及光晕也可能与参考不同。

最终输出为 `deliverables/BABEL_1080p.mp4`：1080p、30 fps、595 帧，15 项视频技术检查通过；音轨编码内容及时间与原片一致。已在 Blender 实际修改相机偏航、另存并重开验证，在对照页播放至结束并检查主要转场。完整证据和可见差异见 `qa/acceptance.md`。这是一版可继续修改的完整重建，不是像素级一致的原作者工程。

用户提供的 CG、参考视频、原混合音轨及其衍生图片仍保留各自来源的权利边界。工具的开源许可不授予这些美术资源新的再分发或商业使用许可。

## 同步对照查看

在工程文件夹运行 `python scripts/serve_review.py`，打开 `http://127.0.0.1:8766/qa/review.html`。左右分别是参考和当前输出，可同步播放、拖动定位、逐帧前后查看。参考副本位于 `assets/reference/EXAMPLE.mp4`。请使用这个支持 HTTP Range 的服务；普通不支持 Range 的服务器会使浏览器无法准确跳帧。
