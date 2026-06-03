import copy
import re
from pathlib import Path

import pysubs2

_POS_TAG = re.compile(r'\\(pos|an|move|org)(\([^)]*\)|\d*)')


def _clean_text(text: str) -> str:
    """Remove positional override tags from ASS event text, keeping other styling."""
    def _clean_block(m: re.Match) -> str:
        inner = _POS_TAG.sub('', m.group(1))
        return '' if not inner else '{' + inner + '}'
    return re.sub(r'\{([^}]*)\}', _clean_block, text)


def _source_font(subs: pysubs2.SSAFile, fallback: str = "Arial") -> str:
    for name in ("Default", "default"):
        if name in subs.styles and subs.styles[name].fontname:
            return subs.styles[name].fontname
    return fallback


def merge(
    bottom_path: Path,
    above_path: Path,
    width: int,
    height: int,
    output_path: Path,
) -> None:
    """Merge two subtitle files into a single ASS with stacked bottom positioning."""
    subs_bottom = pysubs2.load(str(bottom_path))
    subs_above = pysubs2.load(str(above_path))

    merged = pysubs2.SSAFile()
    merged.info.update({
        'PlayResX': str(width),
        'PlayResY': str(height),
        'WrapStyle': '0',
        'ScaledBorderAndShadow': 'yes',
    })

    font_size = max(28, height // 22)
    margin_bottom = max(12, height // 65)
    margin_above = margin_bottom + int(font_size * 1.5)

    bottom_style = pysubs2.SSAStyle()
    bottom_style.fontname = _source_font(subs_bottom)
    bottom_style.fontsize = font_size
    bottom_style.primarycolor = pysubs2.Color(255, 255, 255, 0)
    bottom_style.outlinecolor = pysubs2.Color(0, 0, 0, 0)
    bottom_style.backcolor = pysubs2.Color(0, 0, 0, 127)
    bottom_style.outline = 2
    bottom_style.shadow = 0
    bottom_style.alignment = 2
    bottom_style.marginv = margin_bottom

    above_style = pysubs2.SSAStyle()
    above_style.fontname = _source_font(subs_above)
    above_style.fontsize = font_size
    above_style.primarycolor = pysubs2.Color(255, 255, 255, 0)
    above_style.outlinecolor = pysubs2.Color(0, 0, 0, 0)
    above_style.backcolor = pysubs2.Color(0, 0, 0, 127)
    above_style.outline = 2
    above_style.shadow = 0
    above_style.alignment = 2
    above_style.marginv = margin_above

    merged.styles.clear()
    merged.styles['Bottom'] = bottom_style
    merged.styles['Above'] = above_style

    for event in subs_bottom:
        if event.type != "Dialogue":
            continue
        e = copy.copy(event)
        e.style = 'Bottom'
        e.text = _clean_text(e.text)
        merged.events.append(e)

    for event in subs_above:
        if event.type != "Dialogue":
            continue
        e = copy.copy(event)
        e.style = 'Above'
        e.text = _clean_text(e.text)
        merged.events.append(e)

    merged.sort()
    merged.save(str(output_path))
