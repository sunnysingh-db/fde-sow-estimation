"""Render the FDE scoping document (.docx) from a Markdown file written per templates/scoping-doc-template.md.

Usage:  python build_scoping_docx.py scoping.md "<Customer>_<Use_case>_FDE_Scoping_v<N>.docx"
Supports: # / ## / ### / #### headings, paragraphs, - or * bullets, 1. numbered items, > notes,
          markdown tables (| a | b | with a |---| separator row), **bold** and *italic* inline.
Needs:  python-docx (auto-installs if missing; otherwise the .md is delivered as-is).
Header uses the official Databricks logo (downloaded once, cached as databricks_logo.png; text fallback offline).
Prints a JSON report: status ok | check_failed | fallback_markdown, headings, tables, logo and problems.
"""
import json, os, re, sys

BANNED = re.compile(r"\bRSA\b|Resident Solutions? Architect", re.I)
INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")


# ---------------------------------------------------------------- Databricks logo (downloaded at run time, cached locally)
LOGO_URLS = ["https://upload.wikimedia.org/wikipedia/commons/thumb/6/63/Databricks_Logo.png/1280px-Databricks_Logo.png",
             "https://upload.wikimedia.org/wikipedia/commons/6/63/Databricks_Logo.png"]


def get_logo(work_dir="."):
    """Return a path to the official Databricks logo PNG, or None (callers fall back to the text logo)."""
    import os, urllib.request
    for p in (os.path.join(work_dir, "databricks_logo.png"), "databricks_logo.png"):
        try:
            if os.path.exists(p) and open(p, "rb").read(8) == b"\x89PNG\r\n\x1a\n":
                return p
        except Exception:
            pass
    target = os.path.join(work_dir, "databricks_logo.png")
    for u in LOGO_URLS:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (fde-sow-estimation renderer)"})
            data = urllib.request.urlopen(req, timeout=20).read()
            if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 5000:
                with open(target, "wb") as f:
                    f.write(data)
                return target
        except Exception:
            continue
    return None


def add_header(doc, title, styled=True, work_dir="."):
    """Logo (or text fallback) + document title in every page header. Returns 'image' or 'text'."""
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_TAB_ALIGNMENT
    sec = doc.sections[0]
    hp = sec.header.paragraphs[0]
    logo = get_logo(work_dir)
    mode = "text"
    if logo:
        try:
            hp.add_run().add_picture(logo, height=Inches(0.42))
            mode = "image"
        except Exception:
            logo = None
    if not logo:
        r1 = hp.add_run("databricks"); r1.bold = True; r1.font.size = Pt(14)
        if styled: r1.font.color.rgb = RGBColor(0xFF, 0x36, 0x21)
    usable = sec.page_width - sec.left_margin - sec.right_margin
    hp.paragraph_format.tab_stops.add_tab_stop(usable, WD_TAB_ALIGNMENT.RIGHT)
    r2 = hp.add_run("\t" + title); r2.bold = True; r2.font.size = Pt(10)
    return mode


def _runs(par, text, size=None, bold_all=False):
    from docx.shared import Pt
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = par.add_run(part[2:-2]); run.bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = par.add_run(part[1:-1]); run.italic = True
        else:
            run = par.add_run(part)
        if bold_all: run.bold = True
        if size: run.font.size = Pt(size)


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render(md_text, out_path):
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1)
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10)
    logo = add_header(doc, "FDE Scoping Document", True, os.path.dirname(os.path.abspath(out_path)))

    def shade(cell, hexcolor):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
        tcPr.append(shd)

    lines = md_text.splitlines()
    i, n_h, n_t = 0, 0, 0
    sizes = {1: 18, 2: 14, 3: 12, 4: 11}
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1)); n_h += 1
            p = doc.add_paragraph(); _runs(p, m.group(2), size=sizes[lvl], bold_all=True)
            p.paragraph_format.space_before = Pt(10 if lvl <= 2 else 6); p.paragraph_format.keep_with_next = True
            i += 1; continue
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            head = _cells(line); body = []
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                body.append(_cells(lines[i])); i += 1
            t = doc.add_table(rows=1, cols=len(head)); t.style = "Table Grid"; n_t += 1
            for c, h in enumerate(head):
                cell = t.rows[0].cells[c]; cell.text = ""; _runs(cell.paragraphs[0], h, size=9, bold_all=True); shade(cell, "D9D9D9")
            for r in body:
                cells = t.add_row().cells
                for c in range(len(head)):
                    cells[c].text = ""; _runs(cells[c].paragraphs[0], r[c] if c < len(r) else "", size=9)
            doc.add_paragraph()
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            p = doc.add_paragraph(style="List Bullet"); _runs(p, m.group(1)); i += 1; continue
        m = re.match(r"^\s*\d+[.)]\s+(.*)$", line)
        if m:
            p = doc.add_paragraph(style="List Number"); _runs(p, m.group(1)); i += 1; continue
        if line.startswith(">"):
            p = doc.add_paragraph(); _runs(p, line.lstrip("> "), size=9); p.paragraph_format.left_indent = Inches(0.3); i += 1; continue
        # paragraph: join following plain lines
        buf = [line.strip()]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,4}\s|\s*[-*]\s|\s*\d+[.)]\s|\s*\||>)", lines[i]):
            buf.append(lines[i].strip()); i += 1
        p = doc.add_paragraph(); _runs(p, " ".join(buf))
    doc.save(out_path)
    return {"headings": n_h, "tables": n_t, "logo": logo}


def self_check(md_text, out_path):
    from docx import Document
    d = Document(out_path)
    text = "\n".join(p.text for p in d.paragraphs)
    for t in d.tables:
        for row in t.rows:
            for c in row.cells: text += "\n" + c.text
    problems = []
    if BANNED.search(text): problems.append("banned term found")
    if len(text.strip()) < 0.5 * len(re.sub(r"[|#*>-]", "", md_text).strip()): problems.append("content appears truncated")
    return problems


def main(md_path, out_path):
    md_text = open(md_path, encoding="utf-8").read()
    if BANNED.search(md_text):
        print(json.dumps({"status": "invalid", "errors": ["banned term 'RSA' / 'Resident Solution Architect' in markdown"]}, indent=2)); return 2
    try:
        import docx  # noqa: F401
    except ImportError:
        try:
            import subprocess
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "python-docx"], check=True, timeout=180)
        except Exception:
            print(json.dumps({"status": "fallback_markdown", "file": md_path}, indent=2)); return 0
    info = render(md_text, out_path)
    problems = self_check(md_text, out_path)
    print(json.dumps({"status": "ok" if not problems else "check_failed", "file": out_path, **info, "problems": problems}, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
