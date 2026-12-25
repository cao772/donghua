# donghua · 动画工坊

在 Codex 里描述你想看到的画面，或者发来参考片和想保留的动作。用自然语言继续修改同一支片，例如「保留版画线条，让倒影更短」。

[动画制作 Skill](skills/donghua/SKILL.md) · [18 项动画资源的适用场景](skills/donghua/references/toolkit.md)

## 《试击 07》 · 两回合人形机器人动作试验

07 号走近测力靶，握拳、转髋、出拳。第 120 帧拳面接触，靶垫压缩，滑台回弹。Blender 工程包含 2,968 个角色网格、167 根骨骼和两套 UV。脚步、电机、破空与重击音效由 Sound 生成。

[第一回合 · 直拳击靶](films/striker) · [第二回合 · 闪避反击](films/striker/combo) · [三视图](films/striker/assets/M07.png) · [击靶画面](films/striker/assets/strike.png)

## 《未说出口》 · 80 秒科幻短片

林遥为失语的母亲做了一个会说话的盒子。二十二年后，盒子用林遥的声音替她同意了一件事。按键次数为零。

[故事与未来时间线](films/unsaid/时间线.md) · [动画工程](films/unsaid) · [中文对白与时间码](films/unsaid/lines.json)

病房在 Blender 5.3 中建模，Three.js 负责机位、开关动作、城市、神经信号与机器核心。配乐和拟音由 NumPy 合成，中文配音在本机使用 [Kokoro 1.1 中文多语模型](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-int8-multi-lang-v1_1.tar.bz2)。点云采样的通用面部网格来自 [MediaPipe canonical face model](https://github.com/google-ai-edge/mediapipe/blob/ad9cf0119012e8f851f9f0f0ef5e8b6ca0040be4/mediapipe/modules/face_geometry/data/canonical_face_model.obj)，随附 [Apache 2.0 许可](films/unsaid/mediapipe-license.txt)。

在 macOS 上使用 Node.js、Chrome、FFmpeg 和 Python 3.11。进入 `films/unsaid`，将模型解压到当前目录的 `kokoro-int8-multi-lang-v1_1`。已包含渲染所需的 GLB。修改病房模型时，可先用 Blender 在后台执行 `window.py`，重新生成项目与 GLB。

```sh
npm ci
npm run render
python3.11 -m venv .venv
.venv/bin/python -m pip install numpy scipy soundfile sherpa-onnx==2.0.4
.venv/bin/python -c "from score import render_audio; render_audio('score.wav')"
.venv/bin/python voices.py kokoro-int8-multi-lang-v1_1 voices.wav
.venv/bin/python finish.py voices.wav score.wav
```

成片为 `未说出口.mp4`。查看关键镜头时，可用 `node render.mjs 11.8 31.5 52 74.3` 将指定时刻输出到临时目录。

## 《收到》 · 10 秒有声预演

礁石上的机器人打出两短一长的灯语。远处有一颗星照着闪了三次。等它游近，机器人才看清那是鲸的眼睛。

[本地渲染](films/received/render.py) 使用 [ImageGen 首帧](films/received/first-frame.png) 作为背景，三维星鲸的脊柱、双鳍和尾叶由程序驱动。音轨由 NumPy 合成。运行环境需要 Python 3、OpenGL 3.3 和带 libx264 的 FFmpeg。成片位于 `films/received/received-preview.mp4`。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy Pillow moderngl
.venv/bin/python films/received/render.py
```

[可灵 4.5 Preview 分镜与声音提示词](films/received/kling.txt) 和 [首帧提示词](films/received/首帧提示词.txt) 可用于同一故事的图生视频试拍。macOS 上的 [登录入口](films/received/登录可灵.command) 通过 Node.js 和可灵官方国内站 CLI 启动授权。

## 首支样片《潮印》

米色纸纹上的朱红日轮与深蓝色海浪。日轮升起又落下，波峰和倒影随同一个六秒周期摆动，合成一段无声循环。

[渲染源码](films/tideprint/render.py) 使用 Python 3、Pillow 和提供 libx264 的 FFmpeg。在仓库根目录运行以下命令。成片位于 `films/tideprint/tideprint.mp4`。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow
.venv/bin/python films/tideprint/render.py
```
