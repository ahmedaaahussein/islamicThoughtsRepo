"""Automatic checks for REVIEW.md (rows marked "auto"). Run after build.ps1: python check.py

Prints each failure with its REVIEW.md id, then OK or FAILED. Exit code 1 on any B failure.
Needs PyMuPDF (pip install pymupdf).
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
BOOKS = ["pdf/islamicThoughts_ar.pdf", "pdf/islamicThoughts_en.pdf"]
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
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8").stdout


tracked = [p for p in git("ls-files").splitlines() if p]
text_files = [p for p in tracked if p.endswith((".tex", ".html", ".md", ".css", ".ps1")) and p not in SELF]

# B7: one-pagers are one page; books exist and open
one_pagers = sorted(glob.glob("pdf/onePagers/*.pdf"))
if len(one_pagers) != 6:
    fail("B7", f"expected 6 one-pagers, found {len(one_pagers)}")
for p in one_pagers:
    n = pymupdf.open(p).page_count
    if n != 1:
        fail("B7", f"{p} has {n} pages")
for p in BOOKS:
    if not os.path.exists(p):
        fail("B7", f"{p} is missing")

# B8: the name line ends each book and is not alone on its page; the name appears nowhere else
for p in BOOKS:
    if not os.path.exists(p):
        continue
    # Arabic glyphs do not extract as text, so the test is: the feedback box (its discussions
    # link) is on the last page, and the last page holds more than a running head and one line.
    last = pymupdf.open(p)[-1].get_text()
    if "islamicThoughtsRepo/discussions" not in last or len(re.sub(r"\s+", "", last)) < 200:
        fail("B8", f"{p}: the name line is not on the same page as the feedback box")
    if p.endswith("_en.pdf") and NAMES[1] not in last:
        fail("B8", f"{p}: the name line is not on the last page")
allowed_name = {f"{NOTES}/threeNotebookPages.tex", f"{NOTES}/threeNotebookPages_en.tex", "index.html", "en/index.html"}
for p in text_files:
    if p not in allowed_name and any(n in read(p) for n in NAMES):
        fail("B8", f"{p} names the author")

# B9: no attribution requirement
attrib = re.compile(r"credit|attribution|name the author|naming the source|name the source|ذكر المصدر|ذكر الكاتب|نسبته إلى", re.I)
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
    links = re.findall(r'(?:href|src|content)="([^"#]+)"', s) + re.findall(r"\]\(([^)#\s]+)\)", s)
    for link in links:
        if re.match(r"[a-z]+:|//", link) or not re.search(r"\.(pdf|png|css|html)(\?|$)", link):
            continue
        path, _, query = link.partition("?")
        if query.startswith("v="):
            tags.add(query)
        target = os.path.normpath(os.path.join(base, path))
        if not os.path.exists(target):
            fail("B11", f"{page}: link to missing file {link}")
if len(tags) > 1:
    warn("A5", f"landing pages use different version tags: {sorted(tags)}")

# B12: a source change comes with its rebuilt PDFs (compared with origin/main)
changed = [p for p in git("diff", "--name-only", "origin/main...HEAD").splitlines() if p]
changed += [p for p in git("diff", "--name-only").splitlines() if p]
src = [p for p in changed if p.startswith(NOTES) and p.endswith(".tex")]
if src and not any(p.startswith("pdf/") and p.endswith(".pdf") for p in changed):
    fail("B12", f"sources changed without rebuilt PDFs: {', '.join(sorted(set(src)))}")
for t in glob.glob(f"{NOTES}/*.tex"):
    for p in BOOKS + one_pagers:
        if os.path.exists(p) and os.path.getmtime(p) < os.path.getmtime(t):
            fail("B12", f"{p} is older than {t}: run build.ps1")
            break

# A1: one-pager titles appear on the landing pages and in README.md
onepager = read(f"{NOTES}/onePager.tex")
for n, ar, en in re.findall(r"\\topichead\{(\d)\}\{\\lbl\{([^}]*)\}\{([^}]*)\}\}", onepager):
    for page, title in [("index.html", ar), ("en/index.html", en), ("README.md", ar), ("README.md", en)]:
        if title not in read(page):
            warn("A1", f"title of reflection {n} «{title}» is not in {page}")

for w in warns:
    print("advisory", w)
for f in fails:
    print("BLOCKING", f)
print("FAILED" if fails else "OK")
sys.exit(1 if fails else 0)
