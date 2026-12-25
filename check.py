"""Automatic checks for REVIEW.md (rows marked "auto") and repository integrity gates.
Run after build.ps1: python -B check.py

Prints each failure with its REVIEW.md or gate id, then OK or FAILED. Exit code 1 on any blocking failure.
Needs PyMuPDF (pip install pymupdf) and a fetched origin/main (git fetch).
"""
import glob
import os
import re
import subprocess
import sys

import pymupdf

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
NOTES = "notes/2026-11_threeNotebookPages"
HUJURAT = "notes/2026-12_surahAlHujurat/surahAlHujurat.tex"
HUJURAT_PDFS = ["pdf/guides/surahAlHujurat_ar.pdf", "pdf/guides/surahAlHujurat_en.pdf"]
BOOKS = {"ar": "pdf/islamicThoughts_ar.pdf", "en": "pdf/islamicThoughts_en.pdf"}
FAMILY = {"ar": "pdf/familyStories_ar.pdf", "en": "pdf/familyStories_en.pdf"}
PAGES_BASE = "https://ahmedaaahussein.github.io/islamicThoughtsRepo/"
NAMES = ["أحمد حسين", "Ahmed Hussein"]
SELF = {"REVIEW.md", "CLAUDE.md", "check.py"}

# Izhar letters (throat letters where nun sakinah keeps its sukun in Hafs Madinah Mushaf)
IZHAR_LETTERS = set("ءأإؤئآهعحغخ")
# The four izhar mutlaq words in Hafs where nun sakinah before waw/ya inside one word keeps its sukun
IZHAR_MUTLAQ_STEMS = ("دنيا", "بنيان", "قنوان", "صنوان")
ARABIC_MARKS_RE = re.compile(r"[\u064b-\u065f\u0670\u06d6-\u06ed]")


def mask_izhar_mutlaq(text):
    """Mask only the internal nun-sukun inside the four Hafs izhar mutlaq words,
    keeping surrounding letters intact so preceding sukun errors are never hidden."""
    tokens = []
    for tok in text.split():
        skeleton = ARABIC_MARKS_RE.sub("", tok)
        if any(stem in skeleton for stem in IZHAR_MUTLAQ_STEMS):
            tok = re.sub(r"ن\u0652(?=[وي])", "ن", tok)
        tokens.append(tok)
    return " ".join(tokens)

# Personal-repo decoupling tokens (constructed without literal trigger words in source)
FORBIDDEN_DECOUPLE_PATTERNS = [
    re.compile(r"\b" + "are" + "cos" + r"\b", re.I),
    re.compile("repos_" + "Thermal", re.I),
    re.compile("vapor" + "Compression", re.I),
    re.compile("heatPump" + "Control", re.I),
    re.compile("prem" + "Analysis", re.I),
    re.compile("fluidStructure" + "Cfd", re.I),
    re.compile("vortex" + "Lattice", re.I),
    re.compile("hingeless" + "Rotor", re.I),
    re.compile("Authorship\\s*&\\s*Implementation\\s*Disclosure", re.I),
    re.compile("AI\\s+engineering\\s+assistants", re.I),
]

fails, warns = [], []


def fail(rid, msg):
    fails.append(f"{rid}: {msg}")


def warn(rid, msg):
    warns.append(f"{rid}: {msg}")


def norm(path):
    return path.replace("\\", "/")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def strip_tex_comments(text):
    out = []
    for line in text.splitlines():
        # Strip unescaped % comments
        m = re.search(r"(?<!\\)(?:\\\\)*%", line)
        out.append(line[: m.start()] if m else line)
    return "\n".join(out)


def extract_macro_args(text, macro_names=("Q", "QB")):
    """Extract (line_no, macro_name, arg) for balanced-brace calls like \\Q{...} or \\QB{...}."""
    results = []
    pat = re.compile(r"\\(" + "|".join(macro_names) + r")\s*\{")
    for m in pat.finditer(text):
        name = m.group(1)
        start = m.end()
        depth = 1
        i = start
        while i < len(text) and depth > 0:
            ch = text[i]
            if ch == "\\" and i + 1 < len(text):
                i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            i += 1
        if depth == 0:
            line_no = text.count("\n", 0, m.start()) + 1
            results.append((line_no, name, text[start : i - 1]))
    return results


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed: {r.stderr.strip()} (run git fetch first?)")
    return r.stdout


