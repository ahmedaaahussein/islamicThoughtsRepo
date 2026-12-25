# islamicThoughtsRepo: how changes land

Personal, public repo (CC0). The site is GitHub Pages from `main`; the PDFs are built locally.

## Every change, in this order

1. Branch from `main`; one change per branch.
2. Edit the sources in `notes/2026-11_threeNotebookPages/` or standalone guides such as
   `notes/2026-12_surahAlHujurat/surahAlHujurat.tex` (built into `pdf/guides/`), and, if needed,
   `index.html`, `en/index.html` and `README.md`. Make every change in both Arabic and English.
3. Build: `.\build.ps1`. If the PDFs changed, bump the `?v=` tag on the landing-page links.
4. Check: `python check.py`. It must print `OK`.
5. Open a PR.
6. Review: start **one** fresh reviewer agent with `REVIEW.md`, the PR diff and PNGs of the
   changed pages (see "Asking the reviewer" there). Fix every B finding, rebuild, run
   `check.py` again, and push. List any A findings left unfixed in the PR body.
7. Merge straight away with `gh pr merge <N> --merge`. Don't wait for the owner (his standing
   instruction, 2026-11-29). Then delete the branch, locally and on GitHub.
8. Wait for the Pages build and confirm the live site shows the change.

## Standing rules

- No credit or attribution wording anywhere; the author's name only as the small line at the end
  of each book and the landing-page footer.
- The notebook origin is mentioned once, in the introduction. Never commit photos of the
  notebook pages.
- People in drawings are faceless; prophets and Maryam are never drawn.
- Reflections are marked as reflections, not rulings; numbers come with ranges and a note that
  they differ by country and currency.
- Build notes (polyglossia last, `\textenglish{}` for Arabic decimals and URLs, one-pager fit)
  are in README.md under "For the maintainer".
- On this PC, bash heredocs mangle backslashes: patch `.tex` files with the Edit tool or a Python
  script written with the Write tool.
