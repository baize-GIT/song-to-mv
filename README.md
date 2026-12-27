# Song to MV

把一段录音编排成原创动画 MV 的 Codex 技能。你可以只要一张角色设定图、一份能改的分镜表，也可以用可灵制作 480p 样片，剪完再交给 Codex 补片头、片尾和转场。

![《纸船》分镜时间轴。24 fps，0–48 帧离开台阶，48–120 帧穿过窗光，120–192 帧漂向石桥。](examples/timeline.svg)

《纸船》用了三个镜头。雨滴把纸船推离石阶，船尾划开窗光，最后一镜拉远，船沿着倒影漂向桥洞。图中每格的宽度对应镜头时长。打开 [分镜 CSV](examples/storyboard.csv) 可以看到每一镜的首帧、动作、完整提示词和剪辑点。

## 安装

在 Codex 中发送这句话即可安装到个人技能目录。

~~~text
请把 https://github.com/baize-GIT/song-to-mv 仓库根目录作为名为 song-to-mv 的 Codex 技能安装。
~~~

也可以用 Git 安装。使用默认个人目录时，在 PowerShell、macOS 或 Linux 终端执行以下命令。如果设置了 `CODEX_HOME`，改用该目录下的 `skills/song-to-mv`。

~~~sh
git clone https://github.com/baize-GIT/song-to-mv.git "$HOME/.codex/skills/song-to-mv"
~~~

在新对话里输入 `$song-to-mv`。安装目录下应能直接看到 [SKILL.md](SKILL.md)。

## 从手头已有的素材开始

| 想做的事 | 可以直接发给 Codex 的请求 |
| --- | --- |
| 从试听做设定 | `$song-to-mv 听这段录音，设计一个原创角色和两个关键场景。先交参考图。` |
| 只做分镜 | `$song-to-mv 用附件第 42.5 到 50.5 秒，24 fps，做竖屏三镜分镜，给我 Markdown 和 CSV。` |
| 只准备可灵输入 | `$song-to-mv 用定稿图拼一张 16:9 图板，按镜头写出可灵提示词，到这里停。` |
| 接手精剪 | `$song-to-mv 用我刚上传的剪辑，在前 3 秒加歌名，尾镜接回开场的水面，保留原音轨。` |

完整流程先交样片供你剪辑调整。发回精剪或指定定稿版本后，技能按这一版的时间线收尾。

## 本地试跑《纸船》

在仓库根目录运行下面的命令。分镜检查只用 Python 3 标准库，建议 Python 3.10 或更新版本。系统使用 `python3` 命令时，将下文的 `python` 换成 `python3`。

~~~sh
python -X utf8 scripts/check_shots.py examples/storyboard.csv --fps 24 --duration 8 --audio-start 42.5
~~~

| 镜号 | 帧区间 | 片内时间（秒） | 对应录音（秒） |
| --- | --- | --- | --- |
| S01 松动 | [0, 48) | 0–2 | 42.5–44.5 |
| S02 穿光 | [48, 120) | 2–5 | 44.5–47.5 |
| S03 远行 | [120, 192) | 5–8 | 47.5–50.5 |

预期结果为 **3 镜、192 帧、8 秒**。示例采用文生视频，参考素材列留空。这里的 42.5 秒是演示入点，可改成自己的录音位置。

- `--audio take.wav` 通过 ffprobe 核对连续选段是否超出首条音轨。省略录音文件时只换算时间。
- `--fps 24000/1001` 支持分数帧率。`--duration` 按秒填写，允许半帧的舍入误差。
- `--root .` 指定素材路径的根目录。`--draft` 将缺图降为提醒，镜号重复、帧间断、重叠和提示词缺失仍会报错。

## 制作参考图板与样片

有 2–9 张 PNG 或 JPEG 参考图时，按希望模型阅读的顺序传入。以下示例使用你自己的图片。脚本会打印每张图的行列位置，并要求使用新的输出文件名。

~~~sh
python -X utf8 scripts/kling_board.py --aspect 16:9 --out edit/board.jpg art/character.png art/river.jpg art/bridge.png
~~~

图板支持 `16:9`、`9:16` 和 `1:1`。拼板和成片处理需要 FFmpeg，读取媒体规格需要 ffprobe。脚本支持 PATH、环境变量 `FFMPEG` / `FFPROBE` 或对应的 `--ffmpeg` / `--ffprobe` 参数。

参考图生成需要可用的图像工具。云端打样需要连接 Kling MCP 和可用额度，规格与费用取决于当次模型。可灵任务的提交与续接见[样片指南](references/kling.md)，精剪的音轨映射、片头排版和导出检查见[收尾指南](references/finish.md)。
