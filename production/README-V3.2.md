# BABEL V3.2 片尾玻璃修订工程

本版从保留的 V3.1 工程生成，针对片尾拼合后的缝隙过窄、断面反光不足，以及参考第483–488帧右侧椭圆反射进行修订。日常编辑请打开 `BABEL_Reconstruction_v3_2.blend`，另存工作副本；V3.1 与 V3 作为历史基线及重建输入保留。

视觉观察、视频播放及检查结果以 `qa/acceptance-v32.md` 和对应报告为准。打包、构建成功不代表画面与参考一致，旧版验收结果不能自动沿用。

## 工程和时间轴

主场景名称保留 `BABEL V3` 前缀，使用 Blender 5.2 LTS / EEVEE。输出2560×1440，制作时间轴25fps、496帧；参考和成片30fps、595帧。参考编号从0开始，制作编号从1开始，映射为 `f=(5*n+3)//6+1`。编码有99次制作帧复用，不等于每个成片帧都有新的运动采样。

插画内部仍为栅格素材；网格、UV、倒角、形态键、材质、灯光、摄像机与关键帧可编辑。动画为确定性的关键帧编排，没有执行应力破坏或刚体碰撞模拟。

## 本轮修改入口

| 内容 | 对象、参数或源码 |
|---|---|
| 拼合后实际间隙 | `FINALE_V3_SHARD_` 的缩放关键帧；`scripts/refine_finale_glass_v32.py` |
| 细微的不同平面和斜角 | 同一批碎片的 `delta_location`、`delta_rotation_euler` 动画 |
| 可反光的真实倒角 | 碎片网格的 `V3.2 • wider optical chamfer` 形态键和玻璃棱边材质 |
| 侧向掠射反光 | `07c • FINALE V3.2 / 侧向断面扫光` 集合的区域灯 |
| 右侧椭圆修正 | `LIGHT • 侧壁柔光` 的 `specular_factor` 动画；`scripts/fix_finale_ellipse_v32.py` |
| 片尾细屑避开镜头近场 | `CG_MICRO_` 的附加位移动画；保留原平移和可见性 |
| 构建和参数记录 | `scripts/build_scene_v32.py`、`qa/build-manifest-v32.json` |

椭圆来自36个隧道圆形区域灯在片尾玻璃上的镜面反射。修正改变的是这些灯在拼合阶段的镜面贡献，保留漫反射、能量和对象可见性；并非将一个残留椭圆物体隐藏。碎片仍是从隧道中接近并归位的同一批实体。缺口仍由实际缺失的玻璃构成，保留女性角色对应的叙事设计。

参数和实际生效时间以构建报告与源码为准。若输出复用V3.1的早段渲染帧，须先核对 `qa/prefix-v32.json` 所证明的范围及源工程哈希；具体帧来源见 `qa/render-provenance-v32.json`。这不影响从保存的V3.2工程重新渲染全片。

## 重新渲染

打开已打包的 `.blend` 不需要外部Python包。在解压后的 `BABEL_V32` 目录执行：

```powershell
./Render-V3.2.ps1 -CheckOnly -PythonPath 'C:\Python314\python.exe'
./Render-V3.2.ps1 -PythonPath 'C:\Python314\python.exe' -Samples 32
```

可用 `-BlenderPath`、`-PythonPath`、`-FFmpegPath` 指定本机工具。启动器默认64采样，每次新建帧目录，渲染当前保存的496帧并编码；它不重新构建或保存工程，也不复用旧版帧缓存。交付成片的实际采样和来源以渲染记录为准。手动修改后应重新渲染与检查。

## 从基线重建

交付包保留V3.1输入和两份V3.2补丁。以下命令选择新文件名，构建脚本会拒绝覆盖现有文件：

```powershell
& 'D:\steam\steamapps\common\Blender\blender.exe' --background --python-exit-code 1 --python scripts/build_scene_v32.py -- --output BABEL_v32_rebuilt.blend
```

不要把修改后的工作副本当作自动构建输出，也不要将V3.2再次当作补丁基线。旧版构建链所用的V3工程及源码也保留在包内；若从空场景重建旧版，请先复制到新的工作目录，避免覆盖历史基线。重新渲染已有V3.2无需运行任何构建脚本。

## 素材和检查范围

沿用用户CG及waifu2x的2560×1440衍生图。开场图层由参考衍生，片尾白发背景含已披露的AI修补；详见 `README-V2.md`。waifu2x程序不随包分发。音轨保留原混合AAC，并非分轨工程。

- `qa/v32-continuity-audit.json`：闭合网格、连续性、材质与资源结构检查。
- `qa/edit-persistence-v32.json`：编辑、保存与重开，具体执行方式以报告为准。
- `qa/portability-v32.json`：在同机独立目录仅复制打包工程，重开渲染390、404、426制作帧；不代表跨系统或显卡测试。
- `qa/video-audit-v32.json`：编码、帧数、完整解码与音轨检查。
- `qa/browser-v32.json`、`qa/browser-v32.png`：实际浏览器播放与关键帧操作证据。
- `qa/acceptance-v32.md`：视觉判断、已完成范围和残余差异。

离线对照：执行 `python scripts/serve_review.py --port 8766`，打开 `http://127.0.0.1:8766/qa/review-v32.html`。服务控制台可能仍打印历史页地址，应使用此处的V3.2链接。

`scripts/package_delivery_v32.py --check-only` 只列出交付文件和缺项。正式打包生成 `manifest-v32.json`，验证ZIP的CRC与逐文件SHA256；文件完整性不代表视觉通过。
