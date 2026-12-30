"""The presentation deck: built from one content file, checked through python-pptx.

These tests open the generated .pptx the way a reader would (slide titles, text, notes, pictures)
and assert what the plan promises: main and backup sections, every requirement and cut item named,
speaker notes everywhere, screenshots either real or clearly labelled placeholders, no email
addresses, text that fits its shape, and a consistent layout.
"""

import json
import re
import sys
from pathlib import Path

import pytest
from PIL import Image
from pptx import Presentation
from pptx.util import Emu

from app.generate import generate
from app.models import Base

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import build_deck  # noqa: E402
import deck_content  # noqa: E402
import deck_fit  # noqa: E402

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
SAFE_FONTS = {"Arial", "Calibri", "Cambria"}
CUT_ITEMS = [
    "Tier 3",
    "utilization",
    "time-zone overlap",
    "write workflows",
    "AI/BI dashboard",
    "Genie",
    "auth",
    "identity header",
    "query model",
    "re-reviewed",
    "cross-system joins",
]
FORBIDDEN_CLAIMS = [
    "everything you will see is fictional",
    "nothing private is shown",
    "only displayed",
    "only displays",
    "tests first",
]


@pytest.fixture(scope="module")
def deck_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    # An empty screenshots folder: every slot must fall back to a labelled placeholder.
    out = tmp_path_factory.mktemp("deck") / "matchmaker.pptx"
    build_deck.build(out, screenshots_dir=tmp_path_factory.mktemp("no-shots"))
    return out


@pytest.fixture(scope="module")
def prs(deck_path: Path) -> Presentation:
    return Presentation(str(deck_path))


@pytest.fixture(scope="module", params=["placeholders", "real screenshots"])
def deck_variant(request, tmp_path_factory: pytest.TempPathFactory) -> Presentation:
    """The deck built without screenshots and with the real ones in docs/presentation."""
    out = tmp_path_factory.mktemp("variant") / "matchmaker.pptx"
    if request.param == "placeholders":
        build_deck.build(out, screenshots_dir=tmp_path_factory.mktemp("none"))
    else:
        missing = [k for k in deck_content.SCREENSHOTS
                   if not (build_deck.DEFAULT_SHOTS / f"{k}.png").exists()]
        if missing:
            pytest.skip(f"screenshots not taken yet: {missing}")
        build_deck.build(out)
    return Presentation(str(out))


def slide_title(slide) -> str:
    return slide.shapes.title.text_frame.text if slide.shapes.title is not None else ""


def slide_text(slide, notes: bool = False) -> str:
    parts = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            parts.append(shape.text_frame.text)
        if shape.has_table:
            parts.extend(c.text for row in shape.table.rows for c in row.cells)
    if notes and slide.has_notes_slide:
        parts.append(slide.notes_slide.notes_text_frame.text)
    return "\n".join(parts)


def test_slide_size_is_16_by_9(prs):
    assert Emu(prs.slide_width).inches == pytest.approx(13.333, abs=0.01)
    assert Emu(prs.slide_height).inches == pytest.approx(7.5, abs=0.01)


def test_main_technical_and_backup_sections_exist_in_order(prs):
    titles = [slide_title(s) for s in prs.slides]
    tech = [i for i, t in enumerate(titles) if t == "Technical deep dive"]
    backup = [i for i, t in enumerate(titles) if t.startswith("Backup")]
    assert len(tech) == 1 and len(backup) == 1
    # Main slides, then the technical divider and slides, then the backup divider and slides.
    assert tech[0] == len(deck_content.MAIN)
    assert 13 <= len(deck_content.MAIN) <= 22  # the walkthrough slides grew the main deck
    assert backup[0] == tech[0] + len(deck_content.TECH)
    assert len(titles) == len(deck_content.MAIN) + len(deck_content.TECH) + len(
        deck_content.BACKUP
    )
    tech_titles = " ".join(titles[tech[0] + 1 : backup[0]]).lower()
    for word in ["system design", "request path", "data path", "erd", "bronze", "silver",
                 "gold", "databricks features", "choices", "ui components", "api design"]:
        assert word in tech_titles, word
    assert 11 <= len(titles[tech[0] + 1 : backup[0]]) <= 14
    backup_titles = " ".join(titles[backup[0] + 1 :]).lower()
    for word in ["pipeline in databricks", "security", "review loop", "ai helped", "requirements"]:
        assert word in backup_titles, word


