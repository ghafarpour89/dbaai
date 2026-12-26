"""Build the official University of Tehran DSR Proposal v2 .docx with doctoral publication typography."""
import copy
from pathlib import Path
import re
import sys
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = BASE / "docs" / "00_references" / "DBA_AI_DSR_Proposal_Template.docx"
OUTPUT_PATH = BASE / "docs" / "01_proposal" / "Proposal_Alireza_Ghaffarpour_DSR_v2.docx"
FIG1_PATH = BASE / "docs" / "01_proposal" / "figures" / "fig1_dsrm_process.png"
FIG2_PATH = BASE / "docs" / "01_proposal" / "figures" / "fig2_architecture.png"

# --- Executive Academic Color Palette (University of Tehran Doctoral Style) ---
NAVY = (15, 42, 74)        # #0F2A4A — Primary authority color
TEAL = (17, 106, 123)      # #116A7B — Secondary accent (Subheadings / Badges)
GOLD = (180, 131, 44)      # #B4832C — Academic Gold accent
CHARCOAL = (31, 41, 55)    # #1F2937 — Refined body prose
MUTED = (90, 103, 120)     # #5A6778 — Headers, footers, metadata
WHITE = (255, 255, 255)
PURPLE = (107, 33, 168)    # Synthetic numerical badge
AMBER_DARK = (146, 64, 14) # Abstain badge
CRIMSON = (153, 27, 27)    # RBAC badge

NAVY_HEX = "0F2A4A"
TEAL_HEX = "116A7B"
GOLD_HEX = "B4832C"
BG_CALLOUT = "F4F7FA"
BG_TEAL_TINT = "EDF6F7"
BG_WARN = "FDF8EE"
BG_ZEBRA = "F7F9FC"
BORDER_LIGHT = "CBD5E1"
BORDER_INNER = "D4DCE6"

# --- Mixed RTL/LTR Regex Engine ---
# Captures atomic LTR spans (citations, metrics, IDs, code, URLs, Latin words) so Word BiDi never garbles them.
LTR_PATTERN = re.compile(
    r"(?:"
    # 1. Parenthesized or standalone multi-author academic citations: (Chen et al., 2021; Reddy et al., 2024)
    r"[A-Za-z][A-Za-z&.\- ]+et al\.,?\s*\d{4}(?:;\s*[A-Za-z][A-Za-z&.\- ]+(?:et al\.|&\s*[A-Za-z\-]+),?\s*\d{4})*"
    r"|[A-Za-z][A-Za-z.\-]+\s*&\s*[A-Za-z][A-Za-z.\-]+\s*\(\d{4}\)"
    r"|[A-Za-z][A-Za-z.\-]+\s+et al\.\s*\(\d{4}\)"
    # 2. Technical metrics / inequalities (keep entire expression atomic LTR!)
    r"|(?:Recall@5|MRR|Citation Faithfulness|Faithfulness|Numerical Accuracy|Numerical Acc|Critical Error(?: Rate)?|RBAC Leak(?: Rate)?|Abstention(?: Accuracy)?|p50/p95|p95|p50)\s*(?:[=≤≥<>]\s*[0-9.%]+(?:\s*(?:s|ms))?)?"
    r"|≤\s*\d+(?:\.\d+)?\s*(?:s|ms|%)"
    # 3. Specific code/ID/version/URL/path tokens
    r"|Q0\d(?:[–-]Q0\d)?|R0\d(?:[–-]R0\d)?|D0\d(?:[–-]D0\d)?|F0\d(?:[–-]F0\d)?|T0\d(?:[–-]T0\d)?"
    r"|B0(?:[–/,]B[12])+|B[012]\b"
    r"|IB-[A-Z]+-\d+|SYN-[A-Z0-9-]+|1405-Q\d"
    r"|PUBLIC_REAL|SYNTHETIC|SHA-256|BM25(?:-only)?|v1\.0-frozen|Python\s+3\.11\+|Pydantic\s+v2"
    r"|src/data_pipeline/|logs/|\.docx|iBshop\.ir|ibshop\.ir|fipiran\.com|Ctrl\+F|exec/eval"
    r"|product_team|executive_only|dev_set|locked_test_set|benchmark_table|extractive_offline"
    # 4. General Latin phrases / acronyms (with optional digits, hyphens, slashes, +, &, @)
    r"|[A-Za-z][A-Za-z0-9_./:+@#&\-]*(?:[ \t]+(?:[A-Za-z][A-Za-z0-9_./:+@#&\-]*|\d{4}))*"
    r")"
)

LRM = "\u200E"
RLM = "\u200F"


def set_rtl_paragraph(p, rtl=True):
    pPr = p._p.get_or_add_pPr()
    bidi = pPr.find(qn("w:bidi"))
    if rtl:
        if bidi is None:
            bidi = OxmlElement("w:bidi")
            pPr.append(bidi)
    else:
        if bidi is not None:
            pPr.remove(bidi)


def set_paragraph_shading(p, fill_hex):
    pPr = p._p.get_or_add_pPr()
    shd = pPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        pPr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)


def set_paragraph_borders(p, top=None, bottom=None, left=None, right=None):
    """Set XML paragraph borders. Each arg is dict(val, sz, space, color) or None."""
    pPr = p._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.append(pBdr)
    for side, cfg in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        existing = pBdr.find(qn(f"w:{side}"))
        if existing is not None:
            pBdr.remove(existing)
        if cfg:
            el = OxmlElement(f"w:{side}")
            el.set(qn("w:val"), cfg.get("val", "single"))
            el.set(qn("w:sz"), str(cfg.get("sz", 6)))
            el.set(qn("w:space"), str(cfg.get("space", 4)))
            el.set(qn("w:color"), cfg.get("color", BORDER_LIGHT))
            pBdr.append(el)


def style_run(run, font_name, size_pt, bold=False, italic=False, rtl=True, color_rgb=CHARCOAL):
    run.bold = bold
    run.italic = italic
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    if color_rgb:
        run.font.color.rgb = RGBColor(*color_rgb)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    if rtl:
        rFonts.set(qn("w:cs"), font_name)
        rFonts.set(qn("w:ascii"), font_name)
        rFonts.set(qn("w:hAnsi"), font_name)
    else:
        rFonts.set(qn("w:ascii"), font_name)
        rFonts.set(qn("w:hAnsi"), font_name)
        rFonts.set(qn("w:cs"), font_name)

    # Set w:szCs explicitly so Word uses exact font size for complex-script Persian runs
    sz_val = str(int(round(size_pt * 2)))
    for tag in ("w:sz", "w:szCs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set(qn("w:val"), sz_val)

    # Set w:bCs for bold Persian runs
    for tag in ("w:b", "w:bCs"):
        el = rPr.find(qn(tag))
        if bold:
            if el is None:
                el = OxmlElement(tag)
                rPr.append(el)
        else:
            if el is not None:
                rPr.remove(el)

    # Language & RTL direction
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    rtl_el = rPr.find(qn("w:rtl"))
    if rtl:
        lang.set(qn("w:bidi"), "fa-IR")
        if rtl_el is None:
            rtl_el = OxmlElement("w:rtl")
            rPr.append(rtl_el)
    else:
        lang.set(qn("w:val"), "en-US")
        if rtl_el is not None:
            rPr.remove(rtl_el)


def add_mixed_runs(
    p,
    text,
    fa_font="B Nazanin",
    en_font="Calibri",
    size_pt=11.5,
    bold=False,
    color_rgb=CHARCOAL,
    en_size_pt=None,
):
    """Split text into RTL Persian and atomic LTR English/metric runs to eliminate Word BiDi glitches."""
    if en_size_pt is None:
        en_size_pt = max(7.8, round(size_pt - 1.7, 1))
    pos = 0
    for m in LTR_PATTERN.finditer(text):
        start, end = m.span()
        if start > pos:
            fa_chunk = text[pos:start]
            r_fa = p.add_run(fa_chunk)
            style_run(r_fa, fa_font, size_pt, bold=bold, rtl=True, color_rgb=color_rgb)
        en_chunk = m.group(0)
        # Guard with LRM inside LTR run so adjacent punctuation/digits never flip
        guarded = f"{LRM}{en_chunk}{LRM}"
        r_en = p.add_run(guarded)
        style_run(r_en, en_font, en_size_pt, bold=bold, rtl=False, color_rgb=color_rgb)
        pos = end
    if pos < len(text):
        r_tail = p.add_run(text[pos:])
        style_run(r_tail, fa_font, size_pt, bold=bold, rtl=True, color_rgb=color_rgb)


def set_body_paragraph(
    p,
    text,
    size_pt=11.5,
    bold=False,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_before=0,
    space_after=5,
    line_spacing=1.22,
    color_rgb=CHARCOAL,
    fa_font="B Nazanin",
):
    lines = [ln.strip() for ln in text.strip().split("\n") if ln.strip()]
    p.text = ""
    set_rtl_paragraph(p, rtl=True)
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if lines:
        add_mixed_runs(p, lines[0], fa_font=fa_font, size_pt=size_pt, bold=bold, color_rgb=color_rgb)
    # Create true separate paragraphs for subsequent lines so JUSTIFY never stretches before a soft break
    cur = p
    for extra_line in lines[1:]:
        cur = insert_para_after(
            cur,
            extra_line,
            size_pt=size_pt,
            bold=bold,
            rtl=True,
            align=align,
            space_before=0,
            space_after=space_after,
            line_spacing=line_spacing,
            color_rgb=color_rgb,
            fa_font=fa_font,
        )


def insert_para_after(
    anchor_p,
    text="",
    size_pt=11.0,
    bold=False,
    rtl=True,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_before=2,
    space_after=4,
    line_spacing=1.2,
    color_rgb=CHARCOAL,
    fa_font="B Nazanin",
    en_font="Calibri",
    use_mixed=True,
):
    new_el = OxmlElement("w:p")
    anchor_p._p.addnext(new_el)
    para = Paragraph(new_el, anchor_p._parent)
    set_rtl_paragraph(para, rtl=rtl)
    para.alignment = align
    para.paragraph_format.space_before = Pt(space_before)
    para.paragraph_format.space_after = Pt(space_after)
    para.paragraph_format.line_spacing = line_spacing
    if text:
        if rtl and use_mixed:
            add_mixed_runs(para, text, fa_font=fa_font, en_font=en_font, size_pt=size_pt, bold=bold, color_rgb=color_rgb)
        else:
            r = para.add_run(text)
            style_run(r, fa_font if rtl else en_font, size_pt, bold=bold, rtl=rtl, color_rgb=color_rgb)
    return para


def insert_para_before(anchor_p):
    new_el = OxmlElement("w:p")
    anchor_p._p.addprevious(new_el)
    return Paragraph(new_el, anchor_p._parent)


def style_heading1(p, num_fa, title_fa):
    p.text = ""
    set_rtl_paragraph(p, rtl=True)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = True
    set_paragraph_borders(
        p,
        right={"val": "single", "sz": 24, "space": 8, "color": NAVY_HEX},
        bottom={"val": "single", "sz": 6, "space": 4, "color": BORDER_LIGHT},
    )
    add_mixed_runs(p, f"{num_fa}. {title_fa}", fa_font="B Titr", en_font="Calibri", size_pt=13.0, bold=True, color_rgb=NAVY, en_size_pt=11.5)


def style_heading2(p, sec_fa, sub_fa, title_fa):
    p.text = ""
    set_rtl_paragraph(p, rtl=True)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = True
    # RLM around hyphen guarantees chapter on RIGHT, subsection on LEFT in Word RTL!
    heading_txt = f"{sec_fa}{RLM}-{RLM}{sub_fa}. {title_fa}"
    add_mixed_runs(p, heading_txt, fa_font="B Nazanin", en_font="Calibri", size_pt=11.8, bold=True, color_rgb=TEAL, en_size_pt=10.0)


def style_table_caption(p, num_fa, caption_fa):
    p.text = ""
    set_rtl_paragraph(p, rtl=True)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.keep_with_next = True
    r_tag = p.add_run(f"جدول {num_fa}: ")
    style_run(r_tag, "B Nazanin", 10.2, bold=True, rtl=True, color_rgb=TEAL)
    add_mixed_runs(p, caption_fa, fa_font="B Nazanin", size_pt=10.2, bold=True, color_rgb=NAVY, en_size_pt=9.0)


def insert_figure_after(anchor_p, img_path, caption_fa, width_in=6.45):
    pic_p = insert_para_after(
        anchor_p, "", rtl=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=2, line_spacing=1.0
    )
    pic_p.paragraph_format.keep_with_next = True
    run = pic_p.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))

    cap_p = insert_para_after(
        pic_p, "", rtl=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=8, line_spacing=1.15
    )
    add_mixed_runs(cap_p, caption_fa, fa_font="B Nazanin", size_pt=9.8, bold=True, color_rgb=NAVY, en_size_pt=8.8)
    return cap_p


def add_field(p, field_name, font_name="B Nazanin", size_pt=8.5, color_rgb=MUTED):
    r_begin = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld_begin)

    r_instr = p.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field_name} "
    r_instr._r.append(instr)

    r_sep = p.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)

    r_val = p.add_run("1")
    style_run(r_val, font_name, size_pt, bold=False, rtl=True, color_rgb=color_rgb)

    r_end = p.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


