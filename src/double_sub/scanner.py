from pathlib import Path


def find_mkv_files(folder: Path) -> list[Path]:
    return sorted(folder.rglob("*.mkv"))
