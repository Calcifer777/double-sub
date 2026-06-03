import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

_TEXT_CODECS = frozenset({
    "SubRip/SRT",
    "SubStationAlpha",
    "Advanced SubStation Alpha",
    "S_TEXT/UTF8",
})

_CODEC_EXT: dict[str, str] = {
    "SubRip/SRT": ".srt",
    "SubStationAlpha": ".ass",
    "Advanced SubStation Alpha": ".ass",
    "S_TEXT/UTF8": ".srt",
}


@dataclass
class SubtitleTrack:
    id: int
    codec: str
    language: str
    name: str

    @property
    def label(self) -> str:
        parts: list[str] = [f"Track {self.id}", self.codec]
        if self.language and self.language != "und":
            parts.append(self.language)
        if self.name:
            parts.append(f'"{self.name}"')
        return " | ".join(parts)

    @property
    def extension(self) -> str:
        return _CODEC_EXT.get(self.codec, ".srt")


@dataclass
class FileInfo:
    width: int
    height: int
    subtitle_tracks: list[SubtitleTrack]
    already_merged: bool


def inspect(mkv_path: Path) -> FileInfo:
    result = subprocess.run(
        ["mkvmerge", "-J", str(mkv_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(result.stdout)

    width, height = 1920, 1080
    subtitle_tracks: list[SubtitleTrack] = []
    already_merged = False

    for track in data.get("tracks", []):
        props = track.get("properties", {})
        if track["type"] == "video":
            dims = props.get("pixel_dimensions", "")
            if "x" in dims:
                try:
                    w, h = dims.split("x")
                    width, height = int(w), int(h)
                except ValueError:
                    pass
        elif track["type"] == "subtitles":
            if "+" in props.get("track_name", ""):
                already_merged = True
            if track["codec"] in _TEXT_CODECS:
                subtitle_tracks.append(SubtitleTrack(
                    id=track["id"],
                    codec=track["codec"],
                    language=props.get("language", "und"),
                    name=props.get("track_name", ""),
                ))

    return FileInfo(
        width=width,
        height=height,
        subtitle_tracks=subtitle_tracks,
        already_merged=already_merged,
    )
