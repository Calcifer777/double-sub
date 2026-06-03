# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`double-sub` recursively scans a folder for MKV files, lets the user pick two text subtitle tracks per file interactively, merges them into a single stacked ASS track (both at the bottom, one above the other), and muxes it back into a new `_doublesub.mkv` file.

**System dependency:** `mkvtoolnix` must be installed (`mkvmerge` + `mkvextract`).

## Commands

```bash
uv run double-sub <folder>          # run the CLI
uv run double-sub <folder> --suffix _out  # custom output suffix
uv add <package>                    # add a dependency
uv sync                             # install/sync dependencies
```

## Architecture

```
src/double_sub/
├── cli.py          # typer app; orchestrates the full pipeline per file
├── scanner.py      # find_mkv_files() — pathlib rglob("*.mkv")
├── inspector.py    # inspect() — calls mkvmerge -J, returns FileInfo with
│                   #   subtitle tracks (text-only) and video dimensions
├── extractor.py    # extract() — calls mkvextract to dump tracks to temp files
├── merger.py       # merge() — pysubs2: loads two subtitle files, reassigns
│                   #   events to Bottom/Above ASS styles with computed marginV,
│                   #   strips positional override tags (\pos, \an, \move)
└── muxer.py        # mux() — calls mkvmerge to add the ASS track to a new MKV
```

**Merger style logic:** `marginV` for "Above" = `margin_bottom + font_size * 1.5`. Font size scales with video height (`height // 22`). Both styles use `alignment=2` (bottom-center) so they stack naturally without collision.

**Supported subtitle codecs:** SubRip/SRT, SubStationAlpha, Advanced SubStation Alpha, S_TEXT/UTF8. PGS/VobSub (bitmap) are silently excluded from the selectable list.