def technical_slides(prs):
    start = len(deck_content.MAIN)
    return list(prs.slides)[start : start + len(deck_content.TECH)]


def slide_for_kind(prs, kind):
    slides = list(prs.slides)
    order = deck_content.MAIN + deck_content.TECH + deck_content.BACKUP
    return [s for s, c in zip(slides, order, strict=True) if c["kind"] == kind]


def test_every_technical_slide_has_substantial_notes(prs):
    for slide in technical_slides(prs):
        notes = slide.notes_slide.notes_text_frame.text
        assert len(notes) >= 300, slide_title(slide)
        assert "Likely question" in notes, slide_title(slide)


def test_erd_slide_lists_exactly_the_model_tables(prs):
    (slide,) = slide_for_kind(prs, "erd")
    heads = {
        sh.text_frame.text
        for sh in slide.shapes
        if sh.name.startswith("erd-") and sh.name.endswith("-head")
    }
    expected = {name.split(".", 1)[-1] for name in Base.metadata.tables}
    assert heads == expected and len(expected) == 7


def sql_objects() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {"bronze": set(), "silver": set(), "gold": set()}
    for path in (SCRIPTS.parent / "pipelines" / "matchmaker").glob("*.sql"):
        for name in re.findall(
            r"CREATE OR REFRESH (?:STREAMING TABLE|MATERIALIZED VIEW) (\w+)", path.read_text()
        ):
            found[name.split("_", 1)[0]].add(name)
    return found


def names_on(slide, layer: str) -> set[str]:
    text = slide_text(slide)
    return set(re.findall(rf"\b{layer}_[a-z_]+\b", text))


def test_stage_slides_name_exactly_the_pipeline_objects(prs):
    objects = sql_objects()
    assert (len(objects["bronze"]), len(objects["silver"]), len(objects["gold"])) == (4, 9, 3)
    (bronze,) = slide_for_kind(prs, "stage_bronze")
    (silver,) = slide_for_kind(prs, "stage_silver")
    (gold,) = slide_for_kind(prs, "stage_gold")
    assert names_on(bronze, "bronze") == objects["bronze"]
    assert names_on(silver, "silver") == objects["silver"]
    assert names_on(gold, "gold") == objects["gold"]


def test_expectation_count_matches_the_sql(prs):
    total = sum(
        path.read_text().count("CONSTRAINT ")
        for path in (SCRIPTS.parent / "pipelines" / "matchmaker").glob("*.sql")
    )
    (silver,) = slide_for_kind(prs, "stage_silver")
    assert f"{total} expectations in total" in slide_text(silver)
    table = next(sh for sh in silver.shapes if sh.has_table).table
    per_view = [int(r.cells[1].text) for r in list(table.rows)[1:]]
    assert sum(per_view) == total
    features = " ".join(slide_text(s) for s in slide_for_kind(prs, "table"))
    assert f"{total} expectations" in features


def test_api_slide_matches_the_openapi_routes(prs):
    spec = json.loads((SCRIPTS.parent / "backend" / "openapi.json").read_text())
    gets = {p for p, ops in spec["paths"].items() if "get" in ops}
    (slide,) = slide_for_kind(prs, "api")
    shown = set(re.findall(r"GET (/api/\S+)", slide_text(slide)))
    assert shown == gets
    assert f"{len(gets)} read-only routes" in slide_title(slide)
    assert all("get" in ops and len(ops) == 1 for ops in spec["paths"].values())


