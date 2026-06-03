import shutil
import subprocess
import tempfile
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from double_sub import extractor, inspector, merger, muxer, scanner

app = typer.Typer(name="double-sub", add_completion=False)
console = Console()


def _check_dependencies() -> None:
    missing = [t for t in ("mkvmerge", "mkvextract") if not shutil.which(t)]
    if missing:
        console.print(f"[red]Missing tools: {', '.join(missing)}[/red]")
        console.print("Install mkvtoolnix: https://mkvtoolnix.download/")
        raise typer.Exit(1)


def _find_by_label(
    tracks: list[inspector.SubtitleTrack], label: str
) -> inspector.SubtitleTrack | None:
    label = label.strip().lower()
    for t in tracks:
        if t.language.lower() == label or t.name.lower() == label:
            return t
    return None


def _track_slug(track: inspector.SubtitleTrack) -> str:
    if track.language and track.language != "und":
        return track.language
    if track.name:
        return track.name
    return f"track{track.id}"


def _resolve_track(
    tracks: list[inspector.SubtitleTrack],
    preferred_label: str,
    prompt_text: str,
    exclude_id: int | None = None,
    allow_skip: bool = False,
) -> inspector.SubtitleTrack | None:
    """Return a track matching preferred_label, or re-prompt when no match is found."""
    candidates = [t for t in tracks if t.id != exclude_id]

    label = preferred_label
    while True:
        match = _find_by_label(candidates, label)
        if match:
            return match

        console.print(f"  [yellow]No track matching '{label}'.[/yellow] Available:")
        table = Table(show_header=False, box=None, padding=(0, 2))
        for t in candidates:
            table.add_row("", t.label)
        console.print(table)

        skip_hint = ", s=skip" if allow_skip else ""
        label = typer.prompt(f"\n  {prompt_text} [label{skip_hint}]").strip()
        if allow_skip and label.lower() == "s":
            return None


def _process_file(
    mkv_path: Path,
    bottom_label: str,
    above_label: str,
    force: bool = False,
) -> bool:
    """Process one MKV file in place. Returns True on success."""
    try:
        info = inspector.inspect(mkv_path)
    except subprocess.CalledProcessError as e:
        console.print(f"  [red]Inspection failed:[/red] {e.stderr.strip() or e}\n")
        return False

    if info.already_merged and not force:
        console.print("  [yellow]Already has a merged subtitle track — skipping[/yellow]\n")
        return False

    if len(info.subtitle_tracks) < 2:
        console.print("  [yellow]Fewer than 2 text subtitle tracks — skipping[/yellow]\n")
        return False

    bottom_track = _resolve_track(
        info.subtitle_tracks, bottom_label,
        "Bottom track label (native language)",
        allow_skip=True,
    )
    if bottom_track is None:
        console.print("  [yellow]Skipped.[/yellow]\n")
        return False

    above_track = _resolve_track(
        info.subtitle_tracks, above_label,
        "Above track label (target language)",
        exclude_id=bottom_track.id,
    )

    console.print(f"  Bottom: {bottom_track.label}")
    console.print(f"  Above:  {above_track.label}\n")

    tmp_mkv = mkv_path.with_name(mkv_path.stem + ".doublesub_tmp.mkv")
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            bottom_file = tmp / f"bottom{bottom_track.extension}"
            above_file = tmp / f"above{above_track.extension}"
            merged_file = tmp / "merged.ass"

            with console.status("  Extracting tracks…"):
                extractor.extract(mkv_path, [(bottom_track, bottom_file), (above_track, above_file)])

            with console.status("  Merging subtitles…"):
                merger.merge(bottom_file, above_file, info.width, info.height, merged_file)

            track_name = f"{_track_slug(bottom_track)}+{_track_slug(above_track)}"
            with console.status("  Muxing…"):
                muxer.mux(mkv_path, merged_file, tmp_mkv, track_name=track_name)

        tmp_mkv.replace(mkv_path)
    except subprocess.CalledProcessError as e:
        tmp_mkv.unlink(missing_ok=True)
        console.print(f"  [red]Failed:[/red] {e.stderr.strip() or e}\n")
        return False
    except Exception as e:
        tmp_mkv.unlink(missing_ok=True)
        console.print(f"  [red]Failed:[/red] {e}\n")
        return False

    console.print("  [green]Done — modified in place.[/green]\n")
    return True


@app.command()
def main(
    folder: Path = typer.Argument(..., help="Folder to scan recursively for MKV files"),
    force: bool = typer.Option(False, "--force", "-f", help="Re-process files that already have a merged subtitle track"),
) -> None:
    """Scan MKV files and merge two subtitle tracks into a stacked double-sub ASS track.

    Original files are modified in place.
    """
    _check_dependencies()

    if not folder.is_dir():
        console.print(f"[red]Not a directory: {folder}[/red]")
        raise typer.Exit(1)

    mkv_files = scanner.find_mkv_files(folder)
    if not mkv_files:
        console.print("[yellow]No MKV files found.[/yellow]")
        raise typer.Exit(0)

    console.print(f"Found [bold]{len(mkv_files)}[/bold] MKV file(s).\n")

    # Show reference tracks from the first inspectable file that has subtitles
    ref_tracks: list[inspector.SubtitleTrack] = []
    ref_name = ""
    for f in mkv_files:
        try:
            info = inspector.inspect(f)
            if info.subtitle_tracks:
                ref_tracks = info.subtitle_tracks
                ref_name = f.name
                break
        except Exception:
            pass

    if not ref_tracks:
        console.print("[yellow]No text subtitle tracks found in any file.[/yellow]")
        raise typer.Exit(0)

    console.print(f"Reference tracks (from [bold]{ref_name}[/bold]):")
    ref_table = Table(show_header=False, box=None, padding=(0, 2))
    for t in ref_tracks:
        ref_table.add_row("", t.label)
    console.print(ref_table)
    console.print()

    bottom_label = typer.prompt("  Bottom track label (native language)").strip()
    above_label = typer.prompt("  Above track label (target language)").strip()

    console.print()
    console.print("[dim]Original files will be modified in place.[/dim]\n")

    processed = skipped = 0
    for mkv_path in mkv_files:
        console.rule(f"[bold]{mkv_path.name}[/bold]")
        if _process_file(mkv_path, bottom_label, above_label, force=force):
            processed += 1
        else:
            skipped += 1

    console.rule()
    console.print(f"[bold]{processed}[/bold] processed, [bold]{skipped}[/bold] skipped.")


def main_entry() -> None:
    app()
