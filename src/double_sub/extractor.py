import subprocess
from pathlib import Path

from double_sub.inspector import SubtitleTrack


def extract(mkv_path: Path, tracks: list[tuple[SubtitleTrack, Path]]) -> None:
    args = ["mkvextract", str(mkv_path), "tracks"]
    for track, out_path in tracks:
        args.append(f"{track.id}:{out_path}")
    subprocess.run(args, capture_output=True, text=True, check=True)