def connectors(slide):
    return [sh for sh in slide.shapes if sh.shape_type == 9]


def box_named(slide, name):
    return next(sh for sh in slide.shapes if sh.name == name)


def touches(connector_end: tuple[int, int], shape, slack: int = 91440) -> bool:
    x, y = connector_end
    return (
        shape.left - slack <= x <= shape.left + shape.width + slack
        and shape.top - slack <= y <= shape.top + shape.height + slack
    )


def test_system_slide_shows_app_identity_access_and_existing_resources(prs):
    (slide,) = slide_for_kind(prs, "system")
    text = slide_text(slide)
    for phrase in ["Existing project", "Existing warehouse", "no run_as set",
                   "App identity reads the volume (health check only)",
                   "References the existing Lakebase project and warehouse"]:
        assert phrase in text, phrase
    names = {c.name for c in connectors(slide)}
    assert {"app-to-lakebase", "app-to-warehouse", "app-to-volume"} <= names
    # the pipeline is fed by the volume, never by the app
    app_volume = next(c for c in connectors(slide) if c.name == "app-to-volume")
    assert touches((app_volume.end_x, app_volume.end_y), box_named(slide, "volume"))
    assert not touches((app_volume.end_x, app_volume.end_y), box_named(slide, "pipeline"))
    assert "single-page app (SPA)" in text


def test_stages_slide_has_two_branches_and_no_gold_to_lakebase_arrow(prs):
    (slide,) = slide_for_kind(prs, "stages")
    text = slide_text(slide)
    assert "not schemas or ids" in text
    assert "not with live Lakebase" in text
    gold, lakebase = box_named(slide, "stage-a-3"), box_named(slide, "stage-b-2")
    assert slide_text_of(gold).startswith("Gold") and slide_text_of(lakebase).startswith("Lakebase")
    for c in connectors(slide):
        begin, end = (c.begin_x, c.begin_y), (c.end_x, c.end_y)
        assert not (touches(begin, gold) and touches(end, lakebase)), c.name
        assert not (touches(begin, lakebase) and touches(end, gold)), c.name
    # every arrow stays inside one branch, except the render arrow from generator to files
    assert sum(1 for c in connectors(slide) if c.name.startswith("stage-a-arrow")) == 5
    assert sum(1 for c in connectors(slide) if c.name.startswith("stage-b-arrow")) == 3


def slide_text_of(shape) -> str:
    return shape.text_frame.text


def test_api_slide_states_the_real_envelopes_and_errors(prs):
    (slide,) = slide_for_kind(prs, "api")
    text = " ".join(slide_text(slide).split())
    for phrase in ["Paginated lists (consultants, projects, requests, skills)",
                   "Default limit 25, skills 100, max 100",
                   "Analytics and roadmap return just items",
                   "a list of field errors",
                   "401 only on /me and /me/profile",
                   "HTTP 200 and a status field"]:
        assert phrase in text, phrase


def test_abbreviations_are_expanded_and_example_matches_the_generator(prs):
    all_text = "\n".join(slide_text(s) for s in prs.slides)
    for phrase in ["professional services automation", "single-page app (SPA)",
                   "PK = primary key", "FK = foreign key"]:
        assert phrase in all_text, phrase
    data = generate()
    skill = next(x for x in data["skill"] if x["name"] == "Machine Learning")
    row = next(
        r for r in data["consultant_skill"]
        if r["consultant_id"] == 12 and r["skill_id"] == skill["id"]
    )
    assert (row["proficiency"], row["years_experience"]) == (3, 9)
    (silver,) = slide_for_kind(prs, "stage_silver")
    assert "proficiency 3, 9 years" in " ".join(slide_text(silver).split())
    assert "generated files" in slide_text(silver)


