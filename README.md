# donghua · 动画工坊

在 Codex 里描述你想看到的画面，或者发来参考片和想保留的动作。用自然语言继续修改同一支片，例如「保留版画线条，让倒影更短」。

[动画制作 Skill](skills/donghua/SKILL.md) · [18 项动画资源的适用场景](skills/donghua/references/toolkit.md)

## 首支样片《潮印》

米色纸纹上的朱红日轮与深蓝色海浪。日轮升起又落下，波峰和倒影随同一个六秒周期摆动，合成一段无声循环。

[渲染源码](films/tideprint/render.py) 使用 Python 3、Pillow 和提供 libx264 的 FFmpeg。在仓库根目录运行以下命令。成片位于 `films/tideprint/tideprint.mp4`。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow
.venv/bin/python films/tideprint/render.py
```
