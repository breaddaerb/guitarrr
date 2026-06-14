# guitarrr

一个面向吉他初学者的弹唱谱/简化六线谱生成器。当前已实现：

- Phase 1：**输入和弦进行 → 自动推荐变调夹、扫弦型、分解和弦型、简化六线谱**
- Phase 2 初版：**输入 mp3/mp4/wav → ffmpeg 解码 → BPM/节拍/和弦草稿 → 复用弹唱谱生成器**

> 目标是生成“可练习的改编草稿”，不是官方级扒谱。

## 当前功能

- 解析常见和弦：`C G Am F`、`F#m7 B7 E`、`C/G` 等
- 支持小节输入：`| C | G | Am F |`
- 自动推荐变调夹，让按法更适合初学者
- 支持 `guitarrr audio song.mp3/song.mp4/song.wav` 音频入口
- 使用 `ffmpeg` 抽取音频为 WAV
- 可选使用 `librosa` 做 BPM/节拍识别和轻量 chroma 和弦草稿
- 自动生成扫弦节奏型
- 自动生成分解和弦弦序
- 自动生成 ASCII 六线谱
- 输出 Markdown，方便复制/导出 PDF

## 安装/运行

本项目使用 `uv` 管理依赖：

```bash
uv sync
uv run guitarrr "C G Am F"
```

如果要使用 mp3/mp4 音频入口，需要安装 Python 音频依赖；`ffmpeg` 推荐安装，用于解析视频/音频。macOS 上如果只是 m4a/mp3 这类音频文件，也可以走系统自带 `afconvert` fallback。

```bash
# macOS 示例，推荐
brew install ffmpeg

uv sync --extra audio
uv run guitarrr audio song.mp3
```

也可以用 pip 开发模式：

```bash
pip install -e .
PYTHONPATH=src python3 -m guitarrr "C G Am F"
```

## 示例

和弦输入：

```bash
uv run guitarrr "C G Am F" --style pop --tempo 82
```

或者：

```bash
PYTHONPATH=src python3 -m guitarrr "| B | F# | G#m | E |" --style pop
```

音频输入：

```bash
uv run guitarrr audio song.mp3 --style pop
```

如果你已经知道和弦，只想从音频里拿 BPM，可以手动提供和弦：

```bash
uv run guitarrr audio song.mp4 --progression "C G Am F"
```

保留中间 WAV：

```bash
uv run guitarrr audio song.mp3 --wav-out out/song.wav -o out/song.md
```

输出包含：

```text
- 可能调性
- 音频时长 / BPM / 拍号
- Capo 推荐
- 原始和弦 / 按法和弦
- 扫弦节奏型
- 分解和弦弦序
- 简化六线谱
- 和弦按法
```

## 输入格式

一格一个小节：

```bash
uv run guitarrr "C G Am F"
```

使用 `|` 明确小节：

```bash
uv run guitarrr "| C | G | Am F | F G |"
```

一个小节内多个和弦会自动平分当前节奏型。

## 风格模板

```bash
--style pop      # 流行民谣，默认
--style folk     # 轻快民谣
--style ballad   # 慢歌抒情
--style rock     # 简化摇滚
--style waltz    # 3/4 华尔兹
```

## 指定变调夹

默认自动推荐：

```bash
uv run guitarrr "B F# G#m E"
```

强制不用变调夹：

```bash
uv run guitarrr "B F# G#m E" --capo 0
```

强制 4 品：

```bash
uv run guitarrr "B F# G#m E" --capo 4
```

## 音频入口说明

Phase 2 当前使用的是轻量 chroma 和弦估计，不需要训练/微调，但它只是草稿级：

```text
mp3/mp4/wav
 ↓
ffmpeg 转 mono wav
 ↓
librosa beat tracking 估计 BPM/拍点
 ↓
chroma 模板匹配估计每小节 major/minor 和弦
 ↓
生成可编辑弹唱谱
```

注意：

- 对清晰的流行歌/民谣伴奏更有用；
- 对复杂编曲、转调、slash chord、sus/add9、强失真吉他会不稳定；
- 生成结果应当作为“可编辑草稿”。

## 导出文件

```bash
uv run guitarrr "C G Am F" -o out/song.md
uv run guitarrr audio song.mp3 -o out/song.md
```

## 测试

```bash
uv run python -m unittest discover -s tests
```

## 下一步计划

- 改进 Phase 2：接入更强的和弦识别后端，如 Chordino / BTC / madmom
- Phase 3：做可视化编辑器，支持修改和弦、节奏型、变调夹
- Phase 4：导出 PDF / MusicXML / Guitar Pro，并加入简单前奏/间奏生成