def test_features_slide_names_every_databricks_feature(prs):
    features = next(
        s for s in slide_for_kind(prs, "table") if slide_title(s).startswith("Databricks features")
    )
    text = slide_text(features)
    for name in ["Apps", "Lakebase", "SQL warehouse", "Unity Catalog", "Lakeflow",
                 "Auto Loader", "expectations", "Bundles"]:
        assert name in text, name


def test_every_requirement_and_cut_item_is_named(prs):
    text = "\n".join(slide_text(s, notes=True) for s in prs.slides)
    for n in range(1, 13):
        assert re.search(rf"\bR{n}\b", text), f"R{n} is not named anywhere"
    for item in CUT_ITEMS:
        assert item.lower() in text.lower(), f"cut item missing: {item}"


def test_every_slide_has_speaker_notes(deck_variant):
    prs = deck_variant
    for i, slide in enumerate(prs.slides, start=1):
        assert slide.has_notes_slide, f"slide {i} has no notes"
        assert len(slide.notes_slide.notes_text_frame.text.strip()) >= 80, f"slide {i} notes thin"


def test_no_empty_text_frames(prs):
    for i, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if shape.is_placeholder:
                assert shape.text_frame.text.strip(), f"slide {i}: empty placeholder {shape.name}"
            elif shape.has_text_frame and shape.name.startswith("txt-"):
                assert shape.text_frame.text.strip(), f"slide {i}: empty text box {shape.name}"


def test_every_screenshot_slot_is_a_placeholder_when_the_file_is_missing(prs):
    text = "\n".join(slide_text(s) for s in prs.slides)
    for key in deck_content.SCREENSHOTS:
        assert f"Screenshot needed: {key}" in text, key
    pictures = [sh for s in prs.slides for sh in s.shapes if sh.shape_type == 13]
    assert pictures == []


def test_a_real_screenshot_replaces_its_placeholder_and_is_really_cropped(tmp_path):
    shots = tmp_path / "shots"
    shots.mkdir()
    for name in ["01-home", "09-pipeline-graph"]:
        Image.new("RGB", (1600, 800), "white").save(shots / f"{name}.png")  # 2:1
    out = tmp_path / "d.pptx"
    build_deck.build(out, screenshots_dir=shots)
    deck = Presentation(str(out))
    text = "\n".join(slide_text(s) for s in deck.slides)
    assert "Screenshot needed: 01-home" not in text
    assert "Screenshot needed: 02-allocation-chart" in text  # others still placeholders
    (home,) = [sh for s in deck.slides for sh in s.shapes if sh.name == "shot-01-home"]
    (graph,) = [sh for s in deck.slides for sh in s.shapes if sh.name == "shot-09-pipeline-graph"]
    left, top, right, bottom = next(
        c["crop"] for c in deck_content.MAIN if c.get("key") == "01-home"
    )
    # the embedded pixels are the crop (the rest is gone from the file), and nothing is stretched
    assert home.image.size == (round(right * 1600) - round(left * 1600),
                               round(bottom * 800) - round(top * 800))
    assert home.width / home.height == pytest.approx(home.image.size[0] / home.image.size[1],
                                                     abs=0.01)
    assert graph.image.size == (1600, 800)
    assert graph.width / graph.height == pytest.approx(2.0, abs=0.01)


def test_all_ten_screenshots_are_real_cropped_and_large(deck_variant):
    pictures = [sh for s in deck_variant.slides for sh in s.shapes if sh.shape_type == 13]
    text = "\n".join(slide_text(s) for s in deck_variant.slides)
    if "Screenshot needed" in text:
        assert pictures == []  # the placeholder variant
        return
    keys = {sh.name.removeprefix("shot-") for sh in pictures}
    assert keys == set(deck_content.SCREENSHOTS)
    for sh in pictures:
        assert Emu(sh.width).inches >= 6.5, sh.name  # big enough to read at slide scale
    # the Catalog screenshot is cropped so the personal schema name and file paths are not in
    # the file at all: only a narrow slice of the original width is embedded
    rejects = next(sh for sh in pictures if sh.name == "shot-10-silver-rejects")
    assert rejects.image.size[0] < 0.4 * 1911


