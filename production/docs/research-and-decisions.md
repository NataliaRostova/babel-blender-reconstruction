# 技术调研与制作决策

本记录于 2026-10-21 整理。详细调研及当时的一手来源见项目根目录的 `analysis/stack-research-notes.md`。该早期文件中的“尚未制作 / 尚未安装”描述属于历史阶段状态；当前使用情况以本记录和 `tools/dependencies.json` 为准。

## 实际采用的组合

采用 **Blender 5.2.2 LTS + bpy 自动建场景 + EEVEE 渲染 + FFmpeg 编码 + 原生应用 computer use 验收**。Python / OpenCV / NumPy / Pillow 用于抽帧、图像分析和证据整理。建模与动画保存在 `.blend` 原生对象中，配置和脚本保存制作规则。

MCP for Blender 可作为实时操作连接层，但本次会话没有可用的 Blender MCP 调用入口。用户允许自主选择合适技术栈，因此使用本机 Blender 自带的 bpy 执行建场景及渲染，并通过实际 Blender UI 检查编辑操作。没有把“下载 MCP 仓库”描述为“已连通 MCP”。

| 模块 | 实际技术 | 选择理由 / 边界 |
|---|---|---|
| 晶体与白花开头 | 图片分层、相机关键帧、透明材质、独立花瓣几何 | 原生程序晶体备用方案保留，但最终采用分层合成改善材质与构图还原；图片仍是平面内容 |
| 主 CG 裂纹与飞散 | 统一 UV 的平面切片、曲线裂纹、对象关键帧 | 破碎前保持原图连续，动画可逐片修改；不依赖不可控的自由刚体演算 |
| 隧道与转向 | 原生网格、三个独立控制器、参数化关键帧 | 将迎面运动、环境滚转及相机水平转向分开编辑 |
| 隧道 CG 群 | 固定种子的多边形切片、全局父级运动和局部动画 | 总体空间效果优先，局部碎片按已采纳的近似要求处理 |
| 片尾 | 修补背景、独立剪影 / 标题贴片、年代尺、裂纹、拼合动画 | 缺少原始完整图层，明确保留平面美术内容限制 |
| 文字与合成 | 原生字体场景、透明 PNG、合成节点辉光、动态黑边 | 字体内容可改；字幕预合成图片需在修改后重新渲染 |
| 输出与对照 | FFmpeg、固定帧映射、双视频审阅页面 | 统一时长和帧率；数值检查不能替代正常速度观看 |
| 项目记忆 | 项目内 node-link JSON 图谱、制作技能文档 | 分开记录观测、采纳模型和实测结果，避免把推测当源数据 |

## 开源项目筛选与获取

1. **Blender / bpy：实际采用。** Mesh API、关键帧、相机与命令行渲染满足本工程需要。5.x 合成节点接口按本机运行时核对，未直接照搬 4.x 示例。[Mesh API](https://docs.blender.org/api/current/bpy.types.Mesh.html)、[命令行参数](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html)、[Blender 5.0 合成变更](https://developer.blender.org/docs/release_notes/5.0/compositor/)
2. **MCP for Blender：已下载、未执行或安装。** 原作者仓库为 [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender)。锁定 commit `5a3618fccb2d982d0dd61e7a1879912c3100073b`，目录 `tools/vendor/mcp-for-blender-5a3618f`。Git 传输失败后使用 GitHub API archive 获取，归档 SHA-256 为 `b0fd779ba92ae73a9ed0300c59002294e59d54e9a767ac57ad1f3bd0f1f69752`。许可为仓库 MIT；保留原 LICENSE。没有启用该仓库的远程资产或生成服务。
3. **Cell Fracture：研究后未采用。** 官方扩展能辅助体积碎块生成，但主 CG 需要统一 UV、特定时序和可控边界，本项目自建平面切片更直接。未安装扩展，也不声称已在本机通过兼容测试。[官方扩展页](https://extensions.blender.org/add-ons/cell-fracture/)
4. **Three.js：研究后未用于最终场景。** 其几何与实例能力适合实时预演；本工程需要原生 Blender 编辑和一致的最终渲染，维护第二套 3D 场景收益有限。审阅页仅播放现成视频，不构成另一个渲染器。[原作者仓库](https://github.com/mrdoob/three.js)、[BufferGeometry](https://threejs.org/docs/pages/BufferGeometry.html)
5. **FFmpeg：实际采用本机版本。** 用于原音轨提取、帧序列编码和视频封装。图像比较必须先对齐时间、尺寸与颜色；SSIM 等统计不能证明视觉制作完成。[官方 CLI 文档](https://ffmpeg.org/ffmpeg.html)、[filters 文档](https://ffmpeg.org/ffmpeg-filters.html)

下载的文档与依赖摘要位于 `tools/`。没有编译 Blender，没有为了形式上的“安装齐全”额外引入全部候选项目。

## 美术来源与生成式处理

11 张用户提供 JPG 作为 CG 来源，其副本及哈希进入项目资产记录。开头缺少可直接用的独立晶体背景和透明白花图层；片尾缺少完整源图层，因此使用内置图像生成工具对参考单帧做删除、修补及透明分离。三个输出的详细记录见 `assets/generated-provenance.json`。

这些输出是参考衍生素材，不是从视频中恢复的原 PSD 或模型。原参考视频没有作为完整视频贴到最终场景上。可编辑的镜头、碎片、遮挡、动画和后期与这些平面素材分别存储。

实际用于片尾布局的单帧来源为参考第 510 帧（零起点）。另行研究 / 下载的官方横幅和复刻活动宣传图构图不同，没有作为当前最终背景。图片来源记录保留在 `assets/finale/sources.json`；网络来源不等同于开放美术许可。

## 技能与图谱

项目技能 `reference-motion-reconstruction` 已保存为全局技能，并在 `skills/reference-motion-reconstruction/SKILL.md` 保留项目副本。它要求分别记录观察证据、采纳的重建模型及测试结果，并明确平面插画的编辑边界。

`knowledge/graph.json` 在制作前建立初始约束，关联参考、用户决策、采用的运动模型、镜头、CG 与运行验证。最终视觉、UI 编辑、文件完整性检查由主制作流程补充实证；状态为 pending 的节点不能理解为验收通过。

## 许可与验证边界

Blender 使用 GPL，但其生成的艺术成果并不因使用 Blender 自动受软件 GPL 约束；具体参见 [Blender 许可说明](https://www.blender.org/about/license/)。MCP 仓库 MIT、其他候选项目各自的软件许可证也不改变用户提供 CG、参考视频、字体或音轨的权利归属。

已完成的基础运行验证记录于 `qa/runtime.json`。最终整片播放、转场检查、实际参数修改与保存重开、编码规格和资源打包等结果由主制作流程写入 `qa/acceptance.md`，本文件不提前宣称通过。
