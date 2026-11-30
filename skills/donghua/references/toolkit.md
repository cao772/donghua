# 依镜头选工具

来源为 [Miles Ma 的 18 项资源](https://x.com/miles_mazy/status/2126918076578885771) 和原帖所引的 [Florence 导演手记](https://x.com/i/article/2120190721084862464)。下面按制作决策整理。表内链接指向上游；启用某项时查对应版本的用法、依赖及素材许可。

| 镜头或交付需求 | 可以复用的做法 |
| --- | --- |
| 有参考网页，要重做某段运动 | 依照 [reanimate](https://github.com/NiazMorshed2007/reanimate) 录下触发前后，同尺寸记录实现，在对应时刻比较路径、节奏和终态。 |
| 镜头看起来生硬 | 参考 [motion-design-skill](https://github.com/LottieFiles/motion-design-skill) 拆成起势、主动作、跟随和收稳，再选缓动。 |
| 用户只有风格词 | 从 [mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15) 的样片里选一个接近的方向，把它落成调色、构图、运动三项具体选择。 |
| 艺术解说或让图画动起来 | 用 [huashu-art-motion](https://github.com/alchaincyf/huashu-art-motion) 的笔触与解说思路，把旁白里的变化映射为生长、显影、擦除等动作。 |
| 涂鸦、版画、逐笔绘制 | 参考 [anidoodle](https://github.com/alexgreensh/anidoodle) 组织笔画顺序和纹理，用固定种子让修改前后可以比较。 |
| 产品短片、预告或发布视频 | 参考 [cinetic](https://github.com/Leonxlnx/cinetic) 确定开场意图、转折、落点，并让相邻镜头共享视觉线索。 |
| 现有片子焦点散乱 | 参考 [motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) 审视每拍的主次、留白、字级和切点，优先修影响观众视线的一处。 |
| 公式推演或几何证明 | 用 [Manim Community](https://github.com/ManimCommunity/manim) 维持同一数学对象跨步骤的对应关系，使变化可以追踪。 |
| 三维建模、灯光、相机或角色动作 | 用 [blender-skills](https://github.com/EL4CTEO/blender-skills) 找对应环节的 Blender 脚本，按本机 Blender 版本核对 API。 |
| Three.js 场景里的尾迹、火花或粒子 | 用 [three.quarks](https://github.com/Alchemist0823/three.quarks) 调发射率、速度、寿命和粒径，导出时按固定时间步推进。 |
| React Three Fiber 镜头后期 | 用 [react-postprocessing](https://github.com/pmndrs/react-postprocessing) 针对画面需求加泛光或景深，复核高光和主体边缘。 |
| 用户想自己拖动参数看变化 | 用 [Tweakpane](https://github.com/cocopon/tweakpane) 暴露少数关键参数，如相位、阻尼或光照，并将定稿值写回渲染配置。 |
| 需要手调合成层和关键帧 | 参考 [EffectCraft](https://github.com/storytold/effectcraft) 的图层、效果和合成时间线，约定可编辑工程和成片的交付格式。 |
| 为动作找声音素材 | 用 [Openverse](https://docs.openverse.org/api/) 检索音频，回到原始条目确认文件、用途限制、作者和署名。 |
| 音乐驱动剪辑 | 用 [librosa](https://github.com/librosa/librosa) 提取起音或节拍时间，试听并选择镜头真正要落下的重拍。 |
| 口播字幕与词级同步 | 用 [WhisperX](https://github.com/m-bain/whisperX) 转写并对齐，检查对齐模型的语言支持和缺失时间戳，再排成字幕。 |
| 代码化多镜头视频 | 参考 [Remotion Skills](https://github.com/remotion-dev/skills) 编排 composition、镜头序列与音轨。所有随时间改变的状态从帧号推导。 |
| 编码、合音轨和媒体核验 | 用 [FFmpeg](https://github.com/FFmpeg/FFmpeg) 编码和封装，ffprobe 读回实际视频参数。按目标播放端决定音频、像素格式和透明通道。 |
