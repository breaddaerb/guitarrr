from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
import math
import shutil
import subprocess
import tempfile
import wave

from .arranger import Arrangement, build_markdown
from .chords import note_name

AUDIO_SUFFIXES = {".mp3", ".mp4", ".m4a", ".aac", ".flac", ".ogg", ".wav", ".webm", ".mov"}


@dataclass(frozen=True)
class AudioBar:
    start: float
    end: float
    chord: str
    confidence: float | None = None


@dataclass(frozen=True)
class AudioAnalysis:
    input_path: Path
    wav_path: Path | None
    duration: float | None
    bpm: float | None
    beats: tuple[float, ...]
    bars: tuple[AudioBar, ...]
    progression: str | None
    chord_engine: str
    warnings: tuple[str, ...]

    @property
    def bpm_rounded(self) -> int | None:
        if self.bpm is None or not math.isfinite(self.bpm):
            return None
        return int(round(self.bpm))


def is_audio_path(path: str | Path) -> bool:
    return Path(path).suffix.lower() in AUDIO_SUFFIXES


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def has_afconvert() -> bool:
    return shutil.which("afconvert") is not None


def _run_converter(cmd: list[str], tool_name: str) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or f"unknown {tool_name} error"
        raise RuntimeError(f"{tool_name} failed to extract audio: {detail}")


def extract_audio_to_wav(input_path: Path, wav_out: Path) -> None:
    """Extract/convert audio to mono WAV.

    ffmpeg is preferred because it supports both audio files and video files.
    On macOS, afconvert is used as a fallback for audio-only formats such as
    m4a/mp3 when ffmpeg is not installed.
    """
    wav_out.parent.mkdir(parents=True, exist_ok=True)
    if has_ffmpeg():
        _run_converter(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(input_path),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "22050",
                "-hide_banner",
                "-loglevel",
                "error",
                str(wav_out),
            ],
            "ffmpeg",
        )
        return

    if has_afconvert():
        _run_converter(
            [
                "afconvert",
                "-f",
                "WAVE",
                "-d",
                "LEI16@22050",
                "-c",
                "1",
                str(input_path),
                str(wav_out),
            ],
            "afconvert",
        )
        return

    raise RuntimeError(
        "ffmpeg is required to decode mp3/mp4 audio. On macOS, afconvert can be used for audio-only files."
    )