tracked = [norm(p) for p in git("ls-files").splitlines() if p]
text_files = [p for p in tracked if p.endswith((".tex", ".html", ".md", ".css", ".ps1")) and p not in SELF]
tex_files = [p for p in tracked if p.endswith(".tex")]

# Discover reflection topics dynamically from onePager.tex
heads = re.findall(r"\\topichead\{(\d+)\}\{\\lbl\{([^}]*)\}\{([^}]*)\}\}", read(f"{NOTES}/onePager.tex"))
expected_one_pagers = 2 * len(heads)

# B7: one-pagers and standalone guides are strictly one page, have unique prefixes & matching PNGs;
# both books and family booklets exist and open cleanly
one_pagers = sorted(norm(p) for p in glob.glob("pdf/onePagers/*.pdf"))
guides = sorted(norm(p) for p in glob.glob("pdf/guides/*.pdf"))

if expected_one_pagers == 0 or len(one_pagers) != expected_one_pagers:
    fail("B7", f"expected {expected_one_pagers} reflection one-pagers in pdf/onePagers/, found {len(one_pagers)}")

seen_prefixes = {}
for p in one_pagers:
    base = os.path.basename(p)
    m = re.fullmatch(r"(\d+)_[A-Za-z0-9]+_(ar|en)\.pdf", base)
    if not m:
        fail("B7", f"unexpected filename in pdf/onePagers/ (must be <N>_<slug>_(ar|en).pdf): {p}")
    else:
        key = (int(m.group(1)), m.group(2))
        if key in seen_prefixes:
            fail("B7", f"duplicate numeric prefix in pdf/onePagers/: {seen_prefixes[key]} and {p}")
        seen_prefixes[key] = p
    with pymupdf.open(p) as d:
        if d.page_count != 1:
            fail("B7", f"{p} has {d.page_count} pages (must be 1)")

for req in HUJURAT_PDFS:
    if req not in guides:
        fail("B7", f"missing expected standalone guide PDF: {req}")
for p in guides:
    with pymupdf.open(p) as d:
        if d.page_count != 1:
            fail("B7", f"{p} has {d.page_count} pages (must be 1)")

# Share PNG parity: every one-pager and guide has its share PNG, and no orphan PNGs remain
expected_pngs = {
    f"pdf/share/{os.path.splitext(os.path.basename(p))[0]}.png" for p in one_pagers
} | {
    f"pdf/share/guide_{os.path.splitext(os.path.basename(p))[0]}.png" for p in guides
}
actual_pngs = {norm(p) for p in glob.glob("pdf/share/*.png")}
for missing_png in sorted(expected_pngs - actual_pngs):
    fail("B7", f"missing share image: {missing_png}")
for orphan_png in sorted(actual_pngs - expected_pngs):
    fail("B7", f"orphan share image with no matching PDF: {orphan_png}")

docs = {}
for lang, p in BOOKS.items():
    try:
        docs[lang] = pymupdf.open(p)
        if docs[lang].page_count < 10:
            fail("B7", f"{p} has only {docs[lang].page_count} pages")
    except Exception as e:  # missing or unreadable
        fail("B7", f"{p} does not open: {e}")

family_docs = {}
for lang, p in FAMILY.items():
    try:
        family_docs[lang] = pymupdf.open(p)
        if family_docs[lang].page_count < 4:
            fail("B7", f"{p} has only {family_docs[lang].page_count} pages")
    except Exception as e:
        fail("B7", f"{p} does not open: {e}")

# B8: pdfauthor metadata must stay empty on all PDFs; byline shares last page with feedback box
# and never overlaps the page number (checked geometrically for both EN and AR)
all_pdf_paths = list(BOOKS.values()) + list(FAMILY.values()) + one_pagers + guides
for p in all_pdf_paths:
    if not os.path.exists(p):
        continue
    with pymupdf.open(p) as d:
        meta_author = (d.metadata or {}).get("author", "") or ""
        if meta_author.strip():
            fail("B8", f"{p}: PDF Author metadata must be empty, got {meta_author!r}")

