# Review checklist

A simple version of the agentic review for this repo. Every pull request gets:

1. `python check.py`: the automatic checks. It must print `OK`.
2. **One reviewer** (a fresh Claude agent that has not seen the change being written) reads the
   diff and the changed pages against the list below, then reports each finding as
   **B** (blocking) or **A** (advisory).
3. Fix every B finding, push, and run `check.py` again. A findings are fixed or listed in the PR.
4. Merge straight away (`gh pr merge --merge`), then delete the branch. The owner does not need to
   approve each PR.

The reviewer checks only what the change touches. Each item says who checks it: **auto**
(`check.py`) or **reviewer**.

## B: blocking

| Id | Check | Who |
|---|---|---|
| B1 | Every Qur'an quotation is word for word the Hafs text, with the right sura name and verse numbers. | reviewer |
| B2 | Every hadith has its source and number (Bukhari, Muslim, al-Adab al-Mufrad: ʿAbd al-Baqi numbering; Musnad Ahmad: al-Risalah). No weak narration is presented as a hadith. | reviewer |
| B3 | Arabic and English say the same thing: any change to one book, one-pager, brief box or landing page is made in the other language too. | reviewer |
| B4 | No faces on people in drawings; prophets and Maryam are never drawn, only named in circles. | reviewer |
| B5 | Personal reflections are marked as reflections, not rulings ("not a fatwa"); an argument with a known objection states it. | reviewer |
| B6 | Numbers come with their assumptions and a range, and say they differ by country and currency. | reviewer |
| B7 | Each one-pager is exactly one page; both books open with all their pages. | auto |
| B8 | The author's name appears only as the small line at the end of each book and the landing-page footer; that line shares the last page with the feedback box and does not run into the page number. | auto |
| B9 | No attribution requirement anywhere: no "credit", "name the author/source" or the Arabic equivalents. | auto |
| B10 | No photos of the original notebook pages, and no other images, in the repo. | auto |
| B11 | Every PDF and image link on the landing pages and in README.md points to a file that exists. | auto |
| B12 | Rebuilt PDFs are committed with the source change (no source change without its PDFs). | auto |

## A: advisory

| Id | Check | Who |
|---|---|---|
| A1 | Chapter, one-pager, landing-card and README titles match. | auto + reviewer |
| A2 | Arabic numbers with decimals and URLs are wrapped in `\textenglish{}` and read the right way round. | reviewer |
| A3 | Pages look right: no text off the page, no overlapping labels, no big blank gaps after a change. | reviewer |
| A4 | Plain wording; the notebook origin is mentioned only once, in the introduction. | reviewer |
| A5 | Landing-page links carry the same `?v=` tag, bumped when PDFs change. | auto |

## Asking the reviewer

Give the reviewer this file, the PR diff (`gh pr diff <N>`), and PNGs of the changed pages
(PyMuPDF, as in `build.ps1`). Ask it to go through every row that applies, say which it checked,
and give each finding as `Id · file:line or page · what is wrong · how to fix`.