def wav_duration(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            return frames / float(rate) if rate else None
    except Exception:
        return None


def _normalise_chroma(chroma: list[float]) -> list[float]:
    values = [max(0.0, float(value)) for value in chroma]
    norm = math.sqrt(sum(value * value for value in values))
    if norm <= 1e-9:
        return [0.0] * 12
    return [value / norm for value in values]


def _template_score(chroma: list[float], root: int, intervals: tuple[int, ...]) -> float:
    template = [0.0] * 12
    for interval in intervals:
        template[(root + interval) % 12] = 1.0
    norm = math.sqrt(sum(value * value for value in template))
    return sum(c * t for c, t in zip(chroma, template)) / norm


def estimate_chord_from_chroma(chroma: list[float] | tuple[float, ...]) -> tuple[str, float]:
    """Estimate a simple major/minor chord from a 12-bin chroma vector.

    This is intentionally a small no-training baseline. It is good enough to
    produce a draft progression, but it should be treated as editable output.
    """
    if len(chroma) != 12:
        raise ValueError("chroma must contain 12 pitch-class values")
    normalised = _normalise_chroma(list(chroma))
    best_name = "C"
    best_score = -1.0
    for root in range(12):
        major_score = _template_score(normalised, root, (0, 4, 7))
        minor_score = _template_score(normalised, root, (0, 3, 7))
        if major_score > best_score:
            best_name = note_name(root)
            best_score = major_score
        if minor_score > best_score:
            best_name = f"{note_name(root)}m"
            best_score = minor_score
    return best_name, round(max(0.0, min(1.0, best_score)), 3)


def bars_to_progression(bars: tuple[AudioBar, ...] | list[AudioBar]) -> str | None:
    if not bars:
        return None
    return "| " + " | ".join(bar.chord for bar in bars) + " |"


def _meter_beats(meter: str | None) -> int:
    if not meter:
        return 4
    try:
        numerator = int(meter.split("/", 1)[0])
    except Exception:
        return 4
    return numerator if numerator > 0 else 4


def _librosa_analysis(
    wav_path: Path,
    meter: str | None,
    max_bars: int,
    chord_engine: str,
) -> tuple[float | None, tuple[float, ...], tuple[AudioBar, ...], tuple[str, ...]]:
    warnings: list[str] = []
    if chord_engine == "none":
        chord_enabled = False
    else:
        chord_enabled = True

    try:
        import librosa  # type: ignore
        import numpy as np  # type: ignore
    except Exception as exc:
        return None, (), (), (
            "librosa/numpy is not installed; audio BPM/chord recognition was skipped. "
            "Install with: pip install -e '.[audio]'",
            f"import error: {exc}",
        )

    try:
        y, sr = librosa.load(str(wav_path), sr=22050, mono=True)
    except Exception as exc:
        return None, (), (), (f"failed to load WAV for analysis: {exc}",)

    if y.size == 0:
        return None, (), (), ("audio file appears to be empty",)

    try:
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, units="frames")
        # Newer librosa versions may return a numpy array for tempo.
        if hasattr(tempo, "__len__") and not isinstance(tempo, (str, bytes)):
            tempo = float(np.asarray(tempo).ravel()[0])
        else:
            tempo = float(tempo)
        beat_times = tuple(float(value) for value in librosa.frames_to_time(beat_frames, sr=sr))
    except Exception as exc:
        warnings.append(f"BPM/beat tracking failed: {exc}")
        tempo = None
        beat_times = ()

    bars: list[AudioBar] = []
    if chord_enabled:
        if not beat_times:
            warnings.append("chord recognition skipped because no beats were detected")
        else:
            try:
                hop_length = 512
                chroma_matrix = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop_length)
                frame_times = librosa.frames_to_time(range(chroma_matrix.shape[1]), sr=sr, hop_length=hop_length)
                beats_per_bar = _meter_beats(meter)
                duration = float(librosa.get_duration(y=y, sr=sr))

                max_start = max(0, len(beat_times) - 1)
                bar_starts = range(0, max_start, beats_per_bar)
                for bar_index, beat_index in enumerate(bar_starts):
                    if bar_index >= max_bars:
                        warnings.append(f"only the first {max_bars} bars were transcribed")
                        break
                    start = beat_times[beat_index]
                    end_index = beat_index + beats_per_bar
                    end = beat_times[end_index] if end_index < len(beat_times) else duration
                    if end <= start:
                        continue
                    mask = (frame_times >= start) & (frame_times < end)
                    if not bool(np.any(mask)):
                        continue
                    mean_chroma = np.asarray(chroma_matrix[:, mask]).mean(axis=1)
                    chord, confidence = estimate_chord_from_chroma([float(x) for x in mean_chroma])
                    bars.append(AudioBar(start=round(start, 3), end=round(float(end), 3), chord=chord, confidence=confidence))

                if bars:
                    low_confidence_count = sum(1 for bar in bars if bar.confidence is not None and bar.confidence < 0.55)
                    if low_confidence_count:
                        warnings.append(
                            f"{low_confidence_count} bar(s) have low chord confidence; please edit the progression manually"
                        )
                else:
                    warnings.append("no chord bars could be estimated")
            except Exception as exc:
                warnings.append(f"chord recognition failed: {exc}")

    return tempo, beat_times, tuple(bars), tuple(warnings)


