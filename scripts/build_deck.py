"""Build docs/presentation/matchmaker.pptx from scripts/deck_content.py.

Run from the backend folder (python-pptx is a dev dependency there):
    cd backend && uv run python ../scripts/build_deck.py     (or: make deck)

All the words live in deck_content.py; this file only decides where things go. Diagrams are drawn
with native PowerPoint shapes and connectors (no images). A screenshot slot shows the real picture
when docs/presentation/screenshots/<key>.png exists, and otherwise a grey, clearly labelled box.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))

import deck_content as content  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "docs" / "presentation" / "matchmaker.pptx"
DEFAULT_SHOTS = ROOT / "docs" / "presentation" / "screenshots"

# One dominant colour (deep teal, as in water between islands) and one accent (amber).
TEAL = "0F4C5C"
TEAL_MID = "BFD7DC"
TINT = "DCEBEE"
TINT2 = "EEF4F5"
ACCENT = "E8871E"
ACCENT_TINT = "FBE6CC"
BG = "FBF9F4"
INK = "1E2A2E"
MUTED = "55636A"
GREY = "D9DCDE"
WHITE = "FFFFFF"

BODY = "Arial"
HEAD = "Cambria"

SLIDE_W, SLIDE_H = 13.333, 7.5
M = 0.5
CW = SLIDE_W - 2 * M  # content width
TOP = 1.45  # first content row, below the title
BOTTOM = 6.6  # last content row
TITLE_BOX = (M, M, CW, 0.7)


# ---------------------------------------------------------------- low-level helpers


def rgb(hex_: str) -> RGBColor:
    return RGBColor.from_string(hex_)


def _add_runs(paragraph, text: str, size: float, color: str, bold: bool, font: str) -> None:
    """Add runs to a paragraph; **double stars** switch bold on and off."""
    for i, part in enumerate(text.split("**")):
        if not part:
            continue
        run = paragraph.add_run()
        run.text = part
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold or i % 2 == 1
        run.font.color.rgb = rgb(color)


def _fill_frame(
    tf,
    paras: list,
    size: float,
    color: str,
    bold: bool,
    font: str,
    align,
    anchor,
    space_after: float,
    bullet: bool,
    inset: tuple[float, float, float, float],
) -> None:
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (Inches(v) for v in inset)
    tf.vertical_anchor = anchor
    for i, item in enumerate(paras):
        opts = item if isinstance(item, dict) else {"text": item}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = opts.get("align", align)
        p.space_after = Pt(opts.get("space_after", space_after))
        _add_runs(
            p,
            opts["text"],
            opts.get("size", size),
            opts.get("color", color),
            opts.get("bold", bold),
            opts.get("font", font),
        )
        if opts.get("bullet", bullet):
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(0.25))))
            pPr.set("indent", str(-int(Inches(0.25))))
            bu = etree.SubElement(pPr, qn("a:buChar"))
            bu.set("char", "•")


def add_text(
    slide,
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    paras: list,
    size: float = 14,
    color: str = INK,
    bold: bool = False,
    font: str = BODY,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    space_after: float = 6,
    bullet: bool = False,
    inset: tuple[float, float, float, float] = (0, 0, 0, 0),
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = f"txt-{name}"
    _fill_frame(
        box.text_frame, paras, size, color, bold, font, align, anchor, space_after, bullet, inset
    )
    return box


def add_box(
    slide,
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str | None,
    line: str | None = None,
    shape=MSO_SHAPE.RECTANGLE,
    paras: list | None = None,
    size: float = 14,
    color: str = INK,
    bold: bool = False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    space_after: float = 4,
    inset: tuple[float, float, float, float] = (0.12, 0.08, 0.12, 0.08),
    dash: bool = False,
    line_w: float = 1.25,
):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.name = name
    shp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = 0.08
    if fill:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line)
        shp.line.width = Pt(line_w)
        if dash:
            shp.line.dash_style = MSO_LINE.DASH
    else:
        shp.line.fill.background()
    if paras:
        _fill_frame(
            shp.text_frame, paras, size, color, bold, BODY, align, anchor, space_after, False, inset
        )
    return shp


def add_arrow(
    slide,
    name: str,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = TEAL,
    width: float = 2.25,
    dash: bool = False,
    head: bool = True,
):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    conn.name = name
    conn.line.color.rgb = rgb(color)
    conn.line.width = Pt(width)
    if dash:
        conn.line.dash_style = MSO_LINE.DASH
    if head:
        ln = conn.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return conn


def add_table(
    slide,
    name: str,
    x: float,
    y: float,
    col_widths: list[float],
    header: list[str],
    rows: list[tuple],
    header_h: float,
    row_h: float,
    size: float = 14,
):
    n_rows = len(rows) + 1
    shape = slide.shapes.add_table(
        n_rows, len(col_widths), Inches(x), Inches(y), Inches(sum(col_widths)),
        Inches(header_h + row_h * len(rows)),
    )  # fmt: skip
    shape.name = f"table-{name}"
    table = shape.table
    table.horz_banding = False
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)
    table.rows[0].height = Inches(header_h)
    for r in range(1, n_rows):
        table.rows[r].height = Inches(row_h)
    all_rows = [tuple(header)] + [tuple(r) for r in rows]
    for r, values in enumerate(all_rows):
        for c, value in enumerate(values):
            cell = table.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(TEAL if r == 0 else (TINT2 if r % 2 else WHITE))
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            _add_runs(p, value, size, WHITE if r == 0 else INK, r == 0 or c == 0, BODY)
    return shape


def fitted_size(key: str, w: float, h: float, shots_dir: Path,
                crop: tuple[float, float, float, float] | None = None) -> tuple[float, float]:
    """The size (inches) the screenshot will be drawn at inside a w x h box."""
    path = shots_dir / f"{key}.png"
    if not path.exists():
        return w, h
    with Image.open(path) as img:
        iw, ih = img.size
    if crop:
        iw, ih = (crop[2] - crop[0]) * iw, (crop[3] - crop[1]) * ih
    scale = min(w / iw, h / ih)
    return iw * scale, ih * scale


def add_shot(slide, key: str, x: float, y: float, w: float, h: float, shots_dir: Path,
             crop: tuple[float, float, float, float] | None = None,
             center: bool = False) -> tuple[float, float, float, float]:
    """The screenshot, cropped (pixels really removed) and scaled to fit the box with its aspect
    ratio kept, or a labelled grey box. Returns the drawn (x, y, w, h)."""
    path = shots_dir / f"{key}.png"
    if path.exists():
        with Image.open(path) as img:
            img.load()
            if crop:
                iw0, ih0 = img.size
                left, top, right, bottom = crop
                img = img.crop((round(left * iw0), round(top * ih0), round(right * iw0),
                                round(bottom * ih0)))
            iw, ih = img.size
            buf = io.BytesIO()
            img.save(buf, format="PNG")
        scale = min(w / iw, h / ih)
        pw, ph = iw * scale, ih * scale
        px, py = (x + (w - pw) / 2 if center else x), y
        pic = slide.shapes.add_picture(buf, Inches(px), Inches(py), Inches(pw), Inches(ph))
        pic.name = f"shot-{key}"
        pic.line.color.rgb = rgb(MUTED)
        pic.line.width = Pt(0.75)
        return px, py, pw, ph
    desc = content.SCREENSHOTS[key]
    add_box(
        slide,
        f"shot-placeholder-{key}",
        x,
        y,
        w,
        h,
        GREY,
        line=MUTED,
        dash=True,
        paras=[
            {"text": f"Screenshot needed: {key}", "bold": True, "size": 14},
            {"text": desc, "size": 14},
            {"text": f"Save as screenshots/{key}.png, then run make deck.",
             "size": 12, "color": MUTED},
        ],  # fmt: skip
        anchor=MSO_ANCHOR.MIDDLE,
        space_after=6,
    )
    return x, y, w, h


# ---------------------------------------------------------------- slide scaffolding


class Deck:
    def __init__(self, shots_dir: Path):
        self.prs = Presentation()
        self.prs.slide_width = Inches(SLIDE_W)
        self.prs.slide_height = Inches(SLIDE_H)
        self.shots_dir = shots_dir
        self.count = 0

    def new_slide(self, title: str, notes: str, dark: bool = False, title_box=TITLE_BOX,
                  title_size: float = 32):  # fmt: skip
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[5])  # "Title Only"
        self.count += 1
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb(TEAL if dark else BG)
        t = slide.shapes.title
        t.left, t.top, t.width, t.height = (Inches(v) for v in title_box)
        _fill_frame(
            t.text_frame,
            [{"text": title, "font": HEAD, "bold": True, "size": title_size,
              "color": WHITE if dark else TEAL}],
            title_size, TEAL, True, HEAD, PP_ALIGN.LEFT, MSO_ANCHOR.TOP, 0, False,
            (0, 0, 0, 0),
        )  # fmt: skip
        slide.notes_slide.notes_text_frame.text = notes
        return slide

    def number(self, slide, dark: bool = False) -> None:
        add_text(slide, "slide-number", SLIDE_W - M - 0.8, 6.75, 0.8, 0.25, [str(self.count)],
                 size=10, color=TEAL_MID if dark else MUTED, align=PP_ALIGN.RIGHT)  # fmt: skip


# ---------------------------------------------------------------- shared drawings


def draw_islands(slide, x: float, y: float, w: float, h: float, connected: bool,
                 on_dark: bool) -> None:  # fmt: skip
    """Four project islands with people dots. Connected: a network. Otherwise: dashed, with '?'."""
    centers = [(0.22, 0.2), (0.78, 0.2), (0.22, 0.8), (0.78, 0.8)]
    labels = ["Project A", "Project B", "Project C", "Project D"]
    iw, ih = w * 0.40, h * 0.26
    hub = (x + w / 2, y + h / 2)
    line_color = ACCENT if on_dark else MUTED
    for i, (cx, cy) in enumerate(centers):
        px, py = x + cx * w, y + cy * h
        end_x = hub[0] + (0.0 if connected else 0.0)
        if connected:
            add_arrow(slide, f"link-{i}", px, py, end_x, hub[1], ACCENT, 3, head=False)
        elif i < 3:
            nx, ny = x + centers[i + 1][0] * w, y + centers[i + 1][1] * h
            add_arrow(slide, f"gap-{i}", px, py, nx, ny, line_color, 1.75, dash=True, head=False)
            add_box(slide, f"unknown-{i}", (px + nx) / 2 - 0.2, (py + ny) / 2 - 0.2, 0.4, 0.4,
                    ACCENT, shape=MSO_SHAPE.OVAL, paras=["?"], size=14, bold=True,
                    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                    inset=(0, 0, 0, 0))  # fmt: skip
    for i, (cx, cy) in enumerate(centers):
        px, py = x + cx * w, y + cy * h
        add_box(slide, f"island-{i}", px - iw / 2, py - ih / 2, iw, ih, TINT, line=TEAL,
                shape=MSO_SHAPE.OVAL, paras=[labels[i]], size=12, bold=True, color=TEAL,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.TOP,
                inset=(0.05, 0.12, 0.05, 0))  # fmt: skip
        for k in range(3):
            add_box(slide, f"person-{i}-{k}", px - 0.45 + k * 0.32, py + 0.02, 0.26, 0.26,
                    TEAL, shape=MSO_SHAPE.OVAL)  # fmt: skip
    if connected:
        add_box(slide, "hub", hub[0] - 0.75, hub[1] - 0.35, 1.5, 0.7, ACCENT,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, paras=["Matchmaker"], size=14, bold=True,
                color=INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                inset=(0.04, 0.04, 0.04, 0.04))  # fmt: skip


def card(slide, name, x, y, w, h, head: str, body: str | list, fill=TINT, color=INK,
         head_size: float = 16, body_size: float = 14, line=None):  # fmt: skip
    paras = [{"text": head, "bold": True, "size": head_size, "space_after": 3}]
    for b in [body] if isinstance(body, str) else body:
        paras.append({"size": body_size, **b} if isinstance(b, dict) else
                     {"text": b, "size": body_size})
    return add_box(slide, name, x, y, w, h, fill, line=line, paras=paras, color=color)


# ---------------------------------------------------------------- slide kinds


def s_title(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"], dark=True, title_box=(M, 1.6, 7.2, 1.8),
                    title_size=40)  # fmt: skip
    add_text(s, "pitch", M, 3.7, 7.0, 1.0, [c["pitch"]], size=22, color=WHITE, bold=True)
    add_text(s, "sub", M, 4.85, 7.0, 1.0, [c["sub"]], size=16, color=TINT)
    add_text(s, "tag", M, 6.3, 7.0, 0.35, [c["tag"]], size=14, color=ACCENT_TINT)
    draw_islands(s, 8.0, 1.2, 4.83, 5.2, connected=True, on_dark=True)


def s_problem(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_text(s, "bullets", M, TOP + 0.1, 6.8, 3.1, c["bullets"], size=18, bullet=True,
             space_after=12)  # fmt: skip
    add_text(s, "jobs-label", M, 4.2, 6.8, 0.3, [c["jobs_label"]], size=16, bold=True, color=TEAL)
    for i, job in enumerate(c["jobs"]):
        add_box(s, f"job-{job}", M + i * 1.72, 4.65, 1.6, 0.7, TEAL,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, paras=[job], size=16, bold=True, color=WHITE,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
    draw_islands(s, 7.7, 1.6, 5.13, 4.9, connected=False, on_dark=False)
    d.number(s)


def s_goals(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_text(s, "jobs-label", M, TOP, 6.0, 0.3, [c["jobs_label"]], size=18, bold=True, color=TEAL)
    for i, (verb, what) in enumerate(c["jobs"]):
        y = 2.05 + i * 1.12
        add_box(s, f"job-{verb}", M, y, 1.5, 0.9, TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                paras=[verb], size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
                anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
        add_arrow(s, f"job-arrow-{i}", M + 1.5, y + 0.45, M + 1.85, y + 0.45, ACCENT, 2.5)
        add_text(s, f"job-text-{i}", M + 2.0, y, 4.3, 0.9, [what], size=16,
                 anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
    add_text(s, "done-label", 7.2, TOP, 5.6, 0.3, [c["done_label"]], size=18, bold=True,
             color=TEAL)  # fmt: skip
    for i, item in enumerate(c["done"]):
        y = 2.05 + i * 1.12
        add_box(s, f"done-card-{i}", 7.2, y, 5.63, 0.95, TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        add_box(s, f"done-dot-{i}", 7.4, y + 0.3, 0.35, 0.35, ACCENT, shape=MSO_SHAPE.OVAL)
        add_text(s, f"done-{i}", 8.0, y + 0.05, 4.7, 0.85, [item], size=16,
                 anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
    d.number(s)


def s_architecture(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])

    def two(box, name, x, y, w, h, fill, line=None, head_color=INK):
        head, body = box[0], box[1:]
        return card(s, name, x, y, w, h, head, list(body), fill=fill, line=line, color=head_color)

    two(c["people"], "people", M, 3.1, 2.3, 1.3, TINT, line=TEAL)
    add_box(s, "app", 3.5, TOP, 3.7, 4.85, TINT2, line=TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(s, "app-head", 3.7, TOP + 0.15, 3.3, 0.35, [c["app"][0]], size=18, bold=True,
             color=TEAL)  # fmt: skip
    for i, label in enumerate(c["app"][1:]):
        y = 2.65 + i * 1.75
        add_box(s, f"app-part-{i}", 3.75, y, 3.2, 1.2, TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                paras=[label], size=16, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE,
                align=PP_ALIGN.CENTER)  # fmt: skip
    add_arrow(s, "react-to-api", 5.35, 3.85, 5.35, 4.4, ACCENT)
    two(c["lakebase"], "lakebase", 8.4, TOP, 4.43, 1.1, TINT, line=TEAL)
    two(c["warehouse"], "warehouse", 8.4, 3.25, 4.43, 1.1, TINT, line=TEAL)
    two(c["pipeline"], "pipeline", 8.4, 5.1, 2.0, 1.45, ACCENT_TINT, line=ACCENT)
    two(c["files"], "files", 10.85, 5.1, 1.98, 1.45, GREY, line=MUTED)
    add_arrow(s, "people-to-app", 2.8, 3.75, 3.5, 3.75)
    add_arrow(s, "app-to-lakebase", 7.2, 2.0, 8.4, 2.0)
    add_arrow(s, "app-to-warehouse", 7.2, 3.8, 8.4, 3.8)
    add_arrow(s, "pipeline-to-warehouse", 9.4, 5.1, 9.4, 4.35, ACCENT)
    add_arrow(s, "files-to-pipeline", 10.85, 5.8, 10.4, 5.8, ACCENT)
    d.number(s)


def s_process(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    n = len(c["steps"])
    bw = 2.2
    gap = (CW - n * bw) / (n - 1)
    for i, step in enumerate(c["steps"]):
        x = M + i * (bw + gap)
        hot = i == 2  # the cross-model review is the point of this slide
        add_box(s, f"step-{i}", x, TOP, bw, 1.0, ACCENT if hot else TEAL,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, paras=[step], size=14, bold=True,
                color=INK if hot else WHITE, anchor=MSO_ANCHOR.MIDDLE,
                align=PP_ALIGN.CENTER)  # fmt: skip
        if i < n - 1:
            add_arrow(s, f"step-arrow-{i}", x + bw + 0.04, TOP + 0.5, x + bw + gap - 0.04,
                      TOP + 0.5, MUTED, 2)  # fmt: skip
    card(s, "ai-panel", M, 2.8, 6.0, 2.3, c["ai_label"],
         [{"text": t, "bullet": True, "space_after": 8} for t in c["ai"]], fill=TINT,
         head_size=20, body_size=16)  # fmt: skip
    card(s, "me-panel", 6.83, 2.8, 6.0, 2.3, c["me_label"],
         [{"text": t, "bullet": True, "space_after": 8} for t in c["me"]], fill=ACCENT_TINT,
         head_size=20, body_size=16)  # fmt: skip
    add_box(s, "numbers", M, 5.45, CW, 0.9, TEAL, paras=[c["numbers"]], size=16, bold=True,
            color=WHITE, anchor=MSO_ANCHOR.MIDDLE, inset=(0.2, 0.05, 0.2, 0.05))  # fmt: skip
    d.number(s)


def s_decision(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_text(s, "options-label", M, TOP, 6.6, 0.3, ["Options"], size=14, bold=True, color=MUTED)
    for i, opt in enumerate(c["options"]):
        y = 1.85 + i * 1.57
        chosen = opt.get("chosen", False)
        text_color = WHITE if chosen else INK
        paras = [
            {"text": opt["name"], "bold": True, "size": 16, "space_after": 3, "color": text_color},
            {"text": opt["desc"], "size": 14, "color": text_color},
        ]
        if chosen:  # a first line in the accent colour marks the choice
            paras.insert(0, {"text": "CHOSEN", "bold": True, "size": 12, "color": ACCENT,
                             "space_after": 2})  # fmt: skip
        add_box(s, f"option-{i}", M, y, 6.6, 1.45, TEAL if chosen else TINT,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, paras=paras,
                line=ACCENT if chosen else None, line_w=3, anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
    card(s, "tradeoff", 7.4, 1.85, 5.43, 2.0, "The trade-off", c["tradeoff"], fill=WHITE,
         line=TEAL, head_size=18, body_size=16)  # fmt: skip
    card(s, "why", 7.4, 4.05, 5.43, 2.4, "Why I chose it", c["why"], fill=ACCENT_TINT,
         head_size=18, body_size=16)  # fmt: skip
    d.number(s)


def s_hero(d: Deck, c: dict) -> None:
    """One large screenshot on the left, a short callout column on the right."""
    s = d.new_slide(c["title"], c["notes"])
    _, _, pw, ph = add_shot(s, c["key"], M, TOP, 8.9, 5.0, d.shots_dir, c.get("crop"))
    cx = M + pw + 0.3
    cw = M + CW - cx
    paras = [{"text": c["label"], "bold": True, "size": 18, "color": TEAL, "space_after": 10}]
    paras += [{"text": t, "size": 16, "bullet": True, "space_after": 10} for t in c["callouts"]]
    add_text(s, "callouts", cx, TOP, cw, 5.0, paras, size=16)
    d.number(s)


def s_wide(d: Deck, c: dict) -> None:
    """A wide screenshot across the slide, with callout cards underneath."""
    s = d.new_slide(c["title"], c["notes"])
    crop = c.get("crop")
    _, ph = fitted_size(c["key"], CW, c["image_h"], d.shots_dir, crop)
    card_h = c.get("card_h", 1.45)
    top = TOP + max(0.0, (BOTTOM - TOP - ph - 0.25 - card_h) / 2)  # centre the block vertically
    add_shot(s, c["key"], M, top, CW, c["image_h"], d.shots_dir, crop, center=True)
    y = top + ph + 0.25
    n = len(c["callouts"])
    w = (CW - 0.2 * (n - 1)) / n
    for i, callout in enumerate(c["callouts"]):
        if isinstance(callout, str):  # a single caption line
            add_box(s, f"callout-{i}", M, y, w, card_h, ACCENT_TINT, paras=[callout], size=14,
                    anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
        else:
            card(s, f"callout-{i}", M + i * (w + 0.2), y, w, card_h, callout[0], callout[1],
                 fill=ACCENT_TINT, head_size=18, body_size=16)  # fmt: skip
    d.number(s)


def s_cuts(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_text(s, "cut-label", M, TOP, 6.9, 0.3, [c["cut_label"]], size=18, bold=True, color=TEAL)
    step = (BOTTOM - 1.9) / len(c["cut"])
    for i, (head, body) in enumerate(c["cut"]):
        card(s, f"cut-{i}", M, 1.9 + i * step, 6.9, step - 0.1, head, body, fill=TINT)
    add_text(s, "known-label", 7.8, TOP, 5.03, 0.3, [c["known_label"]], size=18, bold=True,
             color=TEAL)  # fmt: skip
    for i, (head, body) in enumerate(c["known"]):
        card(s, f"known-{i}", 7.8, 1.9 + i * 1.57, 5.03, 1.45, head, body, fill=ACCENT_TINT)
    d.number(s)


def s_next(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    for i, (head, body) in enumerate(c["items"]):
        y = TOP + i * 1.04
        add_box(s, f"next-card-{i}", 1.35, y, CW - 0.85, 0.92, TINT,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                paras=[{"text": head, "bold": True, "size": 16, "space_after": 2},
                       {"text": body, "size": 14}],
                anchor=MSO_ANCHOR.MIDDLE, inset=(0.2, 0.04, 0.2, 0.04))  # fmt: skip
        add_box(s, f"next-number-{i}", M, y + 0.14, 0.64, 0.64, ACCENT, shape=MSO_SHAPE.OVAL,
                paras=[str(i + 1)], size=20, bold=True, align=PP_ALIGN.CENTER,
                anchor=MSO_ANCHOR.MIDDLE, inset=(0, 0, 0, 0))  # fmt: skip
    d.number(s)


def s_divider(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"], dark=True, title_box=(M, 1.2, CW, 0.9),
                    title_size=40)  # fmt: skip
    cols, h, gap_y = 3, 0.7, 0.15
    w = (CW - 0.3 * (cols - 1)) / cols
    for i, item in enumerate(c["items"]):
        x = M + (i % cols) * (w + 0.3)
        y = 2.9 + (i // cols) * (h + gap_y)
        add_box(s, f"divider-item-{i}", x, y, w, h, TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                paras=[item], size=16, bold=True, color=TEAL, anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
    d.number(s, dark=True)


def s_ui_map(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_box(s, "layout", M, TOP, CW, 0.6, TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            paras=[f"**{c['layout'][0]}**: {c['layout'][1]}"], size=14, color=WHITE,
            anchor=MSO_ANCHOR.MIDDLE, inset=(0.2, 0.04, 0.2, 0.04))  # fmt: skip
    add_text(s, "routes-label", M, 2.2, 6, 0.25, ["Pages (react-router routes)"], size=12,
             bold=True, color=MUTED)  # fmt: skip
    n = len(c["routes"])
    gap = 0.13
    w = (CW - gap * (n - 1)) / n
    for i, (path, name, detail) in enumerate(c["routes"]):
        add_box(s, f"route-{i}", M + i * (w + gap), 2.5, w, 1.2, TINT, line=TEAL,
                paras=[{"text": path, "size": 11, "bold": True, "color": TEAL, "space_after": 2},
                       {"text": name, "size": 14, "bold": True, "space_after": 2},
                       {"text": detail, "size": 12}],
                inset=(0.08, 0.06, 0.08, 0.04))  # fmt: skip
    add_text(s, "shared-label", M, 3.85, 6, 0.25, ["Shared components"], size=12, bold=True,
             color=MUTED)  # fmt: skip
    n = len(c["shared"])
    w = (CW - gap * (n - 1)) / n
    for i, (name, detail) in enumerate(c["shared"]):
        add_box(s, f"shared-{i}", M + i * (w + gap), 4.15, w, 1.0, WHITE, line=TEAL,
                paras=[{"text": name, "size": 12, "bold": True, "space_after": 2},
                       {"text": detail, "size": 12}],
                inset=(0.05, 0.06, 0.05, 0.04))  # fmt: skip
    add_text(s, "data-label", M, 5.3, 6, 0.25, ["Data layer"], size=12, bold=True, color=MUTED)
    n = len(c["data"])
    gap = 0.9
    w = (CW - gap * (n - 1)) / n
    for i, (name, detail) in enumerate(c["data"]):
        x = M + i * (w + gap)
        add_box(s, f"data-{i}", x, 5.6, w, 0.95, ACCENT_TINT, line=ACCENT,
                paras=[{"text": name, "size": 13, "bold": True, "space_after": 2},
                       {"text": detail, "size": 12}],
                inset=(0.1, 0.06, 0.1, 0.04))  # fmt: skip
        if i < n - 1:
            add_arrow(s, f"data-arrow-{i}", x + w + 0.08, 6.07, x + w + gap - 0.08, 6.07, ACCENT)
    d.number(s)


ERD_GRID = {  # table -> (column, row)
    "client": (0, 0), "consultant_skill": (2, 0), "skill": (3, 0),
    "project": (0, 1), "assignment": (1, 1), "consultant": (2, 1), "request": (3, 1),
}  # fmt: skip


def s_erd(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    bw = 2.5
    gap = (CW - 4 * bw) / 3
    rows = [(TOP + 0.05, 1.8), (4.0, 2.55)]
    pos = {}
    for name, (col, row) in ERD_GRID.items():
        x = M + col * (bw + gap)
        y, h = rows[row]
        pos[name] = (x, y, h)
        lines = c["tables"][name]
        add_box(s, f"erd-{name}-head", x, y, bw, 0.38, TEAL, paras=[name], size=13, bold=True,
                color=WHITE, anchor=MSO_ANCHOR.MIDDLE, inset=(0.1, 0.02, 0.1, 0.02))  # fmt: skip
        add_box(s, f"erd-{name}", x, y + 0.38, bw, h - 0.38, WHITE, line=TEAL,
                paras=[{"text": t, "size": 11, "space_after": 2} for t in lines],
                inset=(0.1, 0.06, 0.1, 0.04))  # fmt: skip

    def label(text, x, y, w=0.78):
        add_text(s, f"on-delete-{text.lower()}", x, y, w, 0.22, [text], size=10, color=MUTED,
                 align=PP_ALIGN.CENTER)  # fmt: skip

    def right(name):
        return pos[name][0] + bw

    def hy(name):  # y of the header middle, where horizontal arrows attach
        return pos[name][1] + 0.19

    # horizontal arrows: child -> parent
    add_arrow(s, "fk-assignment-project", pos["assignment"][0], hy("assignment"),
              right("project"), hy("project"))  # fmt: skip
    label("CASCADE", right("project"), hy("project") - 0.27, gap)
    add_arrow(s, "fk-assignment-consultant", right("assignment"), hy("assignment"),
              pos["consultant"][0], hy("consultant"))  # fmt: skip
    label("CASCADE", right("assignment"), hy("assignment") - 0.27, gap)
    add_arrow(s, "fk-request-consultant", pos["request"][0], hy("request"),
              right("consultant"), hy("consultant"))  # fmt: skip
    label("RESTRICT", right("consultant"), hy("consultant") - 0.27, gap)
    add_arrow(s, "fk-consultant_skill-skill", right("consultant_skill"), hy("consultant_skill"),
              pos["skill"][0], hy("skill"))  # fmt: skip
    label("CASCADE", right("consultant_skill"), hy("consultant_skill") - 0.27, gap)
    # vertical arrows
    r1_bottom = rows[0][0] + rows[0][1]
    r2_top = rows[1][0]
    for child, parent, word in [("project", "client", "RESTRICT"),
                                ("consultant_skill", "consultant", "CASCADE"),
                                ("request", "skill", "RESTRICT")]:  # fmt: skip
        cx = pos[child][0] + bw / 2
        if child == "consultant_skill":
            add_arrow(s, f"fk-{child}-{parent}", cx, r1_bottom, cx, r2_top)
        else:
            add_arrow(s, f"fk-{child}-{parent}", cx, r2_top, cx, r1_bottom)
        add_text(s, f"on-delete-{child}", cx + 0.1, r1_bottom + 0.2, 0.9, 0.22, [word], size=10,
                 color=MUTED)  # fmt: skip
    legend = c["legend"]
    legend_x = M + bw + 0.15
    legend_w = pos["consultant_skill"][0] - gap * 0.5 - legend_x
    add_box(s, "erd-legend", legend_x, rows[0][0], legend_w, rows[0][1],
            ACCENT_TINT,
            paras=[{"text": legend[0], "bold": True, "size": 13, "space_after": 3}]
            + [{"text": t, "size": 12, "space_after": 3} for t in legend[1:]],
            inset=(0.12, 0.08, 0.1, 0.05))  # fmt: skip
    d.number(s)


def s_api(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    widths = [[2.93] * 4, [2.93, 2.93, 2.2, 3.67]]
    flat = iter(c["groups"])
    for r, row in enumerate(widths):
        x = M
        for w in row:
            name, routes = next(flat)
            add_box(s, f"api-{name}", x, TOP + r * 1.35, w, 1.25, TINT, line=TEAL,
                    paras=[{"text": name, "size": 14, "bold": True, "color": TEAL,
                            "space_after": 4}]
                    + [{"text": t, "size": 12, "space_after": 2} for t in routes],
                    inset=(0.12, 0.08, 0.1, 0.05))  # fmt: skip
            x += w + 0.2
    n = len(c["callouts"])
    w = (CW - 0.2 * (n - 1)) / n
    for i, (head, body) in enumerate(c["callouts"]):
        card(s, f"callout-{i}", M + i * (w + 0.2), 4.2, w, 2.35, head, body, fill=ACCENT_TINT,
             head_size=16, body_size=14)  # fmt: skip
    d.number(s)


def label(slide, name, x, y, w, h, text, align=PP_ALIGN.LEFT):
    add_text(slide, f"label-{name}", x, y, w, h, [text], size=11, color=INK, space_after=0,
             align=align)  # fmt: skip


def s_system(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    lab = c["labels"]

    def box(key, x, y, w, h, fill, line=TEAL):
        card(s, key, x, y, w, h, c[key][0], list(c[key][1:]), fill=fill, line=line,
             head_size=14, body_size=12)  # fmt: skip

    box("browser", M, 2.45, 1.5, 1.6, TINT)
    add_box(s, "app", 3.4, TOP, 3.2, 3.65, TINT2, line=TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(s, "app-head", 3.55, TOP + 0.12, 2.9, 0.5, [c["app"][0]], size=14, bold=True,
             color=TEAL)  # fmt: skip
    for i, text in enumerate(c["app"][1:]):
        add_box(s, f"app-part-{i}", 3.55, 2.35 + i * 1.35, 2.9, 1.1, TEAL,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, paras=[text], size=14, bold=True, color=WHITE,
                anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)  # fmt: skip
    box("lakebase", 8.0, TOP, 4.83, 0.95, TINT)
    box("warehouse", 8.0, 2.8, 4.83, 0.95, TINT)
    box("gold", 8.0, 4.1, 4.83, 0.85, TINT)
    box("volume", 8.0, 5.3, 2.1, 1.3, GREY, line=MUTED)
    box("pipeline", 10.73, 5.3, 2.1, 1.3, ACCENT_TINT, line=ACCENT)
    add_box(s, "bundle", M, 5.45, 6.1, 1.15, WHITE, line=ACCENT, dash=True,
            paras=[{"text": c["bundle"][0], "bold": True, "size": 14, "space_after": 3},
                   {"text": c["bundle"][1], "size": 14}])  # fmt: skip
    add_arrow(s, "browser-to-app", 2.0, 3.25, 3.4, 3.25)
    label(s, "browser-app", 2.07, 3.32, 1.3, 0.65, lab["browser_app"])
    add_arrow(s, "app-to-lakebase", 6.6, 1.925, 8.0, 1.925)
    label(s, "app-lakebase", 6.68, 1.98, 1.25, 0.8, lab["app_lakebase"])
    add_arrow(s, "app-to-warehouse", 6.6, 3.275, 8.0, 3.275)
    label(s, "app-warehouse", 6.68, 3.33, 1.25, 0.65, lab["app_warehouse"])
    add_arrow(s, "warehouse-to-gold", 10.4, 3.75, 10.4, 4.1)
    label(s, "warehouse-gold", 10.5, 3.78, 0.9, 0.3, lab["warehouse_gold"])
    add_arrow(s, "pipeline-to-gold", 11.78, 5.3, 11.78, 4.95, ACCENT)
    label(s, "pipeline-gold", 11.88, 4.98, 0.9, 0.3, lab["pipeline_gold"])
    add_arrow(s, "volume-to-pipeline", 10.1, 5.95, 10.73, 5.95, ACCENT)
    label(s, "volume-pipeline", 10.1, 5.62, 0.63, 0.3, lab["volume_pipeline"], PP_ALIGN.CENTER)
    add_arrow(s, "app-to-volume", 6.6, 4.85, 8.0, 5.55)
    label(s, "app-volume", 6.68, 4.05, 1.25, 0.8, lab["app_volume"])
    add_arrow(s, "bundle-to-app", 5.0, 5.45, 5.0, 5.1, ACCENT, dash=True)
    label(s, "bundle-app", 5.1, 5.15, 0.9, 0.3, lab["bundle_app"])
    add_arrow(s, "bundle-to-volume", 6.6, 6.05, 8.0, 6.05, ACCENT, dash=True)
    label(s, "bundle-volume", 6.8, 5.75, 0.9, 0.3, lab["bundle_volume"])
    d.number(s)


def s_chain(d: Deck, c: dict) -> None:
    """Boxes in a snake: row 1 left to right, row 2 right to left, with a closing strip."""
    s = d.new_slide(c["title"], c["notes"])
    bw, h = 2.2, 1.5
    gap = (CW - 5 * bw) / 4
    ys = [TOP, 3.25]
    slots = [M + i * (bw + gap) for i in range(5)]
    for r, row in enumerate(c["rows"]):
        xs = slots if r % 2 == 0 else slots[::-1]
        for i, (head, detail) in enumerate(row):
            x = xs[i]
            card(s, f"chain-{r}-{i}", x, ys[r], bw, h, head, detail, fill=TINT, line=TEAL,
                 head_size=14, body_size=14)  # fmt: skip
            if i < len(row) - 1:
                y = ys[r] + h / 2
                if r % 2 == 0:
                    add_arrow(s, f"chain-arrow-{r}-{i}", x + bw + 0.04, y, x + bw + gap - 0.04, y)
                else:
                    add_arrow(s, f"chain-arrow-{r}-{i}", x - 0.04, y, x - gap + 0.04, y)
        if r == 0 and len(c["rows"]) > 1:
            cx = xs[len(row) - 1] + bw / 2
            add_arrow(s, "chain-down", cx, ys[0] + h, cx, ys[1], ACCENT)
        if r == 1 and "extra" in c:
            x = xs[len(row)]
            card(s, "chain-extra", x, ys[1], bw, h, c["extra"][0], c["extra"][1],
                 fill=ACCENT_TINT, line=ACCENT, head_size=14, body_size=14)  # fmt: skip
    card(s, "chain-strip", M, 5.0, CW, 1.3, c["strip_label"], c["strip"], fill=WHITE,
         line=TEAL, head_size=16, body_size=14)  # fmt: skip
    d.number(s)


def s_stages(d: Deck, c: dict) -> None:
    """Two branches from one generator; no arrow joins gold to Lakebase."""
    s = d.new_slide(c["title"], c["notes"])
    gap = 0.28
    w = (CW - gap * 5) / 6
    xs = [M + i * (w + gap) for i in range(6)]
    y_a, h_a, y_b, h_b = 1.8, 1.5, 3.85, 1.3
    add_text(s, "label-a", M, TOP, 7, 0.3, [c["label_a"]], size=14, bold=True, color=TEAL)
    fills_a = [GREY, TINT, TEAL_MID, ACCENT, TINT, TINT]
    for i, (head, body) in enumerate(c["branch_a"]):
        card(s, f"stage-a-{i}", xs[i], y_a, w, h_a, head, body, fill=fills_a[i], line=TEAL,
             head_size=14, body_size=14)  # fmt: skip
        if i < 5:
            add_arrow(s, f"stage-a-arrow-{i}", xs[i] + w + 0.03, y_a + h_a / 2,
                      xs[i + 1] - 0.03, y_a + h_a / 2)  # fmt: skip
    for i, (head, body) in enumerate(c["branch_b"]):
        card(s, f"stage-b-{i}", xs[i], y_b, w, h_b, head, body, fill=ACCENT_TINT, line=ACCENT,
             head_size=14, body_size=14)  # fmt: skip
        if i < 3:
            add_arrow(s, f"stage-b-arrow-{i}", xs[i] + w + 0.03, y_b + h_b / 2,
                      xs[i + 1] - 0.03, y_b + h_b / 2, ACCENT)  # fmt: skip
    cx = xs[0] + w / 2
    add_arrow(s, "stage-render-arrow", cx, y_b, cx, y_a + h_a, ACCENT)
    label(s, "render", cx + 0.1, y_a + h_a + 0.12, 1.7, 0.45, c["render_label"])
    add_text(s, "label-b", xs[4], y_b, 2 * w + gap, 0.6, [c["label_b"]], size=14, bold=True,
             color=TEAL)  # fmt: skip
    card(s, "stages-strip", M, 5.4, CW, 1.15, c["strip_label"], c["strip"], fill=WHITE,
         line=ACCENT, head_size=16, body_size=14)  # fmt: skip
    d.number(s)


def s_stage_bronze(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_text(s, "intro", M, TOP, CW, 0.3, [c["intro"]], size=16, color=MUTED)
    for i, (src, wrinkles, table, columns) in enumerate(c["rows"]):
        y = 1.95 + i * 1.15
        card(s, f"source-{i}", M, y, 5.0, 1.1, src, wrinkles, fill=GREY, line=MUTED,
             head_size=14, body_size=14)  # fmt: skip
        add_arrow(s, f"to-bronze-{i}", M + 5.05, y + 0.55, M + 5.55, y + 0.55)
        card(s, f"bronze-{i}", M + 5.6, y, CW - 5.6, 1.1, table, columns, fill=TINT, line=TEAL,
             head_size=14, body_size=14)  # fmt: skip
    d.number(s)


def s_stage_silver(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_table(s, "silver", M, TOP, [3.4, 1.6, CW - 5.0], c["headers"], c["rows"], header_h=0.38,
              row_h=0.34)  # fmt: skip
    add_text(s, "total", M, 4.98, CW, 0.3, [c["total"]], size=14, bold=True, color=TEAL)
    n = len(c["examples"])
    w = (CW - 0.2 * (n - 1)) / n
    for i, (head, body) in enumerate(c["examples"]):
        card(s, f"example-{i}", M + i * (w + 0.2), 5.4, w, 1.15, head, body, fill=ACCENT_TINT,
             head_size=14, body_size=14)  # fmt: skip
    d.number(s)


def s_stage_gold(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    for i, (table, columns, meaning, route, shape) in enumerate(c["rows"]):
        y = TOP + i * 1.28
        card(s, f"gold-{i}", M, y, 6.2, 1.15, table, [columns, meaning], fill=ACCENT_TINT,
             line=ACCENT, head_size=14, body_size=14)  # fmt: skip
        add_arrow(s, f"gold-to-api-{i}", M + 6.25, y + 0.57, M + 6.65, y + 0.57)
        card(s, f"api-shape-{i}", M + 6.7, y, CW - 6.7, 1.15, route, shape, fill=TINT, line=TEAL,
             head_size=14, body_size=14)  # fmt: skip
    n = len(c["shapes"])
    w = (CW - 0.2 * (n - 1)) / n
    for i, (head, body) in enumerate(c["shapes"]):
        card(s, f"shape-{i}", M + i * (w + 0.2), 5.4, w, 1.15, head, body, fill=WHITE,
             line=TEAL, head_size=14, body_size=14)  # fmt: skip
    d.number(s)


def s_table(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_table(s, c["title"].split()[0].lower(), M, TOP, c["widths"], c["headers"], c["rows"],
              header_h=0.4, row_h=c["row_h"])  # fmt: skip
    d.number(s)


def s_security_testing(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    card(s, "security", M, TOP, 6.3, 5.1, c["security_label"],
         [{"text": t, "bullet": True, "space_after": 8} for t in c["security"]],
         fill=TINT, head_size=20, body_size=16)  # fmt: skip
    x0 = 7.2
    add_text(s, "tests-label", x0, TOP, 5.63, 0.3, [c["tests_label"]], size=16, bold=True,
             color=TEAL)  # fmt: skip
    top = max(n for _, n in c["tests"])
    for i, (label, n) in enumerate(c["tests"]):
        y = 1.95 + i * 0.38
        add_text(s, f"test-label-{i}", x0, y, 0.9, 0.3, [label], size=12, anchor=MSO_ANCHOR.MIDDLE)
        bar_w = max(0.06, 3.6 * n / top)
        add_box(s, f"test-bar-{i}", x0 + 1.0, y + 0.03, bar_w, 0.24, TEAL if i < len(c["tests"]) - 1
                else ACCENT)  # fmt: skip
        add_text(s, f"test-n-{i}", x0 + 1.0 + bar_w + 0.1, y, 0.7, 0.3, [str(n)], size=12,
                 bold=True, anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
    add_text(s, "tests-note", x0, 5.2, 5.63, 1.35, [c["tests_note"]], size=14)
    d.number(s)


def s_review_loop(d: Deck, c: dict) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_text(s, "rounds-label", M, TOP, 5.0, 0.3, [c["rounds_label"]], size=16, bold=True,
             color=TEAL)  # fmt: skip
    top = max(n for _, n in c["rounds"])
    for i, (label, n) in enumerate(c["rounds"]):
        y = 1.95 + i * 0.57
        add_text(s, f"round-label-{i}", M, y, 0.9, 0.4, [label], size=14,
                 anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
        bar_w = 3.2 * n / top
        add_box(s, f"round-bar-{i}", M + 1.0, y + 0.05, bar_w, 0.3, ACCENT if n == top else TEAL)
        add_text(s, f"round-n-{i}", M + 1.0 + bar_w + 0.1, y, 0.5, 0.4, [str(n)], size=14,
                 bold=True, anchor=MSO_ANCHOR.MIDDLE)  # fmt: skip
    card(s, "caught", 5.9, TOP, 6.93, 2.3, c["caught_label"],
         [{"text": t, "bullet": True} for t in c["caught"]], fill=TINT, head_size=18,
         body_size=16)  # fmt: skip
    card(s, "skipped", 5.9, 3.95, 6.93, 2.6, c["skipped_label"],
         [{"text": t, "bullet": True} for t in c["skipped"]], fill=ACCENT_TINT, head_size=18,
         body_size=16)  # fmt: skip
    d.number(s)


def s_table_slide(d: Deck, c: dict, widths: list[float], row_h: float, source: str | None) -> None:
    s = d.new_slide(c["title"], c["notes"])
    add_table(s, c["title"].split()[0].lower(), M, TOP, widths, c["headers"], c["rows"],
              header_h=0.4, row_h=row_h)  # fmt: skip
    if source:
        add_text(s, "source", M, 6.62, 6, 0.25, [source], size=10, color=MUTED)
    d.number(s)


def s_ai_vs_me(d: Deck, c: dict) -> None:
    s_table_slide(d, c, [2.0, 5.0, 5.333], 0.66, c["source"])


def s_requirements(d: Deck, c: dict) -> None:
    s_table_slide(d, c, [0.9, 6.0, 5.433], 0.38, None)


KINDS = {
    "title": s_title, "problem": s_problem, "goals": s_goals, "architecture": s_architecture,
    "process": s_process, "decision": s_decision, "hero": s_hero, "wide": s_wide, "cuts": s_cuts,
    "next": s_next, "divider": s_divider, "ui_map": s_ui_map, "erd": s_erd, "api": s_api,
    "system": s_system, "chain": s_chain, "stages": s_stages,
    "stage_bronze": s_stage_bronze, "stage_silver": s_stage_silver,
    "stage_gold": s_stage_gold, "table": s_table, "security_testing": s_security_testing,
    "review_loop": s_review_loop, "ai_vs_me": s_ai_vs_me, "requirements": s_requirements,
}  # fmt: skip


def build(out_path: Path | str = DEFAULT_OUT, screenshots_dir: Path | str = DEFAULT_SHOTS) -> Path:
    """Build the deck and return its path. A screenshot not yet taken becomes a placeholder."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    deck = Deck(Path(screenshots_dir))
    for c in content.MAIN + content.TECH + content.BACKUP:
        KINDS[c["kind"]](deck, c)
    props = deck.prs.core_properties
    props.title = "Skill & Knowledge Matchmaker"
    props.author = ""
    props.last_modified_by = ""
    props.comments = "Built by scripts/build_deck.py from scripts/deck_content.py"
    deck.prs.save(str(out))
    return out


def main() -> None:
    out = build()
    missing = [k for k in content.SCREENSHOTS if not (DEFAULT_SHOTS / f"{k}.png").exists()]
    print(f"Wrote {out} ({len(content.MAIN)} main + {len(content.TECH)} technical + "
          f"{len(content.BACKUP)} backup slides)")
    if missing:
        print(f"Placeholders (screenshot not found): {', '.join(missing)}")


if __name__ == "__main__":
    main()
