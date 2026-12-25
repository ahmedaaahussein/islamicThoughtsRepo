# خواطر إسلامية · Islamic Reflections

<div dir="rtl">

أربع خواطر قصيرة في القرآن والسنة، لكلٍّ منها صفحة واحدة مختصرة، وكتاب كامل فيه النصوص والشرح والرسوم والمصادر.

</div>

Four short reflections on the Qur'an and Sunnah. Each has a one-page summary, and there is a full book with the texts, explanation, illustrations and sources, in Arabic and English.

| | الخاطرة · Reflection | صفحة واحدة · One page | الكتاب الكامل · Full book |
|---|---|---|---|
| 1 | **ثلاثية الكسب** · The Threefold Use of Wealth<br><sub>أخبر القرآنُ قارونَ كيف يستعمل ماله، ويُرينا حديثٌ نبويّ مزارعاً يفعل ذلك أثلاثاً · The Qur'an told Qarun how to use wealth (Al-Qasas 28:77); a hadith shows a farmer doing it in thirds (Muslim 2984)</sub> | [عربي](pdf/onePagers/1_threefoldWealth_ar.pdf) · [English](pdf/onePagers/1_threefoldWealth_en.pdf) | Chapter 1 |
| 2 | **غرس الفسيلة** · Planting the Seedling<br><sub>ماذا لو لم تقم الساعة في حياتي؟ · What if the Hour doesn't come in my lifetime? Death as each person's "minor Qiyamah"</sub> | [عربي](pdf/onePagers/2_plantingTheSeedling_ar.pdf) · [English](pdf/onePagers/2_plantingTheSeedling_en.pdf) | Chapter 2 |
| 3 | **ماذا لو لم يُخلق عيسى؟** · What If Jesus (ʿĪsā) Had Not Been Created?<br><sub>لماذا خلقه الله من غير أب · Why Allah created him without a father: a birth without a father doesn't make him God (Adam had neither parent), and it is the last of the four ways Allah creates people</sub> | [عربي](pdf/onePagers/3_creationOfIsa_ar.pdf) · [English](pdf/onePagers/3_creationOfIsa_en.pdf) | Chapter 3 |
| 4 | **لماذا سُمّيت سورة النمل؟** · Why Was Surat Al-Naml Named After the Ant?<br><sub>مِن جيش سليمان وعرش سبأ إلى نملةٍ صغيرة تُتقن عملها · Amid Sulayman's armies, the hoopoe, the ʿIfrīt, and a throne brought in the blink of an eye, Allah named the surah after the ant — echoing "the most consistent deeds, even if small" (Bukhari 6465; Muslim 782, 783)</sub> | [عربي](pdf/onePagers/4_whySuratAlNaml_ar.pdf) · [English](pdf/onePagers/4_whySuratAlNaml_en.pdf) | Chapter 4 |

**Simple story booklet (kids & families):** [الكتيّب المبسّط بالعربية](pdf/familyStories_ar.pdf) · [Simple booklet in English](pdf/familyStories_en.pdf)

**Full books (adults & further study):** [الكتاب كاملاً بالعربية](pdf/islamicThoughts_ar.pdf) · [Full book in English](pdf/islamicThoughts_en.pdf)

---

## For the maintainer

### Layout

| Path | What |
|---|---|
| `index.html`, `en/index.html`, `assets/site.css` | Landing pages (Arabic, English) for GitHub Pages; served from the repo root once Pages is turned on |
| `pdf/` | The finished PDFs and share images (`pdf/onePagers/` for numbered reflections, `pdf/guides/` for standalone topic/surah guides, `pdf/share/` for share PNGs — all built by `build.ps1`) |
| `notes/2026-11_threeNotebookPages/threeNotebookPages.tex` | Arabic full book |
| `notes/2026-11_threeNotebookPages/threeNotebookPages_en.tex` | English full book |
| `notes/2026-11_threeNotebookPages/onePager.tex` | One-page summaries (one source, built per topic and language) |
| `notes/2026-11_threeNotebookPages/familyStories.tex` | Simple illustrated story booklet for kids, families, and all ages (bilingual) |
| `notes/2026-11_threeNotebookPages/illustrations.tex` | Shared TikZ drawings and "idea in brief" boxes, bilingual |
| `notes/2026-12_surahAlHujurat/surahAlHujurat.tex` | Standalone one-page Surah Al-Hujurat moral-verses guide (49:6, 9–13), bilingual; built into `pdf/guides/` |
| `REVIEW.md`, `check.py` | The review each PR gets: a checklist, and the automatic checks (`python check.py` after building) |
| `CLAUDE.md` | How a change lands: branch, build, check, PR, one reviewer, merge |

### Building

Needs XeLaTeX (MiKTeX or TeX Live) with the Amiri, Amiri Quran and TeX Gyre Pagella fonts.

```powershell
.\build.ps1
```

Notes:
- `polyglossia` (which loads `bidi`) must stay the **last** package in each preamble, or RTL text is pushed off the page.
- English files set `\ENtrue` before `\input{illustrations}`: labels switch to English and story scenes are mirrored to read left to right.
- People in the drawings are faceless; prophets and Maryam are never drawn, only named in circles.
- English renderings of verses and hadiths are our own wording of the meaning, not a published translation.

### Conventions

- Qur'an: Hafs 'an 'Asim, Madinah Mushaf verse numbering.
- Hadith numbers: Muhammad Fu'ad 'Abd al-Baqi numbering for Bukhari, Muslim and al-Adab al-Mufrad; al-Risalah edition for Musnad Ahmad.

### Worth double-checking against printed editions

- The seedling hadith as quoted is Musnad Ahmad 12981 (al-Risalah; 12902 is a shorter wording); checked online, worth confirming in print.
- Al-Albani, al-Sahihah no. 9, and al-Nawawi's chapter heading for Muslim 2984: not opened online.
- Views attributed to al-Tabari and al-Qurtubi on *qard hasan*, and the publication details in the references.
- All Qur'an quotations were checked word for word against the Tanzil text.