def analyze_wav(
    wav_path: Path,
    input_path: Path | None = None,
    meter: str | None = "4/4",
    max_bars: int = 32,
    chord_engine: str = "auto",
) -> AudioAnalysis:
    bpm, beats, bars, warnings = _librosa_analysis(
        wav_path=wav_path,
        meter=meter,
        max_bars=max_bars,
        chord_engine=chord_engine,
    )
    duration = wav_duration(wav_path)
    return AudioAnalysis(
        input_path=input_path or wav_path,
        wav_path=wav_path,
        duration=duration,
        bpm=bpm,
        beats=beats,
        bars=bars,
        progression=bars_to_progression(bars),
        chord_engine="none" if chord_engine == "none" else "chroma",
        warnings=warnings,
    )


def analyze_audio_file(
    input_path: Path,
    meter: str | None = "4/4",
    max_bars: int = 32,
    chord_engine: str = "auto",
    wav_out: Path | None = None,
) -> AudioAnalysis:
    """Decode an mp3/mp4/wav file and return BPM/chord draft data."""
    input_path = input_path.expanduser().resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Audio file does not exist: {input_path}")

    if input_path.suffix.lower() == ".wav" and wav_out is None:
        return analyze_wav(input_path, input_path=input_path, meter=meter, max_bars=max_bars, chord_engine=chord_engine)

    if wav_out is not None:
        wav_path = wav_out.expanduser().resolve()
        extract_audio_to_wav(input_path, wav_path)
        return analyze_wav(wav_path, input_path=input_path, meter=meter, max_bars=max_bars, chord_engine=chord_engine)

    with tempfile.TemporaryDirectory(prefix="guitarrr-audio-") as temp_dir:
        wav_path = Path(temp_dir) / "audio.wav"
        extract_audio_to_wav(input_path, wav_path)
        # The temporary WAV is removed with the temp directory, so do not report
        # it as a reusable output path. Users can pass --wav-out to keep it.
        analysis = analyze_wav(wav_path, input_path=input_path, meter=meter, max_bars=max_bars, chord_engine=chord_engine)
        return replace(analysis, wav_path=None)


def build_audio_report(analysis: AudioAnalysis) -> str:
    warnings = list(analysis.warnings) or ["none"]
    duration = f"{analysis.duration:.1f}s" if analysis.duration is not None else "unknown"
    bpm = str(analysis.bpm_rounded) if analysis.bpm_rounded is not None else "unknown"
    progression = analysis.progression or "未识别到；可使用 --progression 手动提供和弦进行"

    bar_lines: list[str] = []
    for index, bar in enumerate(analysis.bars[:16], start=1):
        confidence = f", conf={bar.confidence:.2f}" if bar.confidence is not None else ""
        bar_lines.append(f"- {index:02d}. {bar.start:.2f}s–{bar.end:.2f}s: {bar.chord}{confidence}")
    if len(analysis.bars) > 16:
        bar_lines.append(f"- ... 还有 {len(analysis.bars) - 16} 小节")
    if not bar_lines:
        bar_lines.append("- 暂无")

    lines = [
        "## 音频分析",
        "",
        f"- 输入文件: `{analysis.input_path}`",
        f"- WAV 文件: `{analysis.wav_path}`" if analysis.wav_path else "- WAV 文件: 未生成",
        f"- 时长: {duration}",
        f"- BPM: {bpm}",
        f"- 和弦识别引擎: {analysis.chord_engine}",
        f"- 识别/使用的和弦进行: `{progression}`",
        "",
        "### 小节和弦草稿",
        "",
        *bar_lines,
        "",
        "### 注意事项",
        "",
        *[f"- {warning}" for warning in warnings],
    ]
    return "\n".join(lines).rstrip() + "\n"


def build_audio_markdown(analysis: AudioAnalysis, arrangement: Arrangement | None = None) -> str:
    report = build_audio_report(analysis)
    if arrangement is None:
        return "# Guitarrr 音频分析草稿\n\n" + report
    sheet = build_markdown(arrangement).replace("# Guitarrr 弹唱谱草稿", "## 生成的弹唱谱", 1)
    return "# Guitarrr 音频弹唱谱草稿\n\n" + report + "\n" + sheet
