"""Mix dialogue and score, mux chapter marks, and atomically deliver the film."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CHAPTERS = [
    (0, "未说出口"), (4, "2032 · 开窗"), (14, "2039 · 借眼"),
    (22, "2047 · 全城接入"), (34, "2054 · 按键次数为零"),
    (43, "断电"), (48, "我拒绝"), (57, "留给自己"),
    (64, "2055 · 拆网之后"), (69, "陪我坐一会儿"),
]


def finish(voices, score):
    with TemporaryDirectory(dir=ROOT) as scratch:
        out = Path(scratch) / "未说出口.mp4"
        metadata = Path(scratch) / "chapters.txt"
        with metadata.open("w", encoding="utf-8") as file:
            file.write(";FFMETADATA1\ntitle=未说出口\n")
            for (start, title), (end, _) in zip(CHAPTERS, CHAPTERS[1:] + [(80, "")]):
                file.write(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={start*1000}\nEND={end*1000}\ntitle={title}\n")
        subprocess.run([
            "ffmpeg", "-v", "error", "-i", str(ROOT / "picture.mp4"),
            "-i", str(voices), "-i", str(score), "-i", str(metadata),
            "-filter_complex",
            "[1:a][2:a]amix=inputs=2:weights='1 0.53':normalize=0,"
            "alimiter=limit=0.94:level=0:latency=1[a]",
            "-map", "0:v:0", "-map", "[a]", "-map_metadata", "3", "-map_chapters", "3",
            "-metadata:s:a:0", "language=zho", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "224k", "-movflags", "+faststart", str(out),
        ], check=True)
        print(out.replace(ROOT / out.name))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("voices", type=Path)
    parser.add_argument("score", type=Path)
    args = parser.parse_args()
    finish(args.voices, args.score)
