"""Estimate whether the text in a slide fits its shape (used by the deck test and the QA render).

There is no PowerPoint here, so this measures text with real font files (Arial, and Georgia as a
slightly wider stand-in for Cambria) and wraps it greedily. Estimates are deliberately a little
generous (line height 1.2 x font size), so a pass here means a pass in PowerPoint.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

FONT_DIR = Path("/System/Library/Fonts/Supplemental")
FONT_FILES = {
    ("Arial", False): "Arial.ttf",
    ("Arial", True): "Arial Bold.ttf",
    ("Calibri", False): "Arial.ttf",  # wider than Calibri, so conservative
    ("Calibri", True): "Arial Bold.ttf",
    ("Cambria", False): "Georgia.ttf",  # wider than Cambria, so conservative
    ("Cambria", True): "Georgia Bold.ttf",
}
LINE_HEIGHT = 1.2
DEFAULT_SIZE = 18.0
EMU_PER_PT = 12700
REF_PX = 100


@lru_cache(maxsize=32)
def _font(name: str, bold: bool) -> ImageFont.FreeTypeFont | None:
    path = FONT_DIR / FONT_FILES.get((name, bold), "Arial.ttf")
    try:
        return ImageFont.truetype(str(path), REF_PX)
    except OSError:
        return None


def text_width_pt(text: str, name: str, bold: bool, size: float) -> float:
    font = _font(name, bold)
    if font is None:  # font files missing (not macOS): rough average glyph width
        return len(text) * size * 0.55
    return font.getlength(text) * size / REF_PX


def wrap(runs: list[tuple[str, str, bool, float]], width_pt: float) -> list[list]:
    """Greedy word wrap. runs = (text, font, bold, size); returns lines of such tuples."""
    tokens: list[tuple[str, str, bool, float]] = []
    for text, name, bold, size in runs:
        for i, word in enumerate(text.split(" ")):
            tokens.append((word if i == 0 else " " + word, name, bold, size))
    lines: list[list] = [[]]
    used = 0.0
    for tok in tokens:
        w = text_width_pt(tok[0], *tok[1:])
        stripped = text_width_pt(tok[0].lstrip(" "), *tok[1:])
        if stripped > width_pt:  # one unbreakable word wider than the box: it will be cut anyway
            extra = int(stripped // width_pt)
            lines.extend([[("", *tok[1:])] for _ in range(extra)])
            w = stripped % width_pt
        if lines[-1] and used + w > width_pt:
            lines.append([(tok[0].lstrip(" "), *tok[1:])])
            used = stripped
        else:
            lines[-1].append(tok)
            used += w
    return lines


def paragraph_runs(paragraph) -> list[tuple[str, str, bool, float]]:
    out = []
    for r in paragraph.runs:
        out.append(
            (
                r.text,
                r.font.name or "Arial",
                bool(r.font.bold),
                r.font.size.pt if r.font.size else DEFAULT_SIZE,
            )
        )
    return out


def frame_height_pt(text_frame, width_pt: float) -> float:
    """Height needed by all paragraphs of a text frame for a given text width."""
    total = 0.0
    paragraphs = text_frame.paragraphs
    for index, p in enumerate(paragraphs):
        last = index == len(paragraphs) - 1
        runs = paragraph_runs(p)
        pPr = p._p.pPr
        indent = int(pPr.get("marL", 0)) / EMU_PER_PT if pPr is not None else 0
        if not runs:
            total += DEFAULT_SIZE * LINE_HEIGHT
            continue
        lines = wrap(runs, width_pt - indent)
        size = max(r[3] for r in runs)
        spacing = p.line_spacing if isinstance(p.line_spacing, float) else 1.0
        total += len(lines) * size * LINE_HEIGHT * spacing
        if not last:  # space after the final paragraph does not take room
            total += p.space_after.pt if p.space_after is not None else 0
        total += p.space_before.pt if p.space_before is not None else 0
    return total


def shape_needed_and_available_pt(shape) -> tuple[float, float]:
    tf = shape.text_frame
    width = shape.width / EMU_PER_PT - (tf.margin_left + tf.margin_right) / EMU_PER_PT
    avail = shape.height / EMU_PER_PT - (tf.margin_top + tf.margin_bottom) / EMU_PER_PT
    return frame_height_pt(tf, width), avail


def overflows(slide, tolerance_pt: float = 1.0) -> list[str]:
    """Names of shapes and table cells whose text is taller than the space they have."""
    problems = []
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip():
            need, avail = shape_needed_and_available_pt(shape)
            if need > avail + tolerance_pt:
                problems.append(f"{shape.name}: needs {need:.0f}pt, has {avail:.0f}pt")
        if shape.has_table:
            table = shape.table
            for r_idx, row in enumerate(table.rows):
                for c_idx, cell in enumerate(row.cells):
                    width = table.columns[c_idx].width / EMU_PER_PT
                    width -= (cell.margin_left + cell.margin_right) / EMU_PER_PT
                    need = frame_height_pt(cell.text_frame, width)
                    margins = (cell.margin_top + cell.margin_bottom) / EMU_PER_PT
                    have = row.height / EMU_PER_PT - margins
                    if need > have + tolerance_pt:
                        problems.append(
                            f"{shape.name} r{r_idx}c{c_idx}: needs {need:.0f}pt, has {have:.0f}pt"
                        )
    return problems
