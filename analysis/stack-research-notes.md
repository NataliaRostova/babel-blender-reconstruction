# 参考 PV：开源工具与自动化路线调研

调研日期：2026-10-19（Asia/Shanghai）。本文件是技术可行性分析，未安装工具、未克隆仓库、未制作或渲染场景。本轮核对了原作者仓库及官方技术资料，并由主代理完成本机只读后台 Python 检查，见 `blender_runtime_probe.json`。

## 结论

建议主工程使用 **Blender + 可重跑的 bpy 脚本 + 独立镜头/动画参数数据 + 合成节点**。将 MCP for Blender 作为实时场景检查和小步修改的连接层，将命令行 Blender 作为批量建场景、出帧和可重复验证的执行层。FFmpeg 负责抽帧、编码、音轨封装和对照素材。Three.js 仅作为可选的浏览器预览/审阅工具，不宜为了实时播放再维护第二套最终画面。

这是一项按画面反推的动效制作工作。MCP 提供操作入口，Cell Fracture 提供几何生成入口；它们都不会自动从参考视频恢复原相机、动画曲线、裂纹拓扑或合成参数。项目是否接近参考，取决于逐镜头测量、可控建模和对齐后的视觉验证。

优先级最高的技术判断：**人物 CG 主裂纹应采用可指定裂纹边界的平面分片与统一原始图像 UV；主要碎片应由关键帧控制。**随机三维破碎和自由刚体模拟可以辅助制造次要碎屑，但不宜决定参考中可辨识的大碎片轮廓与出现时刻。此为本项目工程判断，不是开源项目自身作出的效果承诺。

## 工具核对表

| 工具/项目 | 已核对的一手事实 | 本项目价值 | 采用边界 |
|---|---|---|---|
| Blender / bpy | 官方提供后台模式、Python 脚本执行、指定帧渲染及 Python 异常退出码；Mesh API 能创建面并写入逐 loop UV；支持属性关键帧 | 生成可编辑 `.blend`、场景重建、控制相机与碎片、批量渲染 | 固定 Blender 小版本、渲染器和色彩管理；先以本机实际可用版本做 smoke test |
| ahujasid/mcp-for-blender | 旧 `ahujasid/blender-mcp` 地址重定向到现仓库；当前 main 的 pyproject 标注 2.2.0、Python >=3.10、MIT | 在运行中的 Blender 执行 Python，检查场景和相机/动画画面 | README 的 Blender 3.0+ 是兼容声明，不能等同于已验证本机版本；记录 commit 后才能形成可复现依赖 |
| Cell Fracture | 官方扩展页：0.2.1；2025-03-23 修复 4.3 后的 annotation 问题；兼容标注 Blender 4.2 LTS+；GPL-3.0-or-later；明确标注 limited support | 辅助生成晶体、体积碎块与背景碎屑 | 不作为主 CG 裂纹的必选依赖；先检查薄板破碎、UV、孔洞、法线、重跑稳定性 |
| Three.js | 原作者仓库 MIT；release 页面当前 r186；官方 BufferGeometry 可承载自定义顶点/UV，InstancedMesh 适合重复几何；有 DOF 示例源码 | 浏览器镜头预演、可交互时间轴、重复框架空间 | 不是原生 Blender 编辑工程；透明排序、玻璃、运动模糊、色彩与录制输出仍需另行验证 |
| FFmpeg | 官方 filters 文档提供逐帧 PSNR/SSIM 与对齐要求，命令行支持视频过滤和封装 | 抽帧索引、代理预览、画面对照、最终编码 | 先对齐尺寸、帧时间、像素格式和色彩范围；数值只用于定位误差，不证明动效艺术质量 |

来源：

