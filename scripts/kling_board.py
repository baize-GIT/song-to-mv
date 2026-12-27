"""将 2–9 张 PNG/JPEG 按顺序排成可灵参考图板，打印每张图的方位。"""

import argparse
import math
import os
import subprocess
from pathlib import Path


SIZES = {"16:9": (3072, 1728), "9:16": (1728, 3072), "1:1": (2400, 2400)}


def build(args):
    count = len(args.images)
    if not 2 <= count <= 9:
        raise ValueError("图板需要 2 至 9 张参考图。单张首帧可直接使用原图。")
    if args.out.suffix.lower() not in {".jpg", ".jpeg"}:
        raise ValueError("输出文件请使用 .jpg 或 .jpeg 扩展名")
    if args.out.exists():
        raise FileExistsError(f"输出已存在，请换一个文件名 {args.out}")

    width, height = SIZES[args.aspect]
    cols = math.ceil(math.sqrt(count))
    if height > width and count == 3:
        cols = 1
    elif height > width:
        cols = math.ceil(count / cols)
    rows = math.ceil(count / cols)
    cell_w, cell_h = width // cols, height // rows
    command = [args.ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-filter_complex_threads", "2"]
    filters = []
    layout = []
    panels = []
    for index, image in enumerate(args.images):
        if not image.is_file() or image.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            raise ValueError(f"需要本地 PNG 或 JPEG 参考图 {image}")
        command.extend(["-f", "image2", "-pattern_type", "none", "-i", str(image.resolve())])
        row, column = divmod(index, cols)
        in_row = min(cols, count - row * cols)
        left = (width - in_row * cell_w) // 2 + column * cell_w
        layout.append(f"{left}_{row * cell_h}")
        panels.append(f"第{row + 1}行左起第{column + 1}张  {image}")
        filters.append(
            f"[{index}:v]scale={cell_w}:{cell_h}:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"format=rgb24,pad={cell_w}:{cell_h}:(ow-iw)/2:(oh-ih)/2:color=0x191919,setsar=1[p{index}]"
        )
    inputs = "".join(f"[p{i}]" for i in range(count))
    filters.append(f"{inputs}xstack=inputs={count}:layout={'|'.join(layout)}:fill=0x191919[out]")
    command.extend([
        "-filter_complex", ";".join(filters), "-map", "[out]", "-frames:v", "1",
        "-c:v", "mjpeg", "-q:v", "2", "-pix_fmt", "yuvj444p", "-f", "image2pipe", "pipe:1",
    ])
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE)
    except FileNotFoundError as error:
        raise ValueError("找不到 FFmpeg，请用 --ffmpeg 或环境变量 FFMPEG 指定可执行文件") from error
    if result.returncode:
        raise ValueError(f"FFmpeg 生成图板失败（退出码 {result.returncode}），请检查上方错误")
    jpeg = result.stdout
    if not jpeg or len(jpeg) > 30_000_000:
        raise ValueError("图板为空或超过 30 MB，请检查输入尺寸和 FFmpeg 输出")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as output:
        output.write(jpeg)
    print(f"{args.out}  {width}×{height}  {len(jpeg):,} bytes")
    print(*panels, sep="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path, help="按图板顺序传入素材")
    parser.add_argument("--out", required=True, type=Path, help="新 JPEG 文件路径")
    parser.add_argument("--aspect", choices=SIZES, default="16:9")
    parser.add_argument("--ffmpeg", default=os.environ.get("FFMPEG") or "ffmpeg")
    try:
        build(parser.parse_args())
    except (OSError, ValueError) as problem:
        parser.error(str(problem))
