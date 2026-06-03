import subprocess
from pathlib import Path


def mux(mkv_path: Path, ass_path: Path, output_path: Path, track_name: str) -> None:
    subprocess.run(
        [
            "mkvmerge",
            "-o", str(output_path),
            str(mkv_path),
            "--language", "0:und",
            "--track-name", f"0:{track_name}",
            str(ass_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