for lang, doc in docs.items():
    page = doc[-1]
    if "islamicThoughtsRepo/discussions" not in page.get_text():
        fail("B8", f"{BOOKS[lang]}: the feedback box is not on the last page")
        continue

    disc_hits = page.search_for("islamicThoughtsRepo/discussions")
    box_rects = []
    if disc_hits:
        disc_rect = disc_hits[0]
        for d in page.get_drawings():
            r = d["rect"]
            if r.width > 200 and r.height > 30 and r.contains(disc_rect):
                box_rects.append(r)
    box_y1 = max((r.y1 for r in box_rects), default=(disc_hits[0].y1 if disc_hits else 0.0))

    page_cx = page.rect.width / 2.0
    lines_info = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            txt = "".join(s["text"] for s in l["spans"]).strip()
            if not txt:
                continue
            max_sz = max(s["size"] for s in l["spans"])
            lines_info.append((pymupdf.Rect(l["bbox"]), max_sz, txt))

    pagenum_rects = [
        r for r, _sz, txt in lines_info
        if re.fullmatch(r"\d+", txt)
        and r.y0 > page.rect.height - 90
        and abs((r.x0 + r.x1) / 2.0 - page_cx) < 40
    ]
    if not pagenum_rects:
        fail("B8", f"{BOOKS[lang]}: could not locate bottom page number on last page")
        continue
    pagenum_rect = pagenum_rects[0]

    if lang == "en":
        hits = page.search_for(NAMES[1])
        if not hits:
            fail("B8", f"{BOOKS[lang]}: the name line is not on the last page")
        else:
            name = hits[0]
            if name.y0 < box_y1 - 2.0:
                fail("B8", f"{BOOKS[lang]}: the name line is not below the feedback box")
            if name.y1 >= pagenum_rect.y0:
                fail("B8", f"{BOOKS[lang]}: the name line ({name.y1:.1f}) runs into the page number ({pagenum_rect.y0:.1f})")
            for w in page.get_text("words"):
                if re.fullmatch(r"\d+", w[4]) and pymupdf.Rect(w[:4]).intersects(name):
                    fail("B8", f"{BOOKS[lang]}: the name line overlaps the page number {w[4]}")
    else:
        # Arabic glyphs extract as custom ligatures/PUA, so verify the centered small-font byline
        # sits strictly below the feedback box rect and strictly above the bottom page number.
        byline_candidates = [
            (r, sz) for r, sz, txt in lines_info
            if not re.fullmatch(r"\d+", txt)
            and 7.0 <= sz <= 11.5
            and abs((r.x0 + r.x1) / 2.0 - page_cx) < 40
            and r.y0 >= box_y1 - 2.0
        ]
        if not byline_candidates:
            fail("B8", f"{BOOKS[lang]}: Arabic byline not found below feedback box on last page")
        else:
            byline_y1 = max(r.y1 for r, _ in byline_candidates)
            if byline_y1 >= pagenum_rect.y0:
                fail(
                    "B8",
                    f"{BOOKS[lang]}: Arabic byline (y1={byline_y1:.1f}) runs into page number (y0={pagenum_rect.y0:.1f})",
                )

allowed_name = {f"{NOTES}/threeNotebookPages.tex", f"{NOTES}/threeNotebookPages_en.tex", "index.html", "en/index.html"}
for p in text_files:
    if p not in allowed_name and any(n in read(p) for n in NAMES):
        fail("B8", f"{p} names the author")

# B9: no attribution requirement
attrib = re.compile(r"\bcredit\b|\battribution\b|name the author|naming the source|name the source|ذكر المصدر|ذكر الكاتب", re.I)
for p in text_files:
    for i, line in enumerate(read(p).splitlines(), 1):
        if attrib.search(line):
            fail("B9", f"{p}:{i}: {line.strip()[:90]}")