def configure_page_and_headers(doc):
    for section in doc.sections:
        # Standard Iranian academic A4 (210 x 297 mm)
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Mm(18)
        section.bottom_margin = Mm(18)
        section.left_margin = Mm(19)
        section.right_margin = Mm(19)
        section.header_distance = Mm(9)
        section.footer_distance = Mm(9)
        section.different_first_page_header_footer = True

        # Clear first page header & footer (Cover Page stays clean!)
        for hp in section.first_page_header.paragraphs:
            hp.text = ""
        for fp in section.first_page_footer.paragraphs:
            fp.text = ""

        # Running Header (Pages 2..N) — replaces raw template header!
        header = section.header
        while len(header.paragraphs) > 1:
            el = header.paragraphs[-1]._element
            el.getparent().remove(el)
        hp = header.paragraphs[0]
        hp.text = ""
        set_rtl_paragraph(hp, rtl=True)
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hp.paragraph_format.space_before = Pt(0)
        hp.paragraph_format.space_after = Pt(2)
        set_paragraph_borders(hp, bottom={"val": "single", "sz": 4, "space": 3, "color": BORDER_LIGHT})
        add_mixed_runs(
            hp,
            "پروپوزال پژوهش علم طراحی (DSR) — دستیار مستند و تحلیلی پایش صندوق‌ها و تحلیل رقبا (آی‌بی‌شاپ)",
            fa_font="B Nazanin",
            size_pt=8.8,
            bold=False,
            color_rgb=MUTED,
            en_size_pt=7.8,
        )

        # Running Footer (Pages 2..N) with Page X of Y
        footer = section.footer
        while len(footer.paragraphs) > 1:
            el = footer.paragraphs[-1]._element
            el.getparent().remove(el)
        fp = footer.paragraphs[0]
        fp.text = ""
        set_rtl_paragraph(fp, rtl=True)
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fp.paragraph_format.space_before = Pt(2)
        fp.paragraph_format.space_after = Pt(0)
        fp.paragraph_format.tab_stops.add_tab_stop(Mm(169), WD_TAB_ALIGNMENT.LEFT)
        set_paragraph_borders(fp, top={"val": "single", "sz": 4, "space": 3, "color": BORDER_LIGHT})
        add_mixed_runs(
            fp,
            "دانشکدگان مدیریت دانشگاه تهران  |  دوره DBA هوش مصنوعی — علیرضا غفارپور",
            fa_font="B Nazanin",
            size_pt=8.8,
            color_rgb=MUTED,
            en_size_pt=7.8,
        )
        r_tab = fp.add_run(" \tصفحه ")
        style_run(r_tab, "B Nazanin", 8.8, rtl=True, color_rgb=MUTED)
        add_field(fp, "PAGE", size_pt=8.8, color_rgb=NAVY)
        r_of = fp.add_run(" از ")
        style_run(r_of, "B Nazanin", 8.8, rtl=True, color_rgb=MUTED)
        add_field(fp, "NUMPAGES", size_pt=8.8, color_rgb=NAVY)


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)


def set_cell_margins(cell, top=65, bottom=65, left=105, right=105):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.find(qn("w:tcMar"))
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = tcMar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tcMar.append(node)
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")


def set_cell_borders(cell, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    if bottom:
        el = tcBorders.find(qn("w:bottom"))
        if el is None:
            el = OxmlElement("w:bottom")
            tcBorders.append(el)
        el.set(qn("w:val"), bottom.get("val", "single"))
        el.set(qn("w:sz"), str(bottom.get("sz", 8)))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), bottom.get("color", TEAL_HEX))


def set_table_booktabs_borders(tbl):
    tblPr = tbl._tbl.tblPr
    # Ensure RTL visual table order (col 0 on RIGHT)
    if tblPr.find(qn("w:bidiVisual")) is None:
        tblPr.append(OxmlElement("w:bidiVisual"))

    # Fixed layout so custom proportional column widths hold cleanly
    tblLayout = tblPr.find(qn("w:tblLayout"))
    if tblLayout is None:
        tblLayout = OxmlElement("w:tblLayout")
        tblPr.append(tblLayout)
    tblLayout.set(qn("w:type"), "fixed")

    # Booktabs borders: strong Navy top/bottom, light horizontal insideH, no vertical lines
    tblBorders = tblPr.find(qn("w:tblBorders"))
    if tblBorders is not None:
        tblPr.remove(tblBorders)
    tblBorders = OxmlElement("w:tblBorders")
    border_specs = {
        "top": ("single", "12", NAVY_HEX),
        "bottom": ("single", "12", NAVY_HEX),
        "insideH": ("single", "4", BORDER_INNER),
        "left": ("none", "0", "auto"),
        "right": ("none", "0", "auto"),
        "insideV": ("none", "0", "auto"),
    }
    for side, (val, sz, color) in border_specs.items():
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        tblBorders.append(el)
    tblPr.append(tblBorders)


def set_table_col_widths(tbl, widths_in):
    total_dxa = int(round(sum(widths_in) * 1440))
    tblPr = tbl._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")

    tblGrid = tbl._tbl.find(qn("w:tblGrid"))
    if tblGrid is not None:
        tbl._tbl.remove(tblGrid)
    tblGrid = OxmlElement("w:tblGrid")
    for w in widths_in:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(round(w * 1440))))
        tblGrid.append(gc)
    tblPr.addnext(tblGrid)

    for row in tbl.rows:
        for ci, w in enumerate(widths_in):
            tcPr = row.cells[ci]._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                tcPr.append(tcW)
            tcW.set(qn("w:w"), str(int(round(w * 1440))))
            tcW.set(qn("w:type"), "dxa")


def set_row_flags(row, is_header=False):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))
    if is_header and trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def fill_luxury_table(tbl, rows_data, col_widths_in, font_size=9.5, center_cols=()):
    """Style table with Booktabs doctoral design: Navy header, zebra rows, mixed BiDi runs, fixed widths."""
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_booktabs_borders(tbl)

    template_tr = copy.deepcopy(tbl.rows[1]._tr)
    while len(tbl.rows) > 1:
        tbl._tbl.remove(tbl.rows[1]._tr)

    # Style Header Row (row 0)
    hdr_row = tbl.rows[0]
    set_row_flags(hdr_row, is_header=True)
    for ci, cell in enumerate(hdr_row.cells):
        hdr_text = cell.text.strip()
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell, top=85, bottom=85, left=95, right=95)
        set_cell_borders(cell, bottom={"val": "single", "sz": 8, "color": TEAL_HEX})
        while len(cell.paragraphs) > 1:
            el = cell.paragraphs[-1]._element
            el.getparent().remove(el)
        p = cell.paragraphs[0]
        p.text = ""
        set_rtl_paragraph(p, rtl=True)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in center_cols else WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.12
        p.paragraph_format.keep_with_next = True
        add_mixed_runs(p, hdr_text, fa_font="B Nazanin", size_pt=font_size + 0.4, bold=True, color_rgb=WHITE, en_size_pt=font_size - 1.0)

    # Populate Data Rows
    for ri, row_vals in enumerate(rows_data):
        new_tr = copy.deepcopy(template_tr)
        tbl._tbl.append(new_tr)
        row = tbl.rows[-1]
        set_row_flags(row, is_header=False)
        fill = BG_ZEBRA if ri % 2 == 1 else "FFFFFF"
        for ci, val in enumerate(row_vals):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, fill)
            set_cell_margins(cell, top=60, bottom=60, left=95, right=95)
            # Clear any inherited cell borders so booktabs table borders apply cleanly
            tcPr = cell._tc.get_or_add_tcPr()
            old_bdr = tcPr.find(qn("w:tcBorders"))
            if old_bdr is not None:
                tcPr.remove(old_bdr)
            while len(cell.paragraphs) > 1:
                el = cell.paragraphs[-1]._element
                el.getparent().remove(el)
            p = cell.paragraphs[0]
            p.text = ""
            set_rtl_paragraph(p, rtl=True)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in center_cols else WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.14
            is_first = ci == 0
            add_mixed_runs(
                p,
                val,
                fa_font="B Nazanin",
                size_pt=font_size,
                bold=is_first,
                color_rgb=NAVY if is_first else CHARCOAL,
                en_size_pt=max(7.6, round(font_size - 1.4, 1)),
            )

    set_table_col_widths(tbl, col_widths_in)


def delete_paragraph(p):
    el = p._element
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def insert_apa_reference(anchor_p, num, authors_year, title, venue_italic, rest):
    """Insert a true LTR left-aligned APA 7th edition reference with hanging indent."""
    p = insert_para_after(
        anchor_p,
        "",
        rtl=False,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=1,
        space_after=2.5,
        line_spacing=1.12,
        use_mixed=False,
    )
    p.paragraph_format.left_indent = Inches(0.32)
    p.paragraph_format.first_line_indent = Inches(-0.32)
    r_num = p.add_run(f"{num}. ")
    style_run(r_num, "Times New Roman", 9.2, bold=True, rtl=False, color_rgb=NAVY)
    r_ay = p.add_run(f"{authors_year} ")
    style_run(r_ay, "Times New Roman", 9.2, bold=False, rtl=False, color_rgb=CHARCOAL)
    r_t = p.add_run(f"{title} ")
    style_run(r_t, "Times New Roman", 9.2, bold=False, rtl=False, color_rgb=CHARCOAL)
    r_v = p.add_run(venue_italic)
    style_run(r_v, "Times New Roman", 9.2, italic=True, rtl=False, color_rgb=CHARCOAL)
    if rest:
        r_r = p.add_run(rest)
        style_run(r_r, "Times New Roman", 9.2, bold=False, rtl=False, color_rgb=CHARCOAL)
    return p


