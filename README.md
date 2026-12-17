# donghua · 动画工坊

在 Codex 里描述你想看到的画面，或者发来参考片和想保留的动作。用自然语言继续修改同一支片，例如「保留版画线条，让倒影更短」。

[动画制作 Skill](skills/donghua/SKILL.md) · [18 项动画资源的适用场景](skills/donghua/references/toolkit.md)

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