- [Blender 4.5 命令行参数](https://docs.blender.org/manual/nl/4.5/advanced/command_line/arguments.html)
- [Blender Mesh API](https://docs.blender.org/api/current/bpy.types.Mesh.html?highlight=transform)
- [Blender 属性关键帧 API](https://docs.blender.org/api/4.5/bpy.types.bpy_struct.html)
- [MCP for Blender 原作者仓库](https://github.com/ahujasid/mcp-for-blender)、[pyproject](https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/pyproject.toml)、[MIT LICENSE](https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/LICENSE)
- [Cell Fracture 官方扩展页](https://extensions.blender.org/add-ons/cell-fracture/)
- [Three.js releases](https://github.com/mrdoob/three.js/releases)、[LICENSE](https://raw.githubusercontent.com/mrdoob/three.js/dev/LICENSE)、[BufferGeometry](https://threejs.org/docs/pages/BufferGeometry.html)、[InstancedMesh](https://threejs.org/docs/pages/InstancedMesh.html)、[DOF 示例源码](https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/webgl_postprocessing_dof.html)
- [FFmpeg filters](https://www.ffmpeg.org/ffmpeg-filters.html)、[FFmpeg CLI](https://ffmpeg.org/ffmpeg.html)

## 按效果拆分的实现建议

以下是参考分析所对应的实现设计，尚未在本机完成效果验证。

| 效果 | 首选实现 | 为何有利于精准调整 |
|---|---|---|
| 开头晶体与暗色空间 | 低面数晶体 mesh、分组灯光、发光面/光束、近景碎屑 | 可独立调整轮廓、遮挡、反射高光及各景深层的密度 |
| CG 渐显与遮挡过渡 | 带 CG 的平面、单独遮挡几何、曝光/透明度关键帧 | 分离画面内容与过渡几何，便于核对显露顺序 |
| 裂纹先出现再破碎 | 裂纹线或窄面单独控制显现；主图按同一组边界切片；所有切片使用原图坐标生成 UV | 裂纹与碎片边界一致；静止重组时原图连续；不依赖随机算法碰运气 |
| 贴图碎片飞散 | 每片独立 origin；位置/四元数关键帧；按主、次、背景分组 | 可以按参考逐片修正进入画面的时刻、屏幕位置和转动方向 |
| 重复矩形框架与相机穿行 | 参数化框架阵列/实例；相机 rig 分离位移、朝向和 roll | 先拟合透视与滚转，再处理框架细节；重复空间可整体调整节奏 |
| 景深与运动模糊 | 相机 focus target / f-stop；渲染器 motion blur；必要时分层合成 | 可分别核对焦点位置和运动拖影；避免用统一高斯模糊抹去空间层次 |
| 强光、晕光、色散 | 合成 Glare、曝光与 Lens Distortion 节点；明确每段启停与强度 | 保留可编辑的后期链，并能单独检查“无后期”的几何与相机 |
| 动态黑边与片尾排版 | 固定输出画幅下的独立画面遮罩；标题/裂隙/前后景分层 | 黑边高度、字体、画面边界和光裂隙可以按像素测量 |

UV 的建议约定：在未破碎的原图局部平面上，以统一原始坐标计算 `u=(x-x_min)/width`、`v=(y-y_min)/height`，再赋给每片面角；后续旋转和平移只改变 object transform，不重新投影 UV。若使用图片像素坐标，明确 y 轴翻转；薄片边缘及背面另用材质，避免整张 CG 在侧面被拉伸。此算法是本项目拟定的实现方式，Blender Mesh API 提供所需底层接口。

Blender 官方文档确认相机能以对象或距离设置焦点并用 f-stop 控制景深；Cycles motion blur 的 shutter 以帧为单位，并提醒物理/粒子系统应先烘焙以保证结果一致。EEVEE 文档还说明视口播放的模糊算法比最终渲染简单，因此“视口看起来正确”不能直接算最终模糊验收通过。[Camera](https://docs.blender.org/manual/en/4.4/render/cameras.html)、[Cycles motion blur](https://docs.blender.org/UATEST/manual/en/4.5/render/cycles/render_settings/motion_blur.html)、[EEVEE motion blur](https://docs.blender.org/manual/fr/4.5/render/eevee/render_settings/motion_blur.html)

Glare 可产生光晕/耀光，Lens Distortion 的 dispersion 用于色差。两者只提供后期能力，强度、遮罩与时间曲线仍需拟合参考。[Glare](https://docs.blender.org/manual/en/4.4/compositing/types/filter/glare.html)、[Lens Distortion](https://docs.blender.org/manual/en/4.5/compositing/types/transform/lens_distortion.html)

## 版本与仓库选择

1. **以本机已安装的 Blender 5.2.2 LTS 为首轮验证基线。**本机版本和后台 bpy 已实测，GPU 由 nvidia-smi 确认为 RTX 4060 Laptop GPU、8188 MiB 显存。GPU 渲染尚未实测。资料调研初期曾把 4.5 LTS 列为候选；当前不需要为此降级。5.0 官方发布说明明确移除了多项在 4.5 废弃的合成节点，因此 4.x 示例必须先按已安装版本的 API 核对。[4.5 LTS](https://www.blender.org/releases/4-5/)、[5.0 compositor 变更](https://developer.blender.org/docs/release_notes/5.0/compositor/)
2. **只拉实际采用的仓库/扩展。**MCP for Blender 若用于实时连接，应固定发行版本与 commit；Cell Fracture 只在薄板/晶体验证确有收益后加入。Three.js 若没有浏览器审阅需求，无须再增加一份前端工程。
3. **Cell Fracture 不使用旧总仓库作为新依赖。**旧 `blender/blender-addons` 镜像已于 2025-05-09 archived；历史代码标 GPL-2.0-or-later，而当前扩展页标 GPL-3.0-or-later。应以实际下载包的许可证和 manifest 为准，不能混写。[历史文件与归档信息](https://github.com/blender/blender-addons/blob/main/object_fracture_cell/__init__.py)
4. **不需要编译 Blender 或克隆完整引擎源码。**场景生成、动画、合成与渲染可通过已安装的 Blender 和 bpy 完成。官方也提供可独立安装的 bpy 模块，但本项目需要可打开的 GUI 工程，优先复用 Blender 自带 Python 环境，减少两套运行时差异。[Blender as Python module](https://docs.blender.org/api/main/info_advanced_blender_as_bpy.html)

MCP README 说明其结构是 Blender add-on 内的 socket server 与外部 MCP server；具备执行 Python、场景查询及视觉检查入口。项目中的第三方资产服务与付费生成服务并非本片复刻的必要条件。安装时只启用本地需要的能力，并先检查脚本及配置变更范围；本次调研没有执行 README 中的安装命令。[README](https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/README.md)

许可证记录需保留下载组件的原始 LICENSE。Blender 官方声明软件本身使用 GPL，而生成的图像、视频、`.blend` 等艺术成果不因使用 Blender 自动受其软件 GPL 约束；用户提供 CG 的权属仍按原素材来源处理。[Blender license](https://www.blender.org/about/license/)

## 制作开始前应完成的最小验证

- 运行时：本机 Blender 版本、后台启动、目标渲染后端、指定帧输出、保存并重新打开 `.blend`。
- MCP：连接、读取版本和场景、执行一个临时对象的创建/删除、读取相机帧；将“工具可见”与“连接并执行成功”分别记录。
- 贴图分片：生成几片可控轮廓，未破碎时与原始 CG 对齐；旋转后验证 UV、边缘、背面与遮挡。
- 时间一致性：从任意目标帧直接渲染，与从前向后播放后渲染的结果相同；随机种子固定，采用物理时烘焙缓存。
- 视觉：分别输出无后期、带景深/运动模糊、完整合成三类图，确认误差来自几何/镜头还是后期。
- 编辑性：修改指定 CG、碎片关键帧、相机滚转、标题文本和光强，保存重开后仍能恢复。

版本、后台启动和导入 bpy 已完成只读验证；指定帧渲染、保存重开、MCP、分片效果、时间一致性及编辑验收尚未执行。资料可读、开源、版本声明存在，并不代表 MCP 连通、插件可用、GPU 渲染稳定或 595 帧输出已经通过。

## 未完成/需后续补证

- 本机 Blender 5.2.2 LTS、后台 bpy、FFmpeg/FFprobe 和 GPU 型号已实测。MCP 尚未连接，当前会话没有暴露 Blender 调用工具，插件目录搜索 Blender 未返回结果；此搜索并不穷尽所有第三方集成渠道。
- Cell Fracture 官方扩展页的兼容/许可证信息已通过搜索索引读取；直接打开页面以及源站 raw manifest 返回抓取错误。制作准备时应核对下载包内的 manifest 与 LICENSE。
- 当前 MCP main 版本信息可读，但未锁定发布包、commit 或验证其测试；不应把 main 当稳定锁定依赖。
- Three.js release 与原作者示例可读，但浏览器和硬件兼容未测试；没有理由在验证前宣称与 Blender 最终渲染同质。
- 未从视频反解到真实相机参数或完整裂纹拓扑；这些需要继续逐帧标记/拟合。
- 已列出的开源项目能够降低建场景、执行、抽帧与检查成本；不能证明存在一键、像素级、可编辑的视频逆向复刻工具。