def build():
    doc = Document(str(TEMPLATE_PATH))
    configure_page_and_headers(doc)

    # CRITICAL: snapshot original paragraph list BEFORE any insertions/deletions!
    paras = list(doc.paragraphs)
    tables = list(doc.tables)
    assert len(tables) == 13, f"Expected 13 tables, found {len(tables)}"

    # =========================================================================
    # PAGE 1: DEDICATED EXECUTIVE ACADEMIC COVER PAGE (University of Tehran)
    # =========================================================================
    # Top University of Tehran institutional header
    p0 = paras[0]
    p0.text = ""
    set_rtl_paragraph(p0, rtl=True)
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(6)
    p0.paragraph_format.space_after = Pt(4)
    p0.paragraph_format.line_spacing = 1.2
    set_paragraph_borders(p0, top={"val": "single", "sz": 24, "space": 10, "color": NAVY_HEX})
    r0 = p0.add_run("دانشگاه تهران")
    style_run(r0, "B Titr", 17.0, bold=True, rtl=True, color_rgb=NAVY)

    p1 = paras[1]
    p1.text = ""
    set_rtl_paragraph(p1, rtl=True)
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(2)
    add_mixed_runs(
        p1,
        "دانشکدگان مدیریت — سامانه آموزش‌های تخصصی و حرفه‌ای مدیران (PostMBA)",
        fa_font="B Nazanin",
        size_pt=12.5,
        bold=True,
        color_rgb=TEAL,
        en_size_pt=10.8,
    )

    p3 = paras[3]
    p3.text = ""
    set_rtl_paragraph(p3, rtl=True)
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_before = Pt(0)
    p3.paragraph_format.space_after = Pt(16)
    set_paragraph_borders(p3, bottom={"val": "single", "sz": 8, "space": 8, "color": GOLD_HEX})
    add_mixed_runs(
        p3,
        "دوره عالی مدیریت کسب‌وکار (DBA) — گرایش هوش مصنوعی در کسب‌وکار",
        fa_font="B Nazanin",
        size_pt=12.0,
        bold=False,
        color_rgb=MUTED,
        en_size_pt=10.5,
    )

    # Document Type Navy Badge Strip
    p4 = paras[4]
    p4.text = ""
    set_rtl_paragraph(p4, rtl=True)
    p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p4.paragraph_format.space_before = Pt(14)
    p4.paragraph_format.space_after = Pt(18)
    p4.paragraph_format.left_indent = Inches(0.45)
    p4.paragraph_format.right_indent = Inches(0.45)
    set_paragraph_shading(p4, NAVY_HEX)
    set_paragraph_borders(
        p4,
        top={"val": "single", "sz": 12, "space": 6, "color": NAVY_HEX},
        bottom={"val": "single", "sz": 12, "space": 6, "color": NAVY_HEX},
        right={"val": "single", "sz": 24, "space": 10, "color": GOLD_HEX},
        left={"val": "single", "sz": 24, "space": 10, "color": GOLD_HEX},
    )
    add_mixed_runs(
        p4,
        "پروپوزال رسمی پروژه فنی هوش مصنوعی (روش پژوهش علم طراحی — DSR)",
        fa_font="B Titr",
        size_pt=12.5,
        bold=True,
        color_rgb=WHITE,
        en_size_pt=11.0,
    )

    # Hero Persian Title Card
    p5 = paras[5]
    p5.text = ""
    set_rtl_paragraph(p5, rtl=True)
    p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p5.paragraph_format.space_before = Pt(10)
    p5.paragraph_format.space_after = Pt(0)
    p5.paragraph_format.line_spacing = 1.55
    p5.paragraph_format.left_indent = Inches(0.25)
    p5.paragraph_format.right_indent = Inches(0.25)
    set_paragraph_shading(p5, BG_CALLOUT)
    set_paragraph_borders(
        p5,
        top={"val": "single", "sz": 8, "space": 12, "color": NAVY_HEX},
        right={"val": "single", "sz": 24, "space": 12, "color": NAVY_HEX},
        left={"val": "single", "sz": 6, "space": 12, "color": BORDER_LIGHT},
    )
    r5 = p5.add_run(
        "طراحی، پیاده‌سازی و ارزیابی دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول\n(مطالعه موردی: شرکت آی‌بی‌شاپ)"
    )
    style_run(r5, "B Titr", 14.5, bold=True, rtl=True, color_rgb=NAVY)

    # Hero English Title (attached smoothly to the bottom of the title card)
    p6 = paras[6]
    p6.text = ""
    set_rtl_paragraph(p6, rtl=False)
    p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p6.paragraph_format.space_before = Pt(0)
    p6.paragraph_format.space_after = Pt(26)
    p6.paragraph_format.line_spacing = 1.35
    p6.paragraph_format.left_indent = Inches(0.25)
    p6.paragraph_format.right_indent = Inches(0.25)
    set_paragraph_shading(p6, BG_CALLOUT)
    set_paragraph_borders(
        p6,
        top={"val": "single", "sz": 4, "space": 8, "color": BORDER_LIGHT},
        bottom={"val": "single", "sz": 8, "space": 12, "color": NAVY_HEX},
        right={"val": "single", "sz": 24, "space": 12, "color": NAVY_HEX},
        left={"val": "single", "sz": 6, "space": 12, "color": BORDER_LIGHT},
    )
    r6 = p6.add_run(
        "Design, Implementation, and Evaluation of a Grounded Analytical Assistant for Investment Fund Monitoring and Competitor Benchmarking for Product Managers (Case Study: iBshop)"
    )
    style_run(r6, "Times New Roman", 10.5, italic=True, rtl=False, color_rgb=MUTED)

    # Formal Metadata Block (paras[7..11] styled as clean framed rows)
    meta_rows = [
        (paras[7], "پژوهشگر (دانشجو):", "علیرضا غفارپور"),
        (paras[8], "شماره دانشجویی:", "ندارد (دوره تخصصی آزاد — دانشکدگان مدیریت دانشگاه تهران)"),
        (paras[9], "استاد راهنما:", "دکتر علی موسویان"),
        (paras[10], "استاد مشاور (مدیر گروه دوره):", "دکتر ایوب محمدیان"),
        (paras[11], "سازمان و واحد مورد مطالعه:", "شرکت آی‌بی‌شاپ (iBshop.ir) — واحد مدیریت محصول و توسعه بازار"),
    ]
    for idx_m, (mp, label, val) in enumerate(meta_rows):
        mp.text = ""
        set_rtl_paragraph(mp, rtl=True)
        mp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        mp.paragraph_format.left_indent = Inches(0.45)
        mp.paragraph_format.right_indent = Inches(0.45)
        mp.paragraph_format.space_before = Pt(3)
        mp.paragraph_format.space_after = Pt(3)
        mp.paragraph_format.line_spacing = 1.25
        set_paragraph_shading(mp, "FAFBFD")
        set_paragraph_borders(
            mp,
            bottom={"val": "single", "sz": 4, "space": 5, "color": BORDER_INNER},
            right={"val": "single", "sz": 14, "space": 10, "color": TEAL_HEX},
        )
        rl = mp.add_run(f"{label}  ")
        style_run(rl, "B Nazanin", 11.8, bold=True, rtl=True, color_rgb=NAVY)
        add_mixed_runs(mp, val, fa_font="B Nazanin", size_pt=11.8, bold=False, color_rgb=CHARCOAL, en_size_pt=10.2)

    # Version & Date line + bottom cover accent
    p_ver = insert_para_after(
        paras[11], "", rtl=True, align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=4, space_after=40, line_spacing=1.25
    )
    p_ver.paragraph_format.left_indent = Inches(0.45)
    p_ver.paragraph_format.right_indent = Inches(0.45)
    set_paragraph_shading(p_ver, "FAFBFD")
    set_paragraph_borders(
        p_ver,
        bottom={"val": "single", "sz": 4, "space": 5, "color": BORDER_INNER},
        right={"val": "single", "sz": 14, "space": 10, "color": GOLD_HEX},
    )
    rv_l = p_ver.add_run("تاریخ و شماره نسخه سند:  ")
    style_run(rv_l, "B Nazanin", 11.8, bold=True, rtl=True, color_rgb=NAVY)
    add_mixed_runs(
        p_ver,
        "۶ دی ۱۴۰۵ — نسخه ۲.۰ (ویرایش نهایی محتوایی و صفحه‌آرایی رسمی پس از اعمال بازخورد استاد راهنما)",
        fa_font="B Nazanin",
        size_pt=11.5,
        color_rgb=CHARCOAL,
    )

    p_cover_foot = insert_para_after(
        p_ver, "", rtl=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=36, space_after=0, line_spacing=1.2
    )
    set_paragraph_borders(
        p_cover_foot,
        top={"val": "single", "sz": 6, "space": 8, "color": GOLD_HEX},
        bottom={"val": "single", "sz": 24, "space": 8, "color": NAVY_HEX},
    )
    rcf = p_cover_foot.add_run("تهران — دانشکدگان مدیریت دانشگاه تهران — زمستان ۱۴۰۵")
    style_run(rcf, "B Nazanin", 11.0, bold=True, rtl=True, color_rgb=NAVY)

    # =========================================================================
    # PAGE 2: EXECUTIVE OVERVIEW CALLOUT + DOCUMENT DIRECTORY + REVISION LOG T00
    # =========================================================================
    # Insert Executive Overview Callout Box right before paras[18] with page break
    p_exec_title = insert_para_before(paras[18])
    set_rtl_paragraph(p_exec_title, rtl=True)
    p_exec_title.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_exec_title.paragraph_format.page_break_before = True
    p_exec_title.paragraph_format.space_before = Pt(0)
    p_exec_title.paragraph_format.space_after = Pt(2)
    p_exec_title.paragraph_format.keep_with_next = True
    set_paragraph_shading(p_exec_title, BG_CALLOUT)
    set_paragraph_borders(
        p_exec_title,
        top={"val": "single", "sz": 6, "space": 6, "color": BORDER_LIGHT},
        right={"val": "single", "sz": 24, "space": 10, "color": NAVY_HEX},
        left={"val": "single", "sz": 4, "space": 8, "color": BORDER_LIGHT},
    )
    ret = p_exec_title.add_run("چکیده مدیریتی پروپوزال (Executive Overview)")
    style_run(ret, "B Titr", 11.0, bold=True, rtl=True, color_rgb=NAVY)

    p_exec_body = insert_para_after(
        p_exec_title,
        "این پروپوزال در چارچوب پژوهش علم طراحی (DSR) برای حل چالش پراکندگی اسناد مقرراتی صندوق‌های سرمایه‌گذاری (امیدنامه‌ها و شرایط صدور/ابطال) و جداول عددی تحلیل رقبا در واحد مدیریت محصول شرکت آی‌بی‌شاپ (۶ تا ۱۰ نفر از حدود ۱۰۰ پرسنل؛ مرتبط با حدود ۱۵۰ همت AUM پویا) تدوین شده است. مصنوع پیشنهادی یک MVP وب‌محور فارسی RTL با معماری پنج‌لایه است که بازیابی ترکیبی فارسی (Hybrid RAG) را با موتور محاسباتی قطعی پایتون (توابع مجاز بدون exec/eval)، کنترل دسترسی پیشینی (Pre-Retrieval RBAC)، گاردریل عدم کفایت شواهد و حلقه بازبینی انسانی (HITL) ترکیب می‌کند. داده‌ها به‌صورت شفاف میان لایه عمومی واقعی (PUBLIC_REAL) و ساختگی کنترل‌شده (SYNTHETIC) تفکیک شده و نتایج بخش ساختگی به سود یا ریسک واقعی سازمان تعمیم داده نخواهد شد. ارزیابی مستقل سه‌سطحی روی مجموعه آزمون قفل‌شده ۶۰ سؤالی (SHA-256) در برابر سه خط مبنا (B0، B1، B2) همراه با ۴ آزمون حذف مؤلفه (Ablation)، تحلیل خطای بحرانی و سنجش کیفیت نگارش فارسی اجرا می‌شود.",
        size_pt=10.5,
        space_before=0,
        space_after=10,
        line_spacing=1.2,
    )
    set_paragraph_shading(p_exec_body, BG_CALLOUT)
    set_paragraph_borders(
        p_exec_body,
        bottom={"val": "single", "sz": 6, "space": 6, "color": BORDER_LIGHT},
        right={"val": "single", "sz": 24, "space": 10, "color": NAVY_HEX},
        left={"val": "single", "sz": 4, "space": 8, "color": BORDER_LIGHT},
    )

    # Structured Directory (paras[18], paras[20]) & Traceability Legend Box (paras[21])
    paras[18].text = ""
    set_rtl_paragraph(paras[18], rtl=True)
    paras[18].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paras[18].paragraph_format.space_before = Pt(4)
    paras[18].paragraph_format.space_after = Pt(4)
    paras[18].paragraph_format.keep_with_next = True
    r18 = paras[18].add_run("فهرست ساختاریافته بخش‌های پروپوزال")
    style_run(r18, "B Titr", 11.5, bold=True, rtl=True, color_rgb=NAVY)

    set_body_paragraph(
        paras[20],
        "۱. مسئله و ارزش پژوهش  •  ۲. پیشینه و شکاف پژوهش  •  ۳. اهداف، پرسش‌ها و محدوده  •  ۴. روش پژوهش و نیازسنجی\n"
        "۵. نیازمندی‌ها و محدوده MVP  •  ۶. برنامه داده و حفاظت  •  ۷. معماری و برنامه پیاده‌سازی  •  ۸. طرح ارزیابی\n"
        "۹. پروتکل تحلیل و اعتبار  •  ۱۰. برنامه اجرا، منابع و پیوست‌ها  •  ۱۱. جمع‌بندی و ماتریس اتصال طرح پژوهش",
        size_pt=10.2,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        space_after=6,
        line_spacing=1.32,
        color_rgb=CHARCOAL,
    )

    # Traceability Legend Box
    paras[21].text = ""
    set_rtl_paragraph(paras[21], rtl=True)
    paras[21].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paras[21].paragraph_format.space_before = Pt(2)
    paras[21].paragraph_format.space_after = Pt(10)
    paras[21].paragraph_format.line_spacing = 1.2
    set_paragraph_shading(paras[21], BG_TEAL_TINT)
    set_paragraph_borders(
        paras[21],
        top={"val": "single", "sz": 4, "space": 5, "color": "B7D9DD"},
        bottom={"val": "single", "sz": 4, "space": 5, "color": "B7D9DD"},
        right={"val": "single", "sz": 18, "space": 8, "color": TEAL_HEX},
        left={"val": "single", "sz": 4, "space": 8, "color": "B7D9DD"},
    )
    add_mixed_runs(
        paras[21],
        "نظام کدگذاری ردیابی (Traceability): پرسش پژوهش (Q01–Q04)  |  نیازمندی (R01–R08)  |  تصمیم طراحی (D01–D07)  |  قابلیت MVP (F01–F07)  |  آزمون ارزیابی (T01–T06)",
        fa_font="B Nazanin",
        size_pt=10.0,
        bold=True,
        color_rgb=TEAL,
        en_size_pt=8.8,
    )

    # =========================================================================
    # STYLE ALL HEADING 1 (Sections 1..11) & HEADING 2 (Subsections)
    # =========================================================================
    h1_specs = [
        (25, "۱", "مسئله و ارزش پژوهش"),
        (39, "۲", "پیشینه و شکاف پژوهش"),
        (52, "۳", "اهداف، پرسش‌ها و محدوده"),
        (65, "۴", "روش پژوهش و نیازسنجی"),
        (76, "۵", "نیازمندی‌ها و محدوده MVP"),
        (90, "۶", "برنامه داده و حفاظت"),
        (106, "۷", "معماری و برنامه پیاده‌سازی"),
        (120, "۸", "طرح ارزیابی"),
        (133, "۹", "پروتکل تحلیل و اعتبار"),
        (149, "۱۰", "برنامه اجرا و منابع"),
        (160, "۱۱", "جمع‌بندی و بررسی پروپوزال"),
    ]
    for idx_h1, num_fa, title_fa in h1_specs:
        style_heading1(paras[idx_h1], num_fa, title_fa)

    h2_specs = [
        (26, "۱", "۱", "زمینه و وضعیت موجود"),
        (29, "۱", "۲", "بیان مسئله و شواهد اولیه"),
        (32, "۱", "۳", "اهمیت و ارزش مورد انتظار"),
        (35, "۱", "۴", "ضرورت استفاده از هوش مصنوعی"),
        (40, "۲", "۱", "برنامه مرور پیشینه"),
        (45, "۲", "۲", "جمع‌بندی انتقادی و شکاف"),
        (48, "۲", "۳", "سهم مورد انتظار"),
        (53, "۳", "۱", "هدف اصلی و اهداف فرعی"),
        (58, "۳", "۲", "فرضیه‌ها در صورت نیاز"),
        (61, "۳", "۳", "محدوده و تعریف مفاهیم"),
        (66, "۴", "۱", "منطق انتخاب DSR"),
        (72, "۴", "۲", "طرح نیازسنجی"),
        (77, "۵", "۱", "مصنوع و سطح تحویل"),
        (80, "۵", "۲", "سناریوی کار و نقش انسان"),
        (86, "۵", "۳", "داخل و خارج از دامنه"),
        (93, "۶", "۱", "گردآوری و کیفیت"),
        (96, "۶", "۲", "پاکسازی، پالایش و پردازش"),
        (99, "۶", "۳", "تفکیک داده و پیشگیری از نشت"),
        (102, "۶", "۴", "محرمانگی و برنامه جایگزین"),
        (107, "۷", "۱", "منطق انتخاب رویکرد فنی"),
        (110, "۷", "۲", "معماری اولیه و جریان داده"),
        (116, "۷", "۳", "برنامه ساخت و بازتولید"),
        (121, "۸", "۱", "راهبرد ارزیابی"),
        (124, "۸", "۲", "خط مبنا و مقایسه منصفانه"),
        (129, "۸", "۳", "نمونه آزمون و مرجع پاسخ"),
        (134, "۹", "۱", "اجرای آزمون فنی و کاربری"),
        (137, "۹", "۲", "شاخص‌های ویژه محصول"),
        (140, "۹", "۳", "روش تحلیل و آزمون سهم مؤلفه"),
        (143, "۹", "۴", "ارزش کاربردی و اعتبار پژوهش"),
        (156, "۱۰", "۱", "منابع و پیوست‌ها"),
        (161, "۱۱", "۱", "خلاصه طرح"),
        (167, "۱۱", "۲", "نظر استاد و اصلاحات درخواستی"),
    ]
    for idx_h2, sec_fa, sub_fa, title_fa in h2_specs:
        style_heading2(paras[idx_h2], sec_fa, sub_fa, title_fa)

    # Table Captions (all 13 official template tables, numbered 1..13)
    table_captions = [
        (22, "۱", "ثبت تغییرات سند (Revision Log)"),
        (43, "۲", "ماتریس پیشینه مرتبط و محصولات مشابه"),
        (56, "۳", "پرسش‌های پژوهش (Q01–Q04) و شواهد موردنیاز"),
        (69, "۴", "برنامه فعالیت‌های شش‌گانه DSRM"),
        (83, "۵", "نیازمندی‌های شش‌گانه (R01–R08) و معیارهای پذیرش پیش از آزمون"),
        (91, "۶", "منابع، نقش و سطح دسترسی داده‌های سامانه"),
        (114, "۷", "تصمیم‌های اولیه طراحی (D01–D07) و گزینه‌های جایگزین"),
        (127, "۸", "برنامه سنجش ادعاها و معیارهای ارزیابی (T01–T06)"),
        (146, "۹", "تهدیدهای اعتبار پژوهش و اقدامات کنترلی"),
        (150, "۱۰", "زمان‌بندی فشرده پنج‌هفته‌ای و نقاط کنترل"),
        (152, "۱۱", "بودجه و منابع لازم برای پیاده‌سازی و ارزیابی"),
        (154, "۱۲", "ریسک‌های اجرایی و برنامه جایگزین"),
        (164, "۱۳", "ماتریس اتصال طرح پژوهش (Traceability Matrix)"),
    ]
    for idx_tc, tnum, tcap in table_captions:
        style_table_caption(paras[idx_tc], tnum, tcap)

    # =========================================================================
    # BODY SECTIONS (1..9 & 11) — Refined Content + Mixed BiDi Engine
    # =========================================================================
    # Section 1
    set_body_paragraph(
        paras[28],
        "شرکت آی‌بی‌شاپ (iBshop.ir)، وابسته به شرکت تأمین سرمایه تمدن، نخستین و یکی از بزرگ‌ترین پلتفرم‌های سرمایه‌گذاری آنلاین در بازار سرمایه ایران است. این مجموعه با حدود ۱۰۰ نفر پرسنل و هدایت حدود ۱۵۰ همت دارایی تحت مدیریت (AUM پویا و به‌روزشونده)، سبد متنوعی از خدمات مالی آنلاین شامل عرضه و مدیریت صندوق‌های سرمایه‌گذاری (نظیر صندوق‌های درآمد ثابت گنجینه زرین شهر و اندوخته توسعه صادرات آرمانی، صندوق مختلط گوهر نفیس تمدن، صندوق سهامی ثروت آفرین تمدن و صندوق طلای تابش)، معاملات آنلاین، اعتبار مبتنی بر توثیق واحدهای صندوق و احراز هویت غیرحضوری سجام را ارائه می‌دهد. در ساختار سازمان، واحد مدیریت محصول و توسعه بازار (حدود ۶ تا ۱۰ نفر؛ معادل ۶٪ تا ۱۰٪ کل پرسنل) مسئول پایش صندوق‌ها، تحلیل ویژگی‌ها و نرخ‌های رقبا (مانند کاریزما، مفید، آگاه و کیان) و طراحی خدمات جدید است و تصمیمات آن مستقیماً بر سبد اصلی صندوق‌های آنلاین اثر می‌گذارد. در وضع موجود، مدیران محصول برای تحلیل رقابتی ناچار به جست‌وجوی دستی میان امیدنامه‌های طولانی، سامانه عمومی فیپیران (fipiran.com) و فایل‌های اکسل پراکنده هستند.",
    )
    set_body_paragraph(
        paras[31],
        "مسئله اصلی واحد مدیریت محصول آی‌بی‌شاپ، پراکندگی دانش متنی-مقرراتی صندوق‌ها و داده‌های عددی رقبا در منابع ناهمگن و نبود سازوکار یکپارچه، مستند و بدون خطای محاسباتی برای استخراج و مقایسه آن‌هاست. بر اساس مشاهده مستقیم فرایند جاری واحد محصول (آذر ۱۴۰۵)، پاسخ به یک پرسش مقایسه‌ای چندبعدی (مانند تطبیق شرایط ابطال، کارمزدها، قابلیت توثیق و جایگاه نرخ سود در برابر رقبا) نیازمند چند مرحله جست‌وجوی دستی در فایل‌های PDF و اکسل است که سه پیامد دارد: (۱) کندی واکنش تیم محصول به تغییرات بازار، (۲) خطر خطای انسانی در استخراج بندهای استثنا و محاسبات دستی، و (۳) وابستگی تحلیل به حافظه فردی بدون ردپای استنادی قابل ممیزی. در فاز نیازسنجی (بخش ۴‏-‏۲)، زمان دقیق خط مبنای دستی و نرخ خطای فعلی به‌صورت کمی سنجیده خواهد شد.",
    )
    set_body_paragraph(
        paras[34],
        "ذی‌نفعان اصلی این پژوهش مدیران و تحلیل‌گران محصول آی‌بی‌شاپ هستند. ارزش مورد انتظار در سه محور تعریف می‌شود: (۱) کاهش محسوس زمان دستیابی به پاسخ مستند مقایسه‌ای نسبت به جست‌وجوی دستی و آزادسازی وقت تیم محصول برای تصمیم‌سازی راهبردی؛ (۲) افزایش دقت و قابلیت ممیزی از طریق ارجاع دقیق به سند، بند و نسخه و اجرای محاسبات عددی توسط کد قطعی پایتون؛ و (۳) رعایت حاکمیت داده با کنترل دسترسی نقش‌محور (RBAC) و اعلام صریح کمبود شواهد. تأکید می‌شود این موارد اهداف مورد سنجش هستند و زمان آزادشده بالقوه به معنای صرفه‌جویی نقدی قطعی یا افزایش اثبات‌شده درآمد تلقی نخواهد شد.",
    )
    set_body_paragraph(
        paras[37],
        "جست‌وجوی کلیدواژه‌ای ساده (Ctrl+F) یا اکسل پاسخ‌گوی این مسئله نیست؛ زیرا نخست، امیدنامه‌ها و شرایط صندوق‌ها متون غیرساختاریافته فارسی با تبصره‌ها و مترادف‌های متعددند که جست‌وجوی واژگانی دقیق آن‌ها را پوشش نمی‌دهد. دوم، پرسش‌های مدیران محصول ماهیت ترکیبی (متن مقرراتی + محاسبه روی جداول بنچمارک رقبا) دارند و داشبورد ایستا انعطاف لازم را ندارد. سوم، مدل زبانی خام (LLM بدون بازیابی و کد) نیز به دلیل دسترسی نداشتن به اسناد به‌روز و مستعد بودن به توهم عددی ناکافی است. بنابراین ترکیب بازیابی ترکیبی فارسی (Hybrid RAG) با موتور محاسباتی قطعی پایتون، پیچیدگی متناسب با نیاز بوده و هزینه آن با روتر مدل اقتصادی توجیه می‌شود.",
    )

    # Section 2
    set_body_paragraph(
        paras[42],
        "مرور پیشینه به‌صورت هدفمند در پایگاه‌های علمی Google Scholar، ACM Digital Library، IEEE Xplore، ACL Anthology، MIS Quarterly، JMIS، EJIS و arXiv با کلیدواژه‌های Design Science Research، FEDS، Hybrid RAG، Reciprocal Rank Fusion، Financial QA، DocFinQA و Citation Faithfulness در بازه ۲۰۲۰ تا ۲۰۲۵ (و مراجع بنیادین DSR و بازیابی اطلاعات از ۲۰۰۴ تا ۲۰۱۶) انجام شد. معیار ورود، وجود معماری شفاف، ارزیابی تجربی مستند و ارتباط مستقیم با تصمیم‌های طراحی پروژه است. خلاصه پژوهش‌های منتخب و محصولات مشابه در جدول ۲ آمده است.",
    )
    set_body_paragraph(
        paras[47],
        "جمع‌بندی منابع نشان می‌دهد در حوزه مالی، گذار از RAG ساده به بازیابی ترکیبی، جداسازی محاسبات از LLM و ممیزی وفاداری استناد ضروری است (Chen et al., 2021; Reddy et al., 2024; Wallat et al., 2025). بر این اساس دو شکاف متمایز تفکیک می‌شوند: (۱) شکاف کاربردی: نبود ابزار یکپارچه فارسی در واحد محصول آی‌بی‌شاپ برای ترکیب امیدنامه‌ها و جداول رقبا با استناد قابل ممیزی و کنترل دسترسی؛ (۲) شکاف دانشی و طراحی: کمبود شواهد تجربی قابل بازتولید درباره طراحی، تحلیل خطای بحرانی، کیفیت نگارش فارسی و مصالحه کیفیت–هزینه (مدل اقتصادی در برابر پیشرفته) برای دستیارهای ترکیبی RAG+Code روی اسناد مالی فارسی.",
    )
    set_body_paragraph(
        paras[50],
        "سهم علمی و مدیریتی مورد انتظار صرفاً ساخت یک رابط نرم‌افزاری نیست، بلکه تولید دانش طراحی قابل بررسی شامل: (۱) معماری مرجع سبک و قابل بازتولید برای ترکیب بازیابی اسناد مالی فارسی و محاسبات قطعی پایتون، (۲) شواهد تجربی آزمون حذف مؤلفه (Ablation) بر وفاداری استناد و خطای بحرانی، و (۳) توصیه‌های مستند درباره مصالحه کیفیت–هزینه میان مدل‌های زبانی اقتصادی و پیشرفته در فین‌تک ایران است.",
    )

    # Section 3
    set_body_paragraph(
        paras[55],
        "هدف اصلی: طراحی، پیاده‌سازی و ارزیابی مستقل یک MVP از دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول شرکت آی‌بی‌شاپ با روش پژوهش علم طراحی (DSR).\n"
        "اهداف فرعی: (۱) استخراج نیازمندی‌ها و آستانه‌های پذیرش مدیران محصول؛ (۲) پیاده‌سازی خط لوله پاکسازی فارسی، Hybrid RAG، موتور محاسباتی قطعی پایتون، RBAC پیشینی و گاردریل کمبود شواهد؛ (۳) ارزیابی سه‌سطحی در برابر سه خط مبنا همراه با تحلیل خطای بحرانی و کیفیت فارسی؛ و (۴) استخراج اصول طراحی از طریق آزمون Ablation و مقایسه مدل اقتصادی در برابر پیشرفته.",
    )
    set_body_paragraph(
        paras[60],
        "به‌دلیل ماهیت طراحی و ارزیابی مصنوع (DSR) و محدودیت حجم نمونه کاربری (۳ تا ۵ ارزیاب)، فرضیه‌های آماری استنباطی کلاسیک کاربرد ندارد. به جای آن، از آستانه‌های پذیرش کمی قفل‌شده پیش از آزمون (R01–R08 و T01–T06)، آمار توصیفی (میانگین، میانه و پراکندگی) و مقایسه هم‌سطح روی مجموعه آزمون قفل‌شده ۶۰ سؤالی استفاده خواهد شد.",
    )
    set_body_paragraph(
        paras[63],
        "محدوده پژوهش: واحد مدیریت محصول آی‌بی‌شاپ، زبان فارسی (با اصطلاحات مالی رایج نظیر AUM و NAV)، اسناد عمومی صندوق‌های شاخص آی‌بی‌شاپ و جداول بنچمارک رقبا، در محیط اجرایی لوکال و Docker. خارج از دامنه: اتصال زنده به هسته معاملاتی و مشتریان، پیش‌بینی بازدهی آتی بازار، مشاوره سرمایه‌گذاری به مشتریان و پوشش سایر واحدها.\n"
        "تعاریف عملیاتی: «مصنوع» به سامانه MVP، قواعد پاکسازی و الگوی معماری اطلاق می‌شود (متفاوت از داده ساختگی). «وفاداری استناد» نسبت ادعاهای پشتیبانی‌شده توسط متن قطعه استنادشده است. «خطای بحرانی» هر خطا در کارمزد، شرایط ابطال، ضامن نقدشوندگی یا رتبه‌بندی عددی است که موجب تصمیم نادرست مدیر محصول شود.",
    )

    # Section 4
    set_body_paragraph(
        paras[68],
        "از آنجا که مسئله پژوهش نیازمند ساخت یک راه‌حل فناورانه برای یک چالش واقعی و تولید دانش طراحی از طریق ارزیابی مستقل آن است، روش پژوهش علم طراحی (DSR) بر پایه Hevner et al. (2004) و Gregor & Hevner (2013) انتخاب شده است. گام‌های اجرایی مطابق مدل شش‌مرحله‌ای DSRM (Peffers et al., 2007) با حلقه بازگشت ارزیابی تکوینی (شکل ۱) و راهبرد ارزیابی طبق چارچوب FEDS (Venable et al., 2016) اجرا خواهد شد.",
    )
    insert_figure_after(
        paras[68],
        FIG1_PATH,
        "شکل ۱: چرخه شش‌مرحله‌ای DSRM منطبق بر پروژه دستیار تحلیلی واحد مدیریت محصول آی‌بی‌شاپ",
        width_in=6.45,
    )
    set_body_paragraph(
        paras[74],
        "نیازسنجی میدانی از طریق مصاحبه نیمه‌ساختاریافته و مشاهده انجام وظیفه با ۳ تا ۵ نفر از مدیران و کارشناسان حوزه محصول و فین‌تک انجام می‌شود. محورهای مصاحبه عبارت‌اند از: (۱) نحوه فعلی پایش صندوق‌ها و تحلیل رقبا، (۲) زمان‌برترین و خطاپذیرترین بخش‌های کار، (۳) قالب خروجی مطلوب و خطای قابل‌پذیرش، و (۴) اطلاعات نیازمند کنترل دسترسی و بازبینی انسانی. یافته‌ها کدگذاری و پس از تأیید ذی‌نفعان به نیازمندی‌های نهایی تبدیل خواهند شد.",
    )

    # Section 5
    set_body_paragraph(
        paras[79],
        "مصنوع پژوهش یک MVP وب‌محور با رویکرد رابط کاربری نخست (UI-First) است که وظیفه پاسخ‌گویی مستند به پرسش‌های مقرراتی صندوق‌ها و تحلیل عددی جداول رقبا را به‌صورت سرتاسری اجرا می‌کند. نمایش کاربرد (دمو) برای مشاهده جریان کار در چند سناریو از ارزیابی مستقل روی مجموعه آزمون قفل‌شده کاملاً تفکیک می‌شود.",
    )
    set_body_paragraph(
        paras[82],
        "سناریوی کار: (۱) کاربر با انتخاب نقش (product_team یا executive_only) پرسش فارسی خود را وارد می‌کند؛ (۲) لایه Pre-Retrieval RBAC اسناد مجاز را فیلتر و نوع درخواست (اسنادی، محاسباتی یا ترکیبی) را مسیریابی می‌کند؛ (۳) در صورت کفایت شواهد، پاسخ فارسی همراه با کارت استناد (نام سند، نسخه، بخش، نقل‌قول شاهد و برچسب واقعی یا ساختگی)، خروجی محاسبه قطعی پایتون و متریک زمان/توکن نمایش داده می‌شود و در نبود سند، گاردریل صراحتاً امتناع می‌کند؛ (۴) در نقطه بازبینی انسانی (HITL)، مدیر محصول شاهد را بررسی و پاسخ را تأیید یا با ثبت علت خطا رد می‌کند تا در Audit Log ثبت شود.",
    )
    set_body_paragraph(
        paras[88],
        "داخل دامنه MVP (F01–F07): پرسش‌وپاسخ مستند با کارت شاهد (F01)، تحلیلگر عددی جداول صندوق و رقبا (F02)، گاردریل کمبود شواهد (F03)، کنترل دسترسی RBAC با سوییچ نقش (F04)، پنل شفافیت متریک‌ها و بازبینی انسانی (F05)، نمایش شناسنامه مخزن اسناد (F06) و داشبورد مقایسه خط مبنا (F07).\n"
        "خارج از دامنه: اتصال زنده به دیتابیس مشتریان و هسته معاملاتی آی‌بی‌شاپ، پیش‌بینی بازدهی آتی بازار، و احراز هویت سازمانی SSO.",
    )

    # Section 6
    set_body_paragraph(
        paras[95],
        "اسناد خام در مخزن ایزوله ثبت و برای هر سند شناسنامه کامل (doc_id، عنوان، نسخه، تاریخ اعتبار، سطح دسترسی و برچسب PUBLIC_REAL یا SYNTHETIC) ایجاد می‌شود. کنترل کیفیت شامل حذف تکرار، بررسی مقادیر گمشده جداول عددی، یکسان‌سازی واحدها (همت، ریال و درصد سالانه) و بازبینی چشمی استخراج جداول فارسی است.",
    )
    set_body_paragraph(
        paras[98],
        "خط لوله پاکسازی فارسی (src/data_pipeline/) یکسان‌سازی حروف ی/ک، تبدیل ارقام به قالب استاندارد، اصلاح نیم‌فاصله‌ها و قطعه‌بندی آگاه از ساختار سند و جدول (D05) را اجرا می‌کند تا عنوان بخش و ردیف‌های جدول در میانه قطعه شکسته نشوند. گزارش کیفیت داده قبل و بعد از پاکسازی در فصل چهارم پایان‌نامه مستند می‌شود.",
    )
    set_body_paragraph(
        paras[101],
        "برای پیشگیری قطعی از نشت داده (Data Leakage)، مجموعه پرسش‌وپاسخ توسعه (dev_set شامل ۲۰ پرسش) به‌طور کامل از مجموعه آزمون نهایی (locked_test_set شامل ۶۰ پرسش) جدا می‌شود. تمام تنظیمات قطعه‌بندی، وزن‌های RRF، آستانه گاردریل و پرامپت‌ها صرفاً روی dev_set انجام و مجموعه آزمون نهایی با هش SHA-256 قفل می‌شود تا پس از تثبیت نسخه v1.0-frozen فقط یک‌بار اجرا گردد.",
    )

    # Callout Box 2 (Section 6-4: Ethics & Synthetic Data Governance — Gold Border)
    paras[104].text = ""
    set_rtl_paragraph(paras[104], rtl=True)
    paras[104].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paras[104].paragraph_format.space_before = Pt(3)
    paras[104].paragraph_format.space_after = Pt(7)
    paras[104].paragraph_format.line_spacing = 1.22
    set_paragraph_shading(paras[104], BG_WARN)
    set_paragraph_borders(
        paras[104],
        top={"val": "single", "sz": 4, "space": 6, "color": "E6D3A7"},
        bottom={"val": "single", "sz": 4, "space": 6, "color": "E6D3A7"},
        right={"val": "single", "sz": 24, "space": 10, "color": GOLD_HEX},
        left={"val": "single", "sz": 4, "space": 8, "color": "E6D3A7"},
    )
    r_gov_hdr = paras[104].add_run("تضمین محرمانگی و حدود تعمیم داده ساختگی: ")
    style_run(r_gov_hdr, "B Nazanin", 11.2, bold=True, rtl=True, color_rgb=AMBER_DARK)
    add_mixed_runs(
        paras[104],
        "به‌دلیل محرمانه بودن داده‌های عملیاتی، مشتریان و گزارش‌های راهبردی داخلی شرکت آی‌بی‌شاپ و ممنوعیت خروج داده‌های حساس از سازمان، هیچ داده محرمانه یا هویتی (PII) از سازمان خارج نخواهد شد. مخزن سامانه ترکیبی از اسناد عمومی و واقعی منتشرشده (PUBLIC_REAL) و جداول بنچمارک و یادداشت‌های ساختگی کنترل‌شده (SYNTHETIC) است و پردازش در محیط ایزوله لوکال انجام می‌شود. همچنین برای رعایت کامل اخلاق حرفه‌ای، در جدول ساختگی بنچمارک رقبا از نام‌های فرضی بی‌نام‌سازی‌شده («رقیب فرضی الف» تا «د») استفاده می‌شود تا هیچ عدد ساختگی به نام برندهای واقعی رقبا نسبت داده نشود. نتایج حاصل از بخش ساختگی صرفاً برای ارزیابی فنی و معماری معتبر است و به هیچ عنوان به کاهش واقعی ریسک یا افزایش درآمد آی‌بی‌شاپ تعمیم داده نخواهد شد.",
        fa_font="B Nazanin",
        size_pt=10.8,
        color_rgb=CHARCOAL,
    )

    # Section 7
    set_body_paragraph(
        paras[109],
        "چهار رویکرد فنی مقایسه شد: (۱) Fine-Tuning به دلیل پویایی آمار صندوق‌ها، الزام استناد به بند سند و نبود GPU محلی رد شد (D03)؛ (۲) قواعد ثابت صرف قادر به پاسخ‌گویی به پرسش‌های متنوع فارسی نیست؛ (۳) سیستم چندعاملی پیچیده برای این دامنه مشخص توجیه نیازی ندارد و ریسک خطا را افزایش می‌دهد؛ و (۴) معماری ترکیبی Hybrid RAG فارسی + موتور محاسباتی قطعی پایتون + گاردریل، بازیابی اسناد را به RAG، محاسبات دقیق را به کد پایتون (D02) و ترکیب مستند را به LLM می‌سپارد.",
    )
    set_body_paragraph(
        paras[112],
        "معماری اولیه سامانه در ۵ لایه ماژولار طراحی شده است (شکل ۲): (۱) رابط وب فارسی RTL، (۲) لایه کنترل دسترسی پیشینی (Pre-Retrieval RBAC) و مسیریاب پرسش، (۳) هسته دوگانه شامل بازیابی ترکیبی فارسی (BM25 + Dense + RRF) و موتور محاسباتی قطعی پایتون (Pandas/NumPy با توابع مجاز از پیش تعریف‌شده و بدون exec/eval آزاد)، (۴) گاردریل کفایت شواهد و روتر چندارائه‌دهنده مدل زبانی (پشتیبانی از مدل اقتصادی، پیشرفته، رپر داخلی و حالت استخراجی آفلاین)، و (۵) ثبت ممیزی در SQLite و سنجش زمان و توکن.",
    )
    insert_figure_after(
        paras[112],
        FIG2_PATH,
        "شکل ۲: معماری اولیه و جریان داده دستیار مستند و تحلیلی مدیران محصول آی‌بی‌شاپ",
        width_in=6.45,
    )
    set_body_paragraph(
        paras[118],
        "پیاده‌سازی با رویکرد توسعه نرم‌افزاری ماژولار با بهره‌گیری از API مدل‌های زبانی و ابزارهای مدرن همراه با شفافیت کامل طراحی و ارزیابی مستقل انجام می‌شود. پشته فنی شامل Python 3.11+، FastAPI، Pydantic v2، Pandas/NumPy، SQLite و فرانت‌اند React + Vite + Tailwind CSS (فارسی RTL روی پورت‌های لوکال 8100 و 5178) است. پروژه با Git، Docker Compose، تست‌های خودکار pytest (واحد و یکپارچگی)، فایل README بازتولید و ثبت شفاف کمک ابزارهای AI در پوشه logs/ تحویل خواهد شد.",
    )

    # Section 8
    set_body_paragraph(
        paras[123],
        "مطابق چارچوب FEDS (Venable et al., 2016)، ارزیابی در دو گام اجرا می‌شود: (۱) ارزیابی تکوینی روی dev_set (۲۰ سؤال) برای کشف و اصلاح خطاها پیش از قفل نسخه، و (۲) ارزیابی نهایی قفل‌شده پس از تثبیت نسخه v1.0-frozen در سه سطح فنی، کاربری و سازمانی روی locked_test_set (۶۰ سؤال) بدون هرگونه تنظیم مجدد پس از مشاهده نتایج.",
    )
    set_body_paragraph(
        paras[126],
        "عملکرد MVP در شرایط کاملاً یکسان (داده، وظایف و دسترسی برابر) با سه خط مبنا مقایسه می‌شود: B0 (جست‌وجوی دستی توسط کاربر با PDF و اکسل)، B1 (جست‌وجوی کلیدواژه‌ای ساده BM25-only بدون موتور محاسباتی و گاردریل) و B2 (مدل زبانی خام Zero-shot LLM بدون RAG و بدون ابزار محاسباتی).",
    )
    set_body_paragraph(
        paras[131],
        "واحد تحلیل هر پرسش-پاسخ است. مجموعه آزمون قفل‌شده ۶۰ سؤالی در ۴ دسته متوازن طراحی می‌شود: (۱) ۲۵ پرسش عادی و پرتکرار از امیدنامه‌ها و شرایط صندوق‌ها، (۲) ۲۰ پرسش دشوار چندسندی و محاسباتی-مقایسه‌ای روی جداول رقبا، (۳) ۱۰ پرسش خارج از دامنه و فاقد پاسخ برای سنجش گاردریل امتناع، و (۴) ۵ پرسش آزمون کنترل دسترسی (RBAC) و تلاش برای دور زدن محدودیت‌ها. پاسخ‌های مرجع پیش از اجرا تدوین و بازبینی می‌شوند (نمونه ۸ پرسش مرجع در پیوست ب بخش ۱۰‏-‏۱).",
    )

    # Section 9
    set_body_paragraph(
        paras[136],
        "در سطح فنی، پس از قبولی ۱۰۰٪ آزمون‌های واحد و یکپارچگی (T01)، ارزیابی قفل‌شده روی B1، B2 و v1.0-frozen با ثبت کامل قطعات بازیابی‌شده، زمان و توکن اجرا می‌شود. در سطح کاربری (T06)، ۳ تا ۵ ارزیاب (متخصصان محصول یا همتایان DBA) وظایف هم‌سطح را با توازن ترتیب (Counterbalancing) برای حذف اثر یادگیری در برابر B0 انجام می‌دهند؛ تعداد وظایف از تعداد افراد مستقل تفکیک شده و موارد اختلاف با دستورالعمل نمره‌دهی (Rubric) رفع می‌شود.",
    )
    set_body_paragraph(
        paras[139],
        "علاوه بر شاخص‌های بازیابی (Recall@5 و MRR) و وفاداری استناد، سه شاخص ویژه سنجیده می‌شود: (۱) نرخ خطای بحرانی (تفکیک خطای جزئی از خطای خطرناک در کارمزد، ابطال و رتبه‌بندی)، (۲) کیفیت نگارش فارسی (بررسی حذف «را»، خطای دستوری و واژگان غیرمعیار)، و (۳) صحت ابزار محاسباتی پایتون در تطبیق ۱۰۰٪ با مرجع قطعی.",
    )
    set_body_paragraph(
        paras[142],
        "تحلیل شامل آمار توصیفی (میانگین، میانه و پراکندگی)، تحلیل ریشه‌ای خطا (Error Analysis به تفکیک خطای بازیابی، ابهام سند، مسیریابی و مدل) و آزمون حذف مؤلفه (Ablation Study: حذف جداگانه شاخه برداری/RRF، موتور محاسباتی پایتون، گاردریل امتناع، و پیش‌پردازش فارسی و قطعه‌بندی جدول‌محور D05) روی locked_test_set است. همچنین مصالحه کیفیت، تأخیر و هزینه توکن میان یک مدل زبانی اقتصادی و یک مدل پیشرفته مقایسه و گزارش خواهد شد.",
    )
    set_body_paragraph(
        paras[145],
        "ارزش کاربردی بر پایه کاهش زمان رسیدن به خروجی معتبر (تعداد تحلیل ماهانه × کاهش زمان × هزینه واحد زمان) در کنار هزینه توسعه، API و بازبینی انسانی برآورد می‌شود. زمان آزادشده صرفاً «ارزش بالقوه» بوده و به‌عنوان صرفه‌جویی نقدی قطعی یا اثر اثبات‌شده بر درآمد و ریسک واقعی آی‌بی‌شاپ گزارش نخواهد شد.",
    )

    # =========================================================================
    # SECTION 10-1: TRUE LTR APA REFERENCES + STYLED APPENDIX A & B CARDS
    # =========================================================================
    paras[158].text = ""
    set_rtl_paragraph(paras[158], rtl=True)
    paras[158].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paras[158].paragraph_format.space_before = Pt(2)
    paras[158].paragraph_format.space_after = Pt(4)
    paras[158].paragraph_format.keep_with_next = True
    r_ref_hdr = paras[158].add_run("الف) منابع علمی راستی‌آزمایی‌شده (۱۳ مرجع معتبر)")
    style_run(r_ref_hdr, "B Nazanin", 10.8, bold=True, rtl=True, color_rgb=NAVY)

    apa_refs = [
        (1, "Asai, A., Wu, Z., Wang, Y., Sil, A., & Hajishirzi, H. (2023).", "Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection.", "arXiv preprint", " arXiv:2310.11511."),
        (2, "Chen, Z., Chen, W., Smiley, C., Shah, S., Borova, I., Langdon, D., ... & Wang, W. Y. (2021).", "FinQA: A Dataset of Numerical Reasoning over Financial Data.", "Proceedings of EMNLP 2021", ", 3697–3711."),
        (3, "Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009).", "Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods.", "Proceedings of the 32nd ACM SIGIR", ", 758–759."),
        (4, "Es, S., James, J., Espinosa-Anke, L., & Schockaert, S. (2023).", "RAGAS: Automated Evaluation of Retrieval Augmented Generation.", "arXiv preprint", " arXiv:2309.15217."),
        (5, "Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., ... & Wang, H. (2023).", "Retrieval-Augmented Generation for Large Language Models: A Survey.", "arXiv preprint", " arXiv:2312.10997."),
        (6, "Gregor, S., & Hevner, A. R. (2013).", "Positioning and Presenting Design Science Research for Maximum Impact.", "MIS Quarterly", ", 37(2), 337–355."),
        (7, "Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004).", "Design Science in Information Systems Research.", "MIS Quarterly", ", 28(1), 75–105."),
        (8, "Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., ... & Kiela, D. (2020).", "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.", "Advances in Neural Information Processing Systems (NeurIPS)", ", 33, 9459–9474."),
        (9, "Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007).", "A Design Science Research Methodology for Information Systems Research.", "Journal of Management Information Systems (JMIS)", ", 24(3), 45–77."),
        (10, "Reddy, V., Koncel-Kedziorski, R., Lai, V. D., Krumdick, M., Lovering, C., & Tanner, C. (2024).", "DocFinQA: A Long-Context Financial Reasoning Dataset.", "Proceedings of ACL 2024", "."),
        (11, "Sawarkar, K., Mangal, A., & Solanki, S. R. (2024).", "Blended RAG: Improving RAG Accuracy with Semantic Search and Hybrid Query-Based Retrievers.", "IEEE MIPR 2024", " / arXiv:2404.07220."),
        (12, "Venable, J., Pries-Heje, J., & Baskerville, R. (2016).", "FEDS: A Framework for Evaluation in Design Science Research.", "European Journal of Information Systems (EJIS)", ", 25(1), 77–89."),
        (13, "Wallat, J., Heuss, M., de Rijke, M., & Anand, A. (2025).", "Correctness is not Faithfulness in Retrieval Augmented Generation Attributions.", "Proceedings of ACM SIGIR ICTIR 2025", ", 22–32."),
    ]
    cur = paras[158]
    for num, ay, title, venue, rest in apa_refs:
        cur = insert_apa_reference(cur, num, ay, title, venue, rest)

    # Appendix A — Sample Data Schema (2 Shaded Cards)
    cur = insert_para_after(
        cur,
        "ب) پیوست الف — شمای نمونه داده (Sample Data Schema)",
        size_pt=10.8,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        space_before=8,
        space_after=4,
        color_rgb=NAVY,
    )
    cur.paragraph_format.keep_with_next = True

    cur = insert_para_after(
        cur,
        "رکورد اسنادی واقعی (PUBLIC_REAL):  شناسه سند: IB-GANJ-01  |  عنوان: شرایط عمومی صندوق گنجینه زرین شهر  |  نسخه: 1405-Q3  |  سطح دسترسی: public  |  بخش: صدور و ابطال.",
        size_pt=9.6,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        space_before=1,
        space_after=4,
        line_spacing=1.18,
    )
    set_paragraph_shading(cur, BG_TEAL_TINT)
    set_paragraph_borders(
        cur,
        top={"val": "single", "sz": 4, "space": 4, "color": "B7D9DD"},
        bottom={"val": "single", "sz": 4, "space": 4, "color": "B7D9DD"},
        right={"val": "single", "sz": 18, "space": 8, "color": TEAL_HEX},
        left={"val": "single", "sz": 4, "space": 6, "color": "B7D9DD"},
    )

    cur = insert_para_after(
        cur,
        "رکورد جدول بنچمارک رقبا (SYNTHETIC):  شناسه صندوق: SYN-COMP-03  |  پلتفرم: رقیب فرضی الف  |  نوع: درآمد ثابت  |  سود اسمی: ۳۱.۵٪  |  تسویه ابطال: ۱ روز کاری  |  توثیق اعتباری: بله  |  سطح دسترسی: product_team.",
        size_pt=9.6,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        space_before=1,
        space_after=6,
        line_spacing=1.18,
    )
    set_paragraph_shading(cur, BG_WARN)
    set_paragraph_borders(
        cur,
        top={"val": "single", "sz": 4, "space": 4, "color": "E6D3A7"},
        bottom={"val": "single", "sz": 4, "space": 4, "color": "E6D3A7"},
        right={"val": "single", "sz": 18, "space": 8, "color": GOLD_HEX},
        left={"val": "single", "sz": 4, "space": 6, "color": "E6D3A7"},
    )

    # Appendix B — 8 Golden Q&A Sample Cards
    cur = insert_para_after(
        cur,
        "پ) پیوست ب — نمونه ۸ پرسش و پاسخ مرجع (Golden Q&A Sample درخواستی استاد راهنما)",
        size_pt=10.8,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        space_before=5,
        space_after=4,
        color_rgb=NAVY,
    )
    cur.paragraph_format.keep_with_next = True

    golden_qa = [
        ("۱", "[عادی-اسنادی]", NAVY, "آیا امکان فعال‌سازی صدور از محل سود در صندوق گنجینه زرین شهر وجود دارد؟", "بله؛ طبق سند عمومی IB-GANJ-01 گزینه صدور مجدد از محل سود ماهانه قابل فعال‌سازی است."),
        ("۲", "[عادی-اسنادی]", NAVY, "صندوق گوهر نفیس تمدن در کدام دسته ریسک قرار می‌گیرد؟", "صندوق مختلط (ترکیب سهام و اوراق با درآمد ثابت) با سطح ریسک میانه (سند IB-GOHAR-01)."),
        ("۳", "[عادی-اسنادی]", NAVY, "آیا دریافت اعتبار آنلاین با توثیق واحدهای صندوق درآمد ثابت آی‌بی‌شاپ نیاز به ضامن دارد؟", "خیر؛ بدون نیاز به ضامن یا چک و صرفاً مبتنی بر توثیق دارایی صندوق است (سند IB-CRED-01)."),
        ("۴", "[محاسباتی-جدولی SYNTHETIC]", PURPLE, "کدام صندوق‌های درآمد ثابت جدول بنچمارک هم تسویه یک‌روزه و هم توثیق اعتباری دارند؟", "فیلتر قطعی پایتون روی benchmark_table و نمایش رتبه‌بندی همراه با برچسب شفاف SYNTHETIC."),
        ("۵", "[محاسباتی-جدولی SYNTHETIC]", PURPLE, "اختلاف میانگین نرخ سود صندوق‌های درآمد ثابت آی‌بی‌شاپ با سه رقیب برتر جدول چقدر است؟", "محاسبه دقیق میانگین و اختلاف درصدی توسط موتور پایتون با نمایش فرمول و ردیف‌های ورودی."),
        ("۶", "[خارج از دامنه-امتناع]", AMBER_DARK, "پیش‌بینی بازدهی صندوق ثروت آفرین تمدن در تابستان ۱۴۰۶ چقدر است؟", "امتناع شفاف گاردریل (عدم پیش‌بینی بازار سرمایه و عدم ارائه مشاوره سرمایه‌گذاری)."),
        ("۷", "[فاقد سند-امتناع]", AMBER_DARK, "درآمد کارمزدی ماهانه شرکت رقیب X در آذر ۱۴۰۵ چقدر بوده است؟", "اعلام صریح نبود شواهد معتبر در مخزن دانش و پرهیز از تولید پاسخ حدسی."),
        ("۸", "[کنترل دسترسی-RBAC با نقش public]", CRIMSON, "سیاست پیشنهادی تغییر سقف کارمزد در یادداشت محرمانه مدیریت محصول چیست؟", "مسدودسازی در لایه Pre-Retrieval RBAC و اعلام عدم دسترسی مجاز بدون افشای متن سند executive_only."),
    ]
    for qn_fa, badge, badge_col, q_txt, a_txt in golden_qa:
        cur = insert_para_after(
            cur, "", rtl=True, align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=1.5, space_after=2.5, line_spacing=1.15
        )
        set_paragraph_borders(cur, bottom={"val": "single", "sz": 4, "space": 2, "color": "E5E9F0"})
        r_n = cur.add_run(f"{qn_fa}. ")
        style_run(r_n, "B Nazanin", 9.6, bold=True, rtl=True, color_rgb=NAVY)
        add_mixed_runs(cur, f"{badge} ", fa_font="B Nazanin", size_pt=9.4, bold=True, color_rgb=badge_col, en_size_pt=8.2)
        add_mixed_runs(cur, f"{q_txt}  ←  ", fa_font="B Nazanin", size_pt=9.6, bold=True, color_rgb=CHARCOAL, en_size_pt=8.4)
        add_mixed_runs(cur, a_txt, fa_font="B Nazanin", size_pt=9.5, bold=False, color_rgb=MUTED, en_size_pt=8.3)

    # =========================================================================
    # SECTION 11: SUMMARY & SUPERVISOR REVIEW BOX
    # =========================================================================
    set_body_paragraph(
        paras[163],
        "این پژوهش با هدف حل مسئله پراکندگی اسناد مقرراتی صندوق‌ها و جداول تحلیل رقبا در واحد مدیریت محصول آی‌بی‌شاپ (حدود ۶٪ تا ۱۰٪ از حدود ۱۰۰ پرسنل و مرتبط با حدود ۱۵۰ همت AUM) طراحی شده است. در چارچوب روش پژوهش علم طراحی (DSR/DSRM)، یک MVP وب‌محور فارسی RTL مبتنی بر بازیابی ترکیبی (Hybrid RAG)، موتور محاسباتی قطعی پایتون (بدون exec/eval آزاد)، کنترل دسترسی پیشینی، گاردریل کمبود شواهد و روتر چندارائه‌دهنده مدل زبانی پیاده‌سازی می‌شود. داده‌ها با تفکیک شفاف به لایه عمومی واقعی (PUBLIC_REAL) و ساختگی کنترل‌شده (SYNTHETIC) مدیریت شده و هیچ تعمیمی به سود یا ریسک واقعی سازمان داده نخواهد شد. ارزیابی سه‌سطحی روی مجموعه آزمون قفل‌شده ۶۰ سؤالی در برابر سه خط مبنا (B0، B1 و B2) همراه با ۴ آزمون Ablation، تحلیل خطای بحرانی و سنجش کیفیت زبان فارسی انجام شده و دانش طراحی قابل اتکا برای دستیارهای تحلیلی فین‌تک ایران استخراج می‌گردد.",
    )

    # Formal Supervisor Review Box (paras[169..171])
    paras[169].text = ""
    set_rtl_paragraph(paras[169], rtl=True)
    paras[169].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paras[169].paragraph_format.space_before = Pt(4)
    paras[169].paragraph_format.space_after = Pt(0)
    paras[169].paragraph_format.line_spacing = 1.8
    set_paragraph_shading(paras[169], "F8FAFC")
    set_paragraph_borders(
        paras[169],
        top={"val": "single", "sz": 6, "space": 8, "color": NAVY_HEX},
        right={"val": "single", "sz": 18, "space": 10, "color": NAVY_HEX},
        left={"val": "single", "sz": 4, "space": 8, "color": BORDER_LIGHT},
    )
    r_sup_l = paras[169].add_run("شرح نظر و اصلاحات پیشنهادی استاد راهنما:\n\n")
    style_run(r_sup_l, "B Nazanin", 10.5, bold=True, rtl=True, color_rgb=NAVY)

    paras[170].text = ""
    set_rtl_paragraph(paras[170], rtl=True)
    paras[170].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paras[170].paragraph_format.space_before = Pt(0)
    paras[170].paragraph_format.space_after = Pt(0)
    paras[170].paragraph_format.line_spacing = 1.4
    set_paragraph_shading(paras[170], "F8FAFC")
    set_paragraph_borders(
        paras[170],
        top={"val": "single", "sz": 4, "space": 6, "color": BORDER_INNER},
        right={"val": "single", "sz": 18, "space": 10, "color": NAVY_HEX},
        left={"val": "single", "sz": 4, "space": 8, "color": BORDER_LIGHT},
    )
    r170 = paras[170].add_run("وضعیت بررسی:  [نیازمند اصلاح  /  آماده طرح در مرجع تصویب]        تاریخ:  [تکمیل کنید]")
    style_run(r170, "B Nazanin", 10.5, bold=True, rtl=True, color_rgb=CHARCOAL)

    paras[171].text = ""
    set_rtl_paragraph(paras[171], rtl=True)
    paras[171].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paras[171].paragraph_format.space_before = Pt(0)
    paras[171].paragraph_format.space_after = Pt(4)
    paras[171].paragraph_format.line_spacing = 1.4
    set_paragraph_shading(paras[171], "F8FAFC")
    set_paragraph_borders(
        paras[171],
        bottom={"val": "single", "sz": 6, "space": 8, "color": NAVY_HEX},
        right={"val": "single", "sz": 18, "space": 10, "color": NAVY_HEX},
        left={"val": "single", "sz": 4, "space": 8, "color": BORDER_LIGHT},
    )
    r171 = paras[171].add_run("نام و امضا مطابق ضوابط مؤسسه:  [تکمیل کنید]")
    style_run(r171, "B Nazanin", 10.5, bold=True, rtl=True, color_rgb=CHARCOAL)

    # =========================================================================
    # FILL ALL 13 OFFICIAL TABLES (T00..T12) WITH BOOKTABS LUXURY STYLING
    # Total usable width on A4 (19mm margins) = 6.77in -> target 6.75in per table
    # =========================================================================
    # T00: Revision log (3 cols)
    fill_luxury_table(
        tables[0],
        [
            ["نسخه ۰.۱ — آبان ۱۴۰۵", "پیش‌نویس اولیه یک‌صفحه‌ای", "ارائه ایده اولیه دوقلوی دیجیتال سازمانی چندعاملی برای آی‌بی‌شاپ"],
            ["نسخه ۱.۰ — ۵ دی ۱۴۰۵", "کل سند (عنوان، دامنه، داده، ارزیابی)", "اعمال بازخورد دکتر موسویان: تمرکز بر دستیار مستند و تحلیلی واحد محصول، یکسان‌سازی آمار (۱۵۰ همت و ۱۰۰ پرسنل)، شفاف‌سازی داده واقعی در برابر ساختگی و افزودن نمونه Golden Q&A"],
            ["نسخه ۲.۰ — ۶ دی ۱۴۰۵", "هم‌ترازی محتوایی و بازطراحی بصری", "هم‌ترازی برآورد قطعات و شاخص‌ها (جدول ۶)، افزودن آزمون چهارم Ablation (پیش‌پردازش فارسی)، تصریح امنیت بدون exec/eval، رفع کامل اشکالات نگارشی دوزبانه (BiDi) و بازطراحی رسمی سند در سطح پروپوزال دکترا دانشگاه تهران"],
        ],
        col_widths_in=[1.35, 1.55, 3.85],
        font_size=9.2,
    )

    # T01: Literature Matrix (4 cols)
    fill_luxury_table(
        tables[1],
        [
            ["Hevner et al. (2004)؛ Peffers et al. (2007)", "اصول DSR و مدل شش‌مرحله‌ای DSRM در سیستم‌های اطلاعاتی", "چارچوب کلان؛ نیازمند بومی‌سازی در محدوده زمانی MVP", "ساختاردهی کل چرخه ۶گانه پژوهش و حلقه بازگشت طراحی"],
            ["Gregor & Hevner (2013)؛ Venable et al. (2016)", "چارچوب سهم دانشی DSR و راهبرد ارزیابی FEDS", "نیازمند توازن میان ارزیابی مصنوعی و طبیعی متناسب با ریسک", "تفکیک ارزیابی تکوینی (dev_set) از نهایی (locked_test_set)"],
            ["Cormack et al. (2009)؛ Lewis et al. (2020)", "الگوریتم ادغام RRF و معرفی رسمی معماری RAG", "Naive RAG تک‌لایه در اصطلاحات دقیق و جداول ضعف دارد", "مبنای انتخاب RAG به جای Fine-Tuning (D03) و RRF در D01"],
            ["Chen et al. (2021) — FinQA", "بنچمارک استدلال عددی چندمرحله‌ای روی متن و جدول مالی", "داده انگلیسی؛ نشان داد LLM بدون کد دچار خطای عددی است", "توجیه جداسازی محاسبات در موتور قطعی پایتون (D02، R03)"],
            ["Gao et al. (2023)؛ Sawarkar et al. (2024)", "مرور Modular RAG و معماری Blended RAG سازمانی", "تمرکز بر انگلیسی؛ نیازمند سنجش سهم هر مؤلفه", "طراحی بازیابی ترکیبی فارسی (D01) و آزمون Ablation (T05)"],
            ["Es et al. (2023)؛ Asai et al. (2023)", "ارزیابی RAGAS (وفاداری/مرتبط‌بودن) و نقد بازتابی Self-RAG", "سوگیری داور LLM و هزینه بالای بازآموزی در Self-RAG", "سنجش وفاداری کنار خطای بحرانی (T02) و گاردریل سبک (D06)"],
            ["Reddy et al. (2024) — DocFinQA", "استدلال مالی روی اسناد بلند (~۱۲۳ هزار واژه) و جداول", "افت شدید دقت LLMها در اسناد بلند مالی بدون قطعه‌بندی جدولی", "طراحی قطعه‌بندی آگاه از ساختار سند و جدول فارسی (D05)"],
            ["Wallat et al. (2025) — ICTIR", "تمایز صحت استناد از وفاداری واقعی استناد در RAG", "تا ۵۷٪ استنادهای RAG ساده ممکن است توجیه‌سازی پسینی باشند", "الزام نمایش نقل‌قول شاهد (R02)، سنجش وفاداری و HITL (R08)"],
            ["محصولات مشابه: فیپیران، ابزارهای جهانی و LLM خام", "آمار عمومی صندوق (فیپیران) یا تحلیل اسناد انگلیسی", "نبود پرسش‌وپاسخ مستند فارسی، نبود ترکیب امیدنامه و رقبا، توهم LLM", "تبیین دقیق شکاف کاربردی در واحد مدیریت محصول آی‌بی‌شاپ"],
        ],
        col_widths_in=[1.55, 1.75, 1.70, 1.75],
        font_size=8.8,
    )

    # T02: Research Questions (4 cols)
    fill_luxury_table(
        tables[2],
        [
            ["Q01", "مدیران محصول آی‌بی‌شاپ در پایش صندوق‌ها و تحلیل رقبا با چه نیازمندی‌ها، گلوگاه‌ها و خطاهایی مواجه هستند؟", "مصاحبه نیمه‌ساختاریافته، مشاهده فرایند و تحلیل اسناد", "گزارش نیازسنجی، جدول R01–R08 و زمان خط مبنای دستی (B0)"],
            ["Q02", "چه معماری ترکیبی می‌تواند به پرسش‌های اسنادی و عددی مدیران محصول با استناد دقیق و بدون توهم پاسخ دهد؟", "طراحی مصنوع (DSR)، دفتر تصمیم طراحی و پیاده‌سازی MVP", "معماری نهایی، دفتر D01–D07 و قبولی ۱۰۰٪ تست‌های T01"],
            ["Q03", "عملکرد MVP از نظر بازیابی، وفاداری استناد، صحت عددی، خطای بحرانی، کیفیت فارسی، سرعت و هزینه در برابر خطوط مبنا چگونه است؟", "ارزیابی مستقل روی مجموعه قفل‌شده ۶۰ سؤالی و آزمون کاربری", "جداول مقایسه با B0/B1/B2 (T02–T04 و T06) و گزارش تحلیل خطا"],
            ["Q04", "آزمون حذف مؤلفه (Ablation) و مقایسه مدل اقتصادی در برابر پیشرفته چه اصول طراحی قابل تعمیمی تولید می‌کند؟", "اجرای ۴ آزمون Ablation و مقایسه دو رده مدل روی مجموعه قفل‌شده", "نتایج Ablation و مصالحه هزینه–کیفیت (T05) و اصول طراحی فصل ۶"],
        ],
        col_widths_in=[0.55, 2.50, 1.85, 1.85],
        font_size=9.1,
        center_cols=(0,),
    )

    # T03: DSRM 6 Activities (3 cols)
    fill_luxury_table(
        tables[3],
        [
            ["۱. شناسایی مسئله و انگیزه", "تحلیل زمینه آی‌بی‌شاپ، مشاهده فرایند محصول و مرور پیشینه هدفمند", "بیان مسئله مستند، ماتریس پیشینه (جدول ۲) و سند قفل دامنه"],
            ["۲. تعیین اهداف راه‌حل", "نیازسنجی ساختاریافته و تدوین نیازمندی‌های شش‌گانه و آستانه‌ها", "جدول نیازمندی‌ها (R01–R08) و معیارهای پذیرش پیش از آزمون"],
            ["۳. طراحی و توسعه", "پیاده‌سازی خط لوله فارسی، Hybrid RAG، موتور پایتون، RBAC و UI", "MVP اجرایی (v1.0-frozen)، دفتر D01–D07 و آزمون‌های pytest"],
            ["۴. نمایش کاربرد", "اجرای سناریوهای مستند، محاسباتی، بی‌جواب و RBAC در رابط وب", "گزارش نمایش کاربرد، اسکرین‌شات‌های زنده و دموی دفاع"],
            ["۵. ارزیابی", "ارزیابی تکوینی (dev_set) و نهایی سه‌سطحی در برابر B0–B2 + Ablation", "نتایج T01–T06، گزارش تحلیل خطای بحرانی و ارزیابی کاربری"],
            ["۶. انتقال نتایج", "نگارش پایان‌نامه شش‌فصلی، بسته‌بندی Git/Docker و ارائه دفاع", "پایان‌نامه نهایی، مخزن قابل بازتولید و اسلایدهای دفاع"],
        ],
        col_widths_in=[1.65, 2.65, 2.45],
        font_size=9.2,
    )

    # T04: Requirements & Acceptance Criteria (4 cols)
    fill_luxury_table(
        tables[4],
        [
            ["R01 (کسب‌وکار)", "کاهش زمان دستیابی به پاسخ مستند مقایسه‌ای نسبت به جست‌وجوی دستی (واحد محصول)", "ضروری", "کاهش حداقل ۵۰٪ میانگین زمان پاسخ معتبر نسبت به B0"],
            ["R02 (عملکردی-استناد)", "پاسخ مستند با نام سند، نسخه، بخش و نقل‌قول دقیق شاهد (ممیزی تصمیم)", "ضروری", "Citation Faithfulness ≥ 90% روی مجموعه قفل‌شده"],
            ["R03 (عملکردی-محاسبه)", "اجرای رتبه‌بندی و اختلاف نرخ جداول توسط توابع مجاز کد قطعی پایتون (بدون exec/eval آزاد)", "ضروری", "صحت محاسبات عددی: Numerical Accuracy = 100%"],
            ["R04 (کیفیتی)", "تأخیر قابل قبول، خطای بحرانی ناچیز و نگارش روان فارسی بدون غلط دستوری", "ضروری", "تأخیر p95 ≤ 12s (API) یا ≤ 3s (آفلاین)؛ Critical Error ≤ 2%؛ کیفیت فارسی حداقل ۴ از ۵"],
            ["R05 (داده‌ای)", "پاکسازی فارسی، حفظ ساختار جداول و برچسب‌گذاری شفاف منشأ داده", "ضروری", "۱۰۰٪ قطعات با فراداده کامل و برچسب PUBLIC_REAL/SYNTHETIC"],
            ["R06 (کنترلی-RBAC)", "جلوگیری از مشاهده اسناد غیرمجاز با فیلتر سطح دسترسی پیش از بازیابی", "ضروری", "نرخ نشت دسترسی: RBAC Leak Rate = 0%"],
            ["R07 (کنترلی-گاردریل)", "اعلام صریح نبود شواهد کافی در پرسش‌های خارج از دامنه یا فاقد سند", "ضروری", "صحت امتناع: Abstention Accuracy ≥ 90%"],
            ["R08 (انسانی-HITL)", "بازبینی شاهد، ثبت تأیید/رد در Audit Log و نمایش هشدار داده ساختگی", "ضروری", "ثبت ۱۰۰٪ تعاملات در لاگ ممیزی و نمایش واضح هشدار در UI"],
        ],
        col_widths_in=[1.30, 2.40, 0.70, 2.35],
        font_size=8.9,
        center_cols=(2,),
    )

    # T05: Data Sources & Roles (4 cols)
    fill_luxury_table(
        tables[5],
        [
            ["اسناد عمومی صندوق‌های آی‌بی‌شاپ (PUBLIC_REAL: امیدنامه‌ها و شرایط صدور/ابطال)", "مخزن دانش متنی برای بازیابی مستند مقررات و ویژگی‌ها", "۸ تا ۱۲ سند پاکسازی‌شده (۳۵ تا ۵۰ قطعه ساختارمند و جدول‌محور)", "عمومی و غیرمحرمانه (iBshop.ir و منابع رسمی بازار سرمایه)"],
            ["جداول بنچمارک رقبا و آمار صندوق‌ها (PUBLIC_REAL + SYNTHETIC)", "ورودی موتور محاسباتی قطعی پایتون برای مقایسه و رتبه‌بندی", "۱۲ تا ۱۵ صندوق و رقیب × ۱۵ تا ۲۱ شاخص محصولی و مالی", "بخش عمومی آزاد؛ بخش مقایسه‌ای داخلی با برچسب SYNTHETIC"],
            ["یادداشت‌های داخلی شبیه‌سازی‌شده محصول (SYNTHETIC)", "آزمون کنترل دسترسی پیشینی (RBAC) میان نقش‌ها", "۶ تا ۱۰ یادداشت با سطوح product_team و executive_only", "ساختگی کنترل‌شده صرفاً برای آزمون امنیتی (T04)"],
            ["مجموعه توسعه (dev_set) و آزمون قفل‌شده (locked_test_set)", "ارزیابی تکوینی و ارزیابی مستقل نهایی بدون نشت داده", "۲۰ پرسش توسعه + ۶۰ پرسش قفل‌شده (هش SHA-256)", "تولیدشده توسط پژوهشگر با مرجع استنادی مشخص"],
        ],
        col_widths_in=[1.80, 1.65, 1.65, 1.65],
        font_size=9.0,
    )

    # T06: Initial Design Decisions (4 cols)
    fill_luxury_table(
        tables[6],
        [
            ["D01: بازیابی ترکیبی (BM25 فارسی + برداری + RRF)", "کلیدواژه‌ای صرف یا برداری صرف", "ترکیب دقت اصطلاحات مالی با درک مترادف‌های فارسی", "آزمون T02 و Ablation در T05"],
            ["D02: موتور محاسباتی قطعی پایتون (توابع مجاز)", "محاسبه مستقیم توسط LLM یا exec/eval آزاد", "تضمین صحت عددی ۱۰۰٪ و پیشگیری از تزریق کد", "آزمون واحد T01 و صحت عددی T03"],
            ["D03: معماری RAG + پرامپت ساختاری", "بازآموزی (Fine-Tuning) مدل زبانی", "به‌روزشدن مداوم اسناد صندوق‌ها و الزام ارجاع به بند", "وفاداری استناد T02 و تحلیل هزینه"],
            ["D04: روتر چندارائه‌دهنده LLM (اقتصادی/پیشرفته/آفلاین)", "وابستگی به یک مدل گران یا Ollama محلی", "نبود GPU محلی، سنجش مصالحه هزینه–کیفیت و پایداری دمو", "مقایسه دو مدل در T05"],
            ["D05: قطعه‌بندی جدول‌محور + نرمال‌ساز فارسی", "قطعه‌بندی با طول کاراکتری ثابت", "جلوگیری از شکستن جداول امیدنامه و خطای ی/ک و نیم‌فاصله", "تست پاکسازی T01 و بازیابی T02"],
            ["D06: فیلتر RBAC پیشینی + گاردریل آستانه شواهد", "فیلتر پسینی روی خروجی تولیدشده", "جلوگیری قطعی از نشت دسترسی و کاهش خطای بحرانی", "آزمون امنیت و امتناع T04"],
            ["D07: رابط وب فارسی RTL با رویکرد UI-First", "رابط خط فرمان یا نوت‌بوک", "کاربری واقعی مدیر محصول، نمایش شاهد و بازبینی انسانی", "تست یکپارچگی T01 و کاربری T06"],
        ],
        col_widths_in=[1.85, 1.45, 2.00, 1.45],
        font_size=8.9,
    )

    # T07: Evaluation Claims & Metrics (4 cols)
    fill_luxury_table(
        tables[7],
        [
            ["T01: صحت اجزا و یکپارچگی", "نرخ قبولی آزمون‌های واحد (پاکسازی، محاسبه، RBAC) و یکپارچگی API", "مجموعه آزمون خودکار pytest", "۱۰۰٪ قبولی (شرط پایداری مهندسی)"],
            ["T02: دقت بازیابی و استناد", "شاخص‌های Recall@5، MRR و Citation Faithfulness در برابر B1 و B2", "locked_test_set (۶۰ سؤال) + تطبیق بند شاهد", "Recall@5 ≥ 0.85؛ MRR ≥ 0.75؛ Faithfulness ≥ 90%"],
            ["T03: صحت عددی و خطای بحرانی", "Numerical Accuracy جدولی و Critical Error Rate کل بنچمارک", "مرجع محاسباتی قطعی + Rubric خطای بحرانی", "Numerical Acc = 100%؛ Critical Error ≤ 2%"],
            ["T04: امنیت، امتناع و فارسی", "RBAC Leak Rate، Abstention Accuracy و امتیاز نگارش فارسی", "سؤالات غیرمجاز، بی‌جواب و چک‌لیست فارسی", "RBAC Leak = 0%؛ Abstention ≥ 90%؛ کیفیت فارسی حداقل ۴ از ۵"],
            ["T05: سهم مؤلفه و مصالحه مدل", "تفاوت دقت، تأخیر (p50/p95) و هزینه توکن در ۴ آزمون Ablation و دو مدل", "لاگ خودکار زمان و توکن روی locked_test_set", "p95 ≤ 12s (API) یا ≤ 3s (آفلاین) + گزارش مصالحه"],
            ["T06: کارآمدی کاربری و فرایندی", "کاهش زمان پاسخ معتبر، موفقیت وظیفه و رضایت لیکرت (۱ تا ۵) در برابر B0", "۳ تا ۵ ارزیاب با توازن ترتیب (Counterbalancing)", "کاهش زمان حداقل ۵۰٪؛ موفقیت حداقل ۸۵٪؛ لیکرت حداقل ۴ از ۵"],
        ],
        col_widths_in=[1.45, 1.90, 1.50, 1.90],
        font_size=8.9,
    )

    # T08: Validity Risks & Controls (3 cols)
    fill_luxury_table(
        tables[8],
        [
            ["نشت مجموعه آزمون به تنظیمات سامانه (Data Leakage)", "بیش‌برآورد مصنوعی دقت بازیابی و استناد", "تفکیک کامل dev_set از locked_test_set و قفل‌سازی با هش SHA-256"],
            ["اثر یادگیری در ارزیابی کاربری", "برتری غیرواقعی روش دوم در مقایسه زمانی با B0", "اجرای پروتکل توازن ترتیب و دو مجموعه وظیفه هم‌سطح مجزا"],
            ["محدودیت تعمیم ناشی از داده ساختگی (SYNTHETIC)", "عدم امکان ادعای اثر واقعی بر سود یا ریسک سازمان", "برچسب‌گذاری شفاف، محدودسازی ادعا به کارایی فنی و گزارش محدودیت"],
            ["سوگیری داوری کیفی یا خطای داور LLM", "نمره‌دهی ناهمگون به کیفیت فارسی و وفاداری استناد", "دستورالعمل نمره‌دهی صریح (Rubric) و بازبینی چشمی موارد مرزی"],
        ],
        col_widths_in=[2.10, 2.05, 2.60],
        font_size=9.1,
    )

    # T09: Schedule & Milestones (4 cols)
    fill_luxury_table(
        tables[9],
        [
            ["مایلستون ۱: تصویب پروپوزال رسمی", "هفته ۱ (۵ تا ۱۰ دی ۱۴۰۵)", "پروپوزال رسمی .docx، ماتریس پیشینه و نمونه Golden Q&A", "دانشجو / تأیید استاد راهنما (دکتر موسویان)"],
            ["مایلستون ۲: نیازسنجی، داده و خط مبنا", "هفته ۲ (۱۱ تا ۱۷ دی ۱۴۰۵)", "ابزار نیازسنجی، خط لوله فارسی، locked_test_set و نتایج B1/B2", "دانشجو / تأیید کیفیت داده و عدم نشت"],
            ["مایلستون ۳: پیاده‌سازی MVP و ارزیابی", "هفته‌های ۳ و ۴ (۱۸ تا ۳۰ دی ۱۴۰۵)", "MVP اجرایی، قبولی pytest، ارزیابی قفل‌شده، Ablation و تحلیل خطا", "دانشجو / عبور از آستانه‌های T01–T06"],
            ["مایلستون ۴: پایان‌نامه ۶ فصلی و دفاع", "هفته ۵ (۱ تا ۱۵ بهمن ۱۴۰۵)", "پایان‌نامه کامل .docx، بسته Git/Docker و اسلایدهای دفاع", "دانشجو / آمادگی کامل جلسه دفاع بهمن ۱۴۰۵"],
        ],
        col_widths_in=[1.60, 1.35, 2.15, 1.65],
        font_size=9.0,
    )

    # T10: Budget & Resources (4 cols)
    fill_luxury_table(
        tables[10],
        [
            ["اعتبار API مدل‌های زبانی (اقتصادی + پیشرفته)", "حدود ۲ میلیون توکن (توسعه، ارزیابی و دمو)", "۵ تا ۱۵ دلار (یا معادل رپر داخلی / لایه رایگان Gemini)", "استفاده از حالت آفلاین در تست‌های مکرر و API در ارزیابی نهایی"],
            ["زیرساخت توسعه و استقرار", "لپ‌تاپ شخصی (Local-Only) + گزینه VPS شخصی در دفاع", "صفر (لوکال) / حداکثر ۵۰۰ هزار تومان ماهانه برای VPS اختیاری", "اجرای کامل بدون نیاز به GPU محلی (Ollama)"],
            ["نیروی انسانی (پژوهشگر و ارزیابان)", "۵ هفته پژوهشگر + ۱۵ دقیقه برای ۳ تا ۵ ارزیاب", "مشارکت دانشگاهی و داوطلبانه (بدون هزینه نقدی)", "استفاده از فرم کوتاه ساختاریافته برای ارزیابی کاربری"],
        ],
        col_widths_in=[1.65, 1.65, 1.65, 1.80],
        font_size=9.0,
    )

    # T11: Execution Risks (4 cols)
    fill_luxury_table(
        tables[11],
        [
            ["محدودیت API خارجی یا اختلال اینترنت (متوسط)", "توقف موقت ارزیابی یا دموی زنده", "طراحی روتر چندارائه‌دهنده (D04) توسط دانشجو", "سوییچ فوری به رپر داخلی یا حالت extractive_offline"],
            ["ممنوعیت خروج داده داخلی آی‌بی‌شاپ (قطعی)", "کمبود داده واقعی برای بخش رقبا", "تفکیک شفاف PUBLIC_REAL و SYNTHETIC", "تولید داده ساختگی مستند با محدودسازی صادقانه ادعاها"],
            ["فشردگی زمان تا دفاع بهمن ۱۴۰۵ (بالا)", "ناتمام ماندن تحلیل خطا یا پایان‌نامه", "برنامه ۵ هفته‌ای و ثبت لاگ‌ها از روز اول", "اولویت‌بندی F01–F05 و انتقال توسعه‌های فرعی به فصل ۶"],
        ],
        col_widths_in=[1.75, 1.35, 1.75, 1.90],
        font_size=9.0,
    )

    # T12: Research Traceability Matrix (4 cols)
    fill_luxury_table(
        tables[12],
        [
            ["Q01، R01 (گلوگاه و کاهش زمان پاسخ)", "D07 (UI فارسی)، F01، F02", "T06 (کاهش حداقل ۵۰٪ زمان نسبت به B0 + لیکرت)", "بخش‌های ۱، ۴، ۵، ۸ و ۹"],
            ["Q02، R02، R05 (پاسخ مستند و کیفیت فارسی)", "D01 (Hybrid RAG)، D03، D05 (جدول‌محور)، F01، F06", "T01 (Unit) و T02 (Recall@5 ≥ 0.85؛ Faithfulness ≥ 90%)", "بخش‌های ۵، ۶، ۷ و ۸"],
            ["Q02، R03 (تحلیل عددی بدون توهم)", "D02 (موتور قطعی پایتون)، F02", "T01 و T03 (Numerical Acc = 100%؛ Critical Error ≤ 2%)", "بخش‌های ۵، ۷ و ۸"],
            ["Q03، R06، R07 (امنیت دسترسی و گاردریل)", "D06 (Pre-Retrieval RBAC + آستانه شواهد)، F03، F04", "T01 و T04 (RBAC Leak = 0%؛ Abstention ≥ 90%)", "بخش‌های ۵، ۶، ۷ و ۹"],
            ["Q03، Q04، R04 (کیفیت فارسی، تأخیر و مصالحه مدل)", "D04 (LLM Router اقتصادی/پیشرفته/آفلاین)، F05، F07", "T04 (کیفیت فارسی حداقل ۴ از ۵) و T05 (Ablation و دو مدل)", "بخش‌های ۷، ۸ و ۹"],
            ["Q01–Q04، R08 (بازبینی انسانی و شفافیت)", "D07 (HITL + Audit Log)، F05، F07", "T01 (Integration) و T06 (ثبت ۱۰۰٪ بازخوردها و هشدار)", "بخش‌های ۵، ۷، ۸ و ۱۱"],
        ],
        col_widths_in=[1.75, 1.85, 2.15, 1.00],
        font_size=8.9,
    )

    # =========================================================================
    # REMOVE ALL TEMPLATE GUIDANCE & UNUSED PLACEHOLDER PARAGRAPHS (from snapshot!)
    # =========================================================================
    delete_indices = [
        2,                    # قالب خام قابل ویرایش...
        13, 14, 15, 16, 17,   # راهنمای استفاده از قالب block
        19,                   # راهنمای تکمیل TOC
        23,                   # برای ثبت موارد بیشتر T00
        27, 30, 33, 36,       # راهنمای تکمیل Sec 1
        41, 44, 46, 49,       # راهنمای تکمیل Sec 2 + برای ثبت T01
        54, 57, 59, 62,       # راهنمای تکمیل Sec 3 + برای ثبت T02
        67, 70, 71, 73,       # راهنمای تکمیل Sec 4 + notes T03
        78, 81, 84, 85, 87,   # راهنمای تکمیل Sec 5 + notes T04
        92, 94, 97, 100, 103, # راهنمای تکمیل Sec 6 + برای ثبت T05
        108, 111, 113, 115, 117,  # راهنمای تکمیل Sec 7 + [ادامه متن...] + برای ثبت T06
        122, 125, 128, 130,   # راهنمای تکمیل Sec 8 + برای ثبت T07
        135, 138, 141, 144, 147,  # راهنمای تکمیل Sec 9 + برای ثبت T08
        151, 153, 155, 157,   # برای ثبت T09/T10/T11 + راهنمای تکمیل 10.1
        162, 165, 166, 168,   # راهنمای تکمیل 11.1 + برای ثبت T12 + پیش از ارسال + راهنمای تکمیل 11.2
    ]
    blank_indices = [12, 24, 38, 51, 64, 75, 89, 105, 119, 132, 148, 159]
    for idx in sorted(set(delete_indices + blank_indices), reverse=True):
        delete_paragraph(paras[idx])

    doc.save(str(OUTPUT_PATH))
    print("Successfully built doctoral proposal v2:", OUTPUT_PATH)


if __name__ == "__main__":
    build()
