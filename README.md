# double-sub

CLI tool that scans a folder of MKV files and merges two subtitle tracks into a single stacked "double-sub" track — both displayed at the bottom of the screen, one above the other. Useful for language learning with simultaneous native + target language subtitles.

## Requirements

- Python 3.13+
- [mkvtoolnix](https://mkvtoolnix.download/) (`mkvmerge` and `mkvextract` must be on your PATH)

## Installation

```bash
pip install double-sub
```

Or with `uv`:

```bash
uv tool install double-sub
```

## Usage

```bash
double-sub /path/to/videos
```

The tool asks you once for the two track labels to use, then processes all files automatically. If a file doesn't have a track matching a chosen label, it re-prompts for a fallback label for that slot only.

Labels match against the track's language code (e.g. `eng`, `jpn`) or its name (e.g. `English`, `Japanese`), case-insensitively.

**Original files are modified in place.**

```
Found 12 MKV file(s).

Reference tracks (from episode01.mkv):
  Track 2 | SubRip/SRT | eng | "English"
  Track 3 | SubRip/SRT | jpn | "Japanese"

  Bottom track label (native language): eng
  Above track label (target language): jpn

Original files will be modified in place.

──────────── episode01.mkv ────────────
  Bottom: Track 2 | SubRip/SRT | eng | "English"
  Above:  Track 3 | SubRip/SRT | jpn | "Japanese"

  Extracting tracks… Merging subtitles… Muxing…
  Done — modified in place.

──────────── episode05.mkv ────────────
  No track matching 'eng'. Available:
    Track 2 | SubRip/SRT | ita | "Italian"
    Track 3 | SubRip/SRT | jpn | "Japanese"

  Bottom track label (native language) [label, s=skip]: ita
  Bottom: Track 2 | SubRip/SRT | ita | "Italian"
  Above:  Track 3 | SubRip/SRT | jpn | "Japanese"

  Extracting tracks… Merging subtitles… Muxing…
  Done — modified in place.
```

### Skipping files

Enter `s` at the bottom-track fallback prompt to skip a file. Files are also skipped automatically if:

- Fewer than 2 text subtitle tracks are present
- A "Double Sub" track is already embedded

## Supported subtitle formats

Text-based tracks only: **SRT**, **ASS/SSA**. Bitmap formats (PGS, VobSub) are excluded from the selection list and cannot be merged.

## How the merge works

Both tracks are converted to ASS format and assigned separate styles with different `marginV` values so they stack cleanly at the bottom of the frame without overlapping. Font size and margins scale automatically with the video's resolution.