def test_privacy_and_identity_wording(prs):
    text = "\n".join(slide_text(s, notes=True) for s in prs.slides).lower()
    for phrase in FORBIDDEN_CLAIMS:
        assert phrase not in text, phrase
    assert "uses my own name" in text
    assert "length and shape" in text


def test_main_slides_avoid_jargon(prs):
    main = "\n".join(slide_text(s) for s in list(prs.slides)[: len(deck_content.MAIN)])
    for term in ["HTTP 405", "Unity Catalog"]:
        assert term not in main, term


def test_no_email_like_strings(prs):
    for i, slide in enumerate(prs.slides, start=1):
        assert not EMAIL.search(slide_text(slide, notes=True)), f"email-like text on slide {i}"


def test_titles_share_one_position_and_size(deck_variant):
    prs = deck_variant
    kinds = [s["kind"] for s in deck_content.MAIN + deck_content.TECH + deck_content.BACKUP]
    boxes = set()
    for slide, kind in zip(prs.slides, kinds, strict=True):
        if kind in ("title", "divider"):
            continue
        t = slide.shapes.title
        boxes.add((t.left, t.top, t.width, t.height))
        sizes = {r.font.size.pt for p in t.text_frame.paragraphs for r in p.runs}
        assert sizes and all(32 <= s <= 40 for s in sizes), sizes
    assert len(boxes) == 1


def test_fonts_are_safe_and_sizes_legible(deck_variant):
    prs = deck_variant
    for i, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            frames = []
            if shape.has_text_frame:
                frames.append(shape.text_frame)
            if shape.has_table:
                frames.extend(c.text_frame for row in shape.table.rows for c in row.cells)
            for tf in frames:
                for p in tf.paragraphs:
                    for r in p.runs:
                        assert r.font.name in SAFE_FONTS, (i, r.font.name)
                        assert r.font.size is not None and r.font.size.pt >= 10, (i, r.text)


def test_text_fits_inside_its_shape(deck_variant):
    prs = deck_variant
    problems = []
    for i, slide in enumerate(prs.slides, start=1):
        problems += [f"slide {i}: {p}" for p in deck_fit.overflows(slide)]
    assert problems == []


def test_everything_stays_inside_the_margins(deck_variant):
    prs = deck_variant
    margin = Emu(int(0.5 * 914400 - 9144)).inches  # 0.5 in minus 0.01 in tolerance
    right = Emu(prs.slide_width).inches - margin
    bottom = Emu(prs.slide_height).inches - margin
    for i, slide in enumerate(prs.slides, start=1):
        for sh in slide.shapes:
            assert Emu(sh.left).inches >= margin, (i, sh.name, "left")
            assert Emu(sh.top).inches >= margin, (i, sh.name, "top")
            assert Emu(sh.left + sh.width).inches <= right, (i, sh.name, "right")
            assert Emu(sh.top + sh.height).inches <= bottom, (i, sh.name, "bottom")


def test_every_slide_has_a_visual_element(deck_variant):
    prs = deck_variant
    for i, slide in enumerate(prs.slides, start=1):
        visuals = [
            sh
            for sh in slide.shapes
            if not sh.is_placeholder and (sh.shape_type in (1, 9, 13, 19) or sh.has_table)
        ]
        # shape_type 1 = autoshape, 9 = line, 13 = picture, 19 = table
        assert len(visuals) >= 1, f"slide {i} has no visual element"


def test_content_has_no_invented_numbers_for_known_facts():
    text = repr(deck_content.MAIN) + repr(deck_content.TECH) + repr(deck_content.BACKUP)
    for fact in ["491", "88", "15/15", "477", "60 consultants", "120"]:
        assert fact in text, fact
