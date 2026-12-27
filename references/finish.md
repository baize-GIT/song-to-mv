# 接手调整后的 MV

## 找准接缝

从用户选定的最新版开始。先核对帧率、宽高、像素比例、色彩、音轨、起点和时长。可变帧率剪辑以实际显示时间戳定位接缝。多音轨时结合试听和轨道标签确定要保留的混音。

~~~text
ffprobe -v error -show_entries stream=index,codec_type,codec_name,width,height,sample_aspect_ratio,color_space,color_transfer,color_primaries,r_frame_rate,avg_frame_rate,start_time,duration,nb_frames,sample_rate,channels:stream_tags=title,language -of json user-cut.mp4
~~~

用 FFmpeg 或已安装的 rea-video 查看全片缩略图，逐帧看开头、最后一个主体动作、片尾接缝及最后几帧。分清有意转场和多余闪帧。以这一版的时间线为准，样片中的音乐起点和拍点只作对照。

## 片头信息

- 优先使用用户指定的曲名和版本。用发行方、专辑曲目页或可信曲库核对原文歌名、通行译名、演唱、作词、作曲、编曲、所属专辑和发行日期。有分歧时只写已确认的字段。翻唱、现场、混音版标出实际表演者和版本。
- 让歌名最醒目，艺人其次，其余资料按画面空间和可读时长取舍。通常在前 3–5 秒有留白的镜头内先出歌名，再出署名与专辑。文字较多时分两次露出。让最后一行读完再淡出。已有片尾题字可复用其字形或主色。在最终尺寸检查中、英、韩等所需字形，画面最亮、最暗和人物穿过时都要清楚。
- 可用 GSAP 或 HyperFrames 动画排版，FFmpeg 合成。先在原画幅上预览片头中段和出字结束帧。默认在现有镜头内完成，保留音乐入点。

## 片尾与转场

在最后一个视线、动作或音乐落点附近确定切换帧。选出前后镜头共有的轮廓、色块、动作方向或光源。让主体先完成动作，再沿该元素接向片尾。已有结尾时优先修它的入口、停留和淡出。缺少结尾时用定稿图和歌曲意象补足收束，尾句沿用已批准文案。

例如，贴掌接纸面时，从指尖相碰的清晰帧出发，让暖光向外扩散。人物轮廓逐渐变成铅笔线，保留围巾的红色。先将线稿落在空白纸底上，再沿奔跑方向显出纸上人物。对齐原片下一帧的步相，检查两组人物有无提前叠现。其他歌曲另选与画面相符的连接点。

## 输出与核对

另存到用户指定位置或剪辑旁，保留原始文件。默认使用源剪辑的画幅、帧率、时长及音乐。尽量直拷原音轨，原音轨与输出容器不兼容时再转码。只有用户要求换歌、重新配音或增减时长时才改对应时间线。导出可播放的 MP4，常规 SDR 可用 H.264 和 yuv420p。

以下例子适合时长、起点一致的无声成片画面和带 AAC 的用户剪辑，所需混音位于第一条音轨。若选择第二条音轨，将合成命令的 `1:a:0` 改为 `1:a:1`。对有意导出的无声版，移除音轨映射与音频比对。把示例路径和文件名换成实际路径。

~~~text
ffmpeg -n -i picture.mp4 -i user-cut.mp4 -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart final.mp4
ffprobe -v error -show_entries stream=codec_type,width,height,avg_frame_rate,start_time,duration,nb_frames,sample_rate,channels -of json final.mp4
ffmpeg -v error -xerror -i final.mp4 -map 0:v:0 -map 0:a:0 -f null -
~~~

对照源片看总帧数、起始时间与音画结尾。直拷音轨时可以分别对两版运行 `ffmpeg -v error -i final.mp4 -map 0:a:0 -c:a copy -f hash -hash SHA256 -`，核实压缩音频内容。检查片头、转场前中后和尾帧的实际输出。交付时注明核实过的变化及任何音频重编码、时长或画幅调整。