# B10: no images except the generated share images
for p in tracked:
    if p.lower().endswith((".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".bmp", ".tif", ".tiff")) and not p.startswith("pdf/share/"):
        fail("B10", f"image in the repo: {p}")

# B11: links (including GitHub Pages absolute URLs like og:image) point to files that exist;
# A5: one ?v= tag across the landing pages
tags = set()
for page in ["index.html", "en/index.html", "README.md"]:
    base = os.path.dirname(page)
    s = read(page)
    if page.endswith(".html"):
        og_m = re.search(r'<meta\s+property="og:image"\s+content="([^"]+)"', s)
        if not og_m or not og_m.group(1).startswith(PAGES_BASE):
            fail("B11", f"{page}: og:image must use an absolute {PAGES_BASE} URL")
    for link in re.findall(r'(?:href|src|content)="([^"]+)"', s) + re.findall(r"\]\(([^)\s]+)\)", s):
        link = link.split("#")[0]
        if not link:
            continue
        if link.startswith(PAGES_BASE):
            rel = link[len(PAGES_BASE) :]
            path, _, query = rel.partition("?")
            if query.startswith("v="):
                tags.add(query)
            if path and not path.endswith("/"):
                target = os.path.normpath(path)
                if not os.path.exists(target):
                    fail("B11", f"{page}: Pages URL points to missing file {link}")
            continue
        if re.match(r"[a-z]+:|//", link):
            continue
        path, _, query = link.partition("?")
        if not re.search(r"\.(pdf|png|css|html)$", path) and not path.endswith("/"):
            continue
        if query.startswith("v="):
            tags.add(query)
        target = os.path.normpath(os.path.join(base, path))
        if not os.path.exists(target):
            fail("B11", f"{page}: link to missing file {link}")
if len(tags) > 1:
    warn("A5", f"landing pages use different version tags: {sorted(tags)}")

# B12: committed source changes come with their rebuilt, committed PDFs
dirty = [l[3:] for l in git("status", "--porcelain").splitlines() if l[3:].startswith(("pdf/", "notes/"))]
for p in dirty:
    fail("B12", f"not committed: {p}")
changed = set(norm(p) for p in git("diff", "--name-only", "origin/main...HEAD").splitlines() if p)
needs = {
    f"{NOTES}/threeNotebookPages.tex": [BOOKS["ar"]],
    f"{NOTES}/threeNotebookPages_en.tex": [BOOKS["en"]],
    f"{NOTES}/onePager.tex": one_pagers,
    f"{NOTES}/familyStories.tex": list(FAMILY.values()),
    f"{NOTES}/illustrations.tex": list(BOOKS.values()) + list(FAMILY.values()) + one_pagers,
    HUJURAT: HUJURAT_PDFS,
}
for src, outs in needs.items():
    if src in changed:
        missing = [o for o in outs if o not in changed]
        if missing:
            fail("B12", f"{src} changed but these PDFs were not rebuilt in this branch: {', '.join(missing)}")

# TEX-POLYGLOSSIA: polyglossia must stay the LAST \usepackage in every document .tex file,
# and English files must set \ENtrue before \input{illustrations}.
for p in tex_files:
    cleaned = strip_tex_comments(read(p))
    if r"\documentclass" not in cleaned:
        continue
    pkgs = re.findall(r"\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}", cleaned)
    if "polyglossia" not in pkgs:
        fail("TEX", f"{p}: does not load polyglossia")
        continue
    first_poly = pkgs.index("polyglossia")
    after_poly = [pkg.strip() for pkg in pkgs[first_poly + 1 :] if pkg.strip() != "polyglossia"]
    if after_poly:
        fail("TEX", f"{p}: packages loaded after polyglossia (breaks RTL bidi): {', '.join(after_poly)}")
    if r"\input{illustrations}" in cleaned:
        en_flag = re.search(r"\\ENtrue|\\csname\s+ENtrue\\endcsname", cleaned)
        if p.endswith("_en.tex") and not en_flag:
            fail("TEX", f"{p}: English file loads illustrations without setting \\ENtrue")
        elif en_flag:
            # Verify an \input{illustrations} appears after the EN flag
            after_en = cleaned[en_flag.end() :]
            if r"\input{illustrations}" not in after_en:
                fail("TEX", f"{p}: \\ENtrue must appear before \\input{{illustrations}}")

# B1-UTHMANI: no Imla'i sukun before non-izhar letters, and mandatory shaddah on idgham kamil
# (nun sakinah/tanwin -> ن/م/ل/ر, mim sakinah -> م, ba sakinah -> ب) inside \Q{...} or \QB{...}
for p in tex_files:
    cleaned = strip_tex_comments(read(p))
    for line_no, macro, payload in extract_macro_args(cleaned, ("Q", "QB")):
        body = mask_izhar_mutlaq(payload)
        for m in re.finditer(r"ن\u0652\s*([ء-ي])", body):
            if m.group(1) not in IZHAR_LETTERS:
                fail("B1", f"{p}:{line_no}: Imla'i nun-sukun before '{m.group(1)}' in \\{macro}: {m.group(0)!r}")
        for m in re.finditer(r"م\u0652\s*([مب])", body):
            fail("B1", f"{p}:{line_no}: Imla'i mim-sukun before '{m.group(1)}' in \\{macro}: {m.group(0)!r}")
        for m in re.finditer(r"ب\u0652\s*ب", body):
            fail("B1", f"{p}:{line_no}: Imla'i ba-sukun before 'ب' in \\{macro}: {m.group(0)!r}")
        for m in re.finditer(r"(?:[\u064b\u064c\u064d][اى]?|(?<=[ء-ي\u064b-\u0652])ن)\s+([نملر])([\u064b-\u0652]*)", body):
            if "\u0651" not in m.group(2):
                fail("B1", f"{p}:{line_no}: missing idgham-kamil shaddah on '{m.group(1)}' in \\{macro}: {m.group(0)!r}")
        for m in re.finditer(r"(?<=[ء-ي\u064b-\u0652])م\s+(م)([\u064b-\u0652]*)", body):
            if "\u0651" not in m.group(2):
                fail("B1", f"{p}:{line_no}: missing idgham-shafawi shaddah on 'م' in \\{macro}: {m.group(0)!r}")
        for m in re.finditer(r"(?<=[ء-ي\u064b-\u0652])ب\s+(ب)([\u064b-\u0652]*)", body):
            if "\u0651" not in m.group(2):
                fail("B1", f"{p}:{line_no}: missing idgham-mutamathilayn shaddah on 'ب' in \\{macro}: {m.group(0)!r}")

# BIB-PARITY: every \bibitem is cited and every \cite key exists in both full books
for book_tex in [f"{NOTES}/threeNotebookPages.tex", f"{NOTES}/threeNotebookPages_en.tex"]:
    cleaned = strip_tex_comments(read(book_tex))
    bibs = re.findall(r"\\bibitem\{([^}]+)\}", cleaned)
    bib_set = set(bibs)
    cites = set()
    for m in re.findall(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}", cleaned):
        for k in m.split(","):
            if k.strip():
                cites.add(k.strip())
    for unused in [b for b in bibs if b not in cites]:
        fail("BIB", f"{book_tex}: uncited \\bibitem{{{unused}}}")
    for undef in sorted(cites - bib_set):
        fail("BIB", f"{book_tex}: undefined \\cite{{{undef}}}")

# DECOUPLE: zero AReCoS LLC branding, unrelated engineering repo names, or AI-disclosure text
# across all tracked text files and all compiled PDFs
for p in tracked:
    if p == "check.py" or not p.endswith((".tex", ".html", ".md", ".css", ".ps1", ".py")):
        continue
    content = read(p)
    for pat in FORBIDDEN_DECOUPLE_PATTERNS:
        m = pat.search(content)
        if m:
            fail("DECOUPLE", f"{p}: forbidden external/AI-disclosure token matched: {m.group(0)!r}")

for p in all_pdf_paths:
    if not os.path.exists(p):
        continue
    with pymupdf.open(p) as d:
        blob = " ".join(str(v) for v in (d.metadata or {}).values()) + "\n"
        blob += "\n".join(pg.get_text() for pg in d)
        for pat in FORBIDDEN_DECOUPLE_PATTERNS:
            m = pat.search(blob)
            if m:
                fail("DECOUPLE", f"{p}: forbidden external/AI-disclosure token in PDF: {m.group(0)!r}")

# A1: one-pager titles appear on the landing pages and in README.md
if len(heads) < 4:
    warn("A1", f"found {len(heads)} \\topichead titles in onePager.tex, expected at least 4")
for n, ar, en in heads:
    for page, title in [("index.html", ar), ("en/index.html", en), ("README.md", ar), ("README.md", en)]:
        if title not in read(page):
            warn("A1", f"title of reflection {n} «{title}» is not in {page}")

for w in warns:
    print("advisory", w)
for f in fails:
    print("BLOCKING", f)
print("FAILED" if fails else "OK")
sys.exit(1 if fails else 0)
