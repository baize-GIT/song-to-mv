"""检查 MV 分镜的帧区间、提示词与素材，按需核对原曲时间。"""

import argparse
import csv
import json
import os
import subprocess
from fractions import Fraction
from pathlib import Path


NO_PROMPT = {"原片复用", "后期题字", "本地合成"}
OPTIONAL_ASSETS = {"文生视频", "后期题字", "本地合成"}


def nonnegative(value):
    try:
        number = Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("请填写数字或分数") from error
    if number < 0:
        raise argparse.ArgumentTypeError("时间不能为负数")
    return number


def positive(value):
    number = nonnegative(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("必须大于零")
    return number


def audio_duration(path, ffprobe):
    if not path.is_file():
        raise ValueError(f"找不到录音 {path}")
    command = [
        ffprobe, "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=duration,duration_ts,time_base", "-of", "json", str(path.resolve()),
    ]
    try:
        result = subprocess.run(command, capture_output=True)
    except FileNotFoundError as error:
        raise ValueError("找不到 ffprobe，请用 --ffprobe 或环境变量 FFPROBE 指定可执行文件") from error
    if result.returncode:
        raise ValueError(f"ffprobe 读取失败：{result.stderr.decode('utf-8', 'replace').strip()}")
    tracks = json.loads(result.stdout).get("streams", [])
    if not tracks:
        raise ValueError(f"{path} 中没有音轨")
    track = tracks[0]
    if "duration_ts" in track and "time_base" in track:
        return int(track["duration_ts"]) * Fraction(track["time_base"])
    if track.get("duration") not in (None, "N/A"):
        return Fraction(track["duration"])
    raise ValueError("ffprobe 无法确定首条音轨时长，请用已知时长的录音核对")


def references(value, method, shot, root, draft):
    if not value.strip():
        if method in OPTIONAL_ASSETS:
            return []
        if draft:
            print(f"草稿待补：{shot} 缺少参考素材")
            return []
        raise ValueError(f"{shot} 缺少参考素材路径")
    found = []
    for item in value.split("|"):
        name = item.strip()
        if not name:
            raise ValueError(f"{shot} 的素材分隔符旁有空路径")
        asset = (root / name).resolve()
        if not asset.is_file():
            if draft:
                print(f"草稿待补：{shot} 找不到 {name}")
                continue
            raise ValueError(f"{shot} 找不到参考素材 {asset}")
        found.append(asset)
    return found


def check(args):
    required = {"镜号", "入帧", "出帧不含", "参考素材", "画面动作", "制作方式", "完整提示词 A"}
    ids = set()
    assets = set()
    timeline = []
    end = 0
    with args.storyboard.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file, strict=True)
        headers = [name.strip() for name in rows.fieldnames or []]
        if len(headers) != len(set(headers)) or "" in headers:
            raise ValueError("CSV 表头包含重复列或空列名")
        rows.fieldnames = headers
        missing = required.difference(headers)
        if missing:
            raise ValueError("缺列：" + "、".join(sorted(missing)))
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"第 {rows.line_num} 行列数不匹配，请检查 CSV 引号")
            shot = row["镜号"].strip()
            if not shot or shot in ids:
                raise ValueError(f"第 {rows.line_num} 行镜号为空或重复：{shot}")
            ids.add(shot)
            try:
                start = int(row["入帧"])
                stop = int(row["出帧不含"])
            except ValueError as error:
                raise ValueError(f"{shot} 的出入帧需为整数") from error
            if start != end or stop <= start:
                raise ValueError(f"{shot} 应从第 {end} 帧开始并有正时长，实际为 [{start}, {stop})")
            end = stop
            method = row["制作方式"].strip()
            if not method or not row["画面动作"].strip():
                raise ValueError(f"{shot} 缺少制作方式或画面动作")
            if method not in NO_PROMPT and not row["完整提示词 A"].strip():
                raise ValueError(f"{shot} 缺少完整提示词 A")
            assets.update(references(row["参考素材"], method, shot, args.root, args.draft))
            timeline.append((shot, start / args.fps, stop / args.fps))
    if not ids:
        raise ValueError("分镜表为空")
    if args.duration and abs(end - args.duration * args.fps) > Fraction(1, 2):
        raise ValueError(f"总长 {end} 帧，目标约 {float(args.duration * args.fps):.2f} 帧")
    offset = args.audio_start or Fraction(0)
    if args.audio:
        available = audio_duration(args.audio, args.ffprobe)
        if (offset + end / args.fps - available) * args.fps > Fraction(1, 2):
            raise ValueError(f"分镜需要到 {float(offset + end / args.fps):.3f} 秒，首条音轨只有 {float(available):.3f} 秒")
    if args.audio_start is not None or args.audio:
        print("镜号\t片内区间（秒）\t录音区间（秒，出点不含）")
        for shot, start, stop in timeline:
            local = f"{float(start):.3f}–{float(stop):.3f}"
            source = f"{float(start + offset):.3f}–{float(stop + offset):.3f}"
            print(f"{shot}\t{local}\t{source}")
    mode = "草稿" if args.draft else "通过"
    print(f"{mode}：{len(ids)} 镜，{len(assets)} 个素材，{end} 帧，{float(end / args.fps):.3f} 秒")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("storyboard", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="分镜表内素材路径的根目录")
    parser.add_argument("--fps", required=True, type=positive, help="帧率，例如 24 或 30000/1001")
    parser.add_argument("--duration", type=positive, help="目标秒数，允许半帧的量化误差")
    parser.add_argument("--draft", action="store_true", help="草稿模式，仅将缺失素材降为提醒")
    parser.add_argument("--audio-start", type=nonnegative, help="片头对应的录音秒数，输出每镜对照时间")
    parser.add_argument("--audio", type=Path, help="用 ffprobe 检查连续选段是否超出录音首条音轨")
    parser.add_argument("--ffprobe", default=os.environ.get("FFPROBE") or "ffprobe")
    try:
        check(parser.parse_args())
    except (csv.Error, OSError, ValueError) as problem:
        parser.error(str(problem))
