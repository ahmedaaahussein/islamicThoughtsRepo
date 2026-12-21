"""Automatic checks for REVIEW.md (rows marked "auto"). Run after build.ps1: python check.py

Prints each failure with its REVIEW.md id, then OK or FAILED. Exit code 1 on any B failure.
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
HUJURAT_PDFS = ["pdf/onePagers/4_surahAlHujurat_ar.pdf", "pdf/onePagers/4_surahAlHujurat_en.pdf"]
BOOKS = {"ar": "pdf/islamicThoughts_ar.pdf", "en": "pdf/islamicThoughts_en.pdf"}
FAMILY = {"ar": "pdf/familyStories_ar.pdf", "en": "pdf/familyStories_en.pdf"}
NAMES = ["أحمد حسين", "Ahmed Hussein"]
SELF = {"REVIEW.md", "CLAUDE.md", "check.py"}

fails, warns = [], []


def fail(rid, msg):
    fails.append(f"{rid}: {msg}")


def warn(rid, msg):
    warns.append(f"{rid}: {msg}")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed: {r.stderr.strip()} (run git fetch first?)")
    return r.stdout


tracked = [p for p in git("ls-files").splitlines() if p]
text_files = [p for p in tracked if p.endswith((".tex", ".html", ".md", ".css", ".ps1")) and p not in SELF]

# B7: one-pagers are one page; both books exist and open
one_pagers = sorted(glob.glob("pdf/onePagers/*.pdf"))
if len(one_pagers) != 10:
    fail("B7", f"expected 10 one-pagers, found {len(one_pagers)}")
for p in one_pagers:
    n = pymupdf.open(p).page_count
    if n != 1:
        fail("B7", f"{p} has {n} pages")
docs = {}
for lang, p in BOOKS.items():
    try:
        docs[lang] = pymupdf.open(p)
        if docs[lang].page_count < 10:
            fail("B7", f"{p} has only {docs[lang].page_count} pages")
    except Exception as e:  # missing or unreadable
        fail("B7", f"{p} does not open: {e}")
for lang, p in FAMILY.items():
    try:
        n = pymupdf.open(p).page_count
        if n < 4:
            fail("B7", f"{p} has only {n} pages")
    except Exception as e:
        fail("B7", f"{p} does not open: {e}")

# B8: the name line shares the last page with the feedback box, inside the text area
# (Arabic glyphs do not extract as text, so the Arabic test uses the box's discussions link.)
for lang, doc in docs.items():
    page = doc[-1]
    if "islamicThoughtsRepo/discussions" not in page.get_text():
        fail("B8", f"{BOOKS[lang]}: the feedback box is not on the last page")
    if lang == "en":
        hits = page.search_for(NAMES[1])
        if not hits:
            fail("B8", f"{BOOKS[lang]}: the name line is not on the last page")
        else:
            name = hits[0]
            for b in page.get_text("words"):
                if re.fullmatch(r"\d+", b[4]) and pymupdf.Rect(b[:4]).intersects(name):
                    fail("B8", f"{BOOKS[lang]}: the name line overlaps the page number {b[4]}")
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

# B11: links point to files that exist; A5: one ?v= tag across the landing pages
tags = set()
for page in ["index.html", "en/index.html", "README.md"]:
    base = os.path.dirname(page)
    s = read(page)
    for link in re.findall(r'(?:href|src|content)="([^"]+)"', s) + re.findall(r"\]\(([^)\s]+)\)", s):
        link = link.split("#")[0]
        if not link or re.match(r"[a-z]+:|//", link):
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
changed = set(p for p in git("diff", "--name-only", "origin/main...HEAD").splitlines() if p)
book_one_pagers = [p for p in one_pagers if p.replace("\\", "/") not in HUJURAT_PDFS]
needs = {
    f"{NOTES}/threeNotebookPages.tex": [BOOKS["ar"]],
    f"{NOTES}/threeNotebookPages_en.tex": [BOOKS["en"]],
    f"{NOTES}/onePager.tex": book_one_pagers,
    f"{NOTES}/familyStories.tex": list(FAMILY.values()),
    f"{NOTES}/illustrations.tex": list(BOOKS.values()) + list(FAMILY.values()) + book_one_pagers,
    HUJURAT: HUJURAT_PDFS,
}
for src, outs in needs.items():
    if src in changed:
        missing = [o for o in outs if o.replace("\\", "/") not in changed]
        if missing:
            fail("B12", f"{src} changed but these PDFs were not rebuilt in this branch: {', '.join(missing)}")

# A1: one-pager titles appear on the landing pages and in README.md
heads = re.findall(r"\\topichead\{(\d)\}\{\\lbl\{([^}]*)\}\{([^}]*)\}\}", read(f"{NOTES}/onePager.tex"))
if len(heads) != 4:
    warn("A1", f"found {len(heads)} \\topichead titles in onePager.tex, expected 4; titles not compared")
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
