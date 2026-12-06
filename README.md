# Film Theory

Daily lessons, quizzes and a glossary from a 52-week film theory reading program, in **Turkish only**.
(Until December 2026 the site also had English translations; they were dropped to cut cost. They are in
the git history if ever needed.)

**Site:** https://sguven.github.io/film-teorisi/ (old `?lang=en` links just open the Turkish page)

A daily scheduled task (Claude) writes each lesson once as HTML following the "Lesson HTML" convention
below, emails it and saves a copy to the project files. A weekly sync task turns those HTML files into
`content/*.json` with `scripts/lesson_from_html.py` (no retyping), and `scripts/build.py` regenerates the site. Pages are plain HTML; GitHub Pages publishes from the
root of the `main` branch.

## Layout

| Path | What it is |
|---|---|
| `content/YYYY-MM-DD-hafta-XX-gun-Y.json` | Source content for each lesson (`hafta` = week, `gun` = day) |
| `data/program.json` | Phase and week titles for the 52-week program |
| `pdf/` | PDF versions of the lessons |
| `scripts/lesson_from_html.py` | Converts a lesson HTML file (convention below) into `content/*.json` |
| `scripts/build.py` | Builds the site (Python standard library only); the Contact section links are in `CONTACT_LINKS` |
| `assets/` | Styles and a little JS (quizzes, glossary search) |
| `index.html`, `dersler.html`, `program.html`, `sozluk.html`, `filmler.html`, `feed.xml`, `ders/` | Generated pages – don't edit by hand, `build.py` overwrites them (`arsiv.html` redirects to `dersler.html`) |

Generated page names are Turkish because they are part of the site's public URLs:
`dersler` = all lessons, `sozluk` = glossary, `filmler` = films, `ders/` = individual lessons.

## Lesson file format

File name: `content/<date>-hafta-<XX>-gun-<Y>.json` (for a review day: `...-hafta-01-tekrar.json`).
Field names are Turkish because the build script and the scheduled task use them; the English
meaning is in the comments below.

```jsonc
{
  "hafta": 3,                     // week
  "gun": 2,                       // day of the week, 1–7, or "tekrar" (review)
  "tarih": "2026-10-20",          // date
  "tur": "ders",                  // type: ders (lesson, days 1–5), tekrar (review), film (day 6), sinav (quiz, day 7)
  "baslik": "Topic title",
  "okuma": "Reading and chapter (optional)",
  "film": "Film of the week (optional)",
  "pdf": "film-teorisi-hafta-03-gun-2.pdf",
  "tek_cumle": "Today's one sentence",
  "bolumler": [{"baslik": "Lecture", "html": "<p>...</p>"}],      // sections
  "sorular": ["Question 1", "Question 2", "Question 3"],          // questions
  "soru_baslik": "Today's questions",                             // heading for the questions
  "ipuclari": ["Optional; shown in a collapsed box"],             // hints
  "gozlem": "Observation exercise",
  "quiz": [{"soru": "...", "secenekler": ["A", "B", "C", "D"], "dogru": 1, "aciklama": "..."}],
  "analiz": "<p>Analysis task (quiz day)</p>",
  "terimler": [{"tr": "Derin odak", "en": "deep focus", "orijinal": "optional", "tanim": "One sentence"}],
  "filmler": [{"ad": "Citizen Kane", "yil": 1941, "yonetmen": "Orson Welles", "not": "optional"}],
  "yarin": "Tomorrow's topic"
}
```

- `quiz[].dogru` is the index of the correct option and **starts at 0**.
- No homework from 2026-12-07 (`NO_HOMEWORK_FROM` in `build.py`): lessons don't assign essays, analyses or
  projects; practice is quiz-only (multiple choice, true/false, fill-in-the-blank, matching, scene analysis,
  who-said-it), all as option questions. From that date `gozlem` is shown as "İzlerken dikkat et";
  older pages render exactly as before.
- `html`, `sorular`, `gozlem`, `tek_cumle` and `yarin` accept simple HTML (`<p> <b> <i> <ul> <ol> <li> <h3>`).
- Fields that aren't defined are skipped. Terms and films are collected automatically into the
  glossary and film pages.

## Lesson HTML (input for `lesson_from_html.py`)

The daily task writes the lesson once as HTML and marks the parts with `data-k` attributes; inline styles
and other attributes are ignored by the converter, so the same file can be the email body.

```html
<article data-hafta="10" data-gun="1" data-tarih="2027-01-04" data-tur="ders">   <!-- tur: ders|film|sinav|tekrar -->
  <h2 data-k="baslik">Hafta 10 · Gün 1: Konu</h2>          <!-- "Hafta X · Gün Y: " is stripped -->
  <p data-k="okuma">Yazar, “Metin” (yıl)</p>               <!-- optional -->
  <p data-k="film">Haftanın filmi</p>                       <!-- optional -->
  <p data-k="tek_cumle">Bugünün tek cümlesi</p>
  <section data-k="bolum"><h3>Anlatım</h3><p>…</p></section>   <!-- one or more; h3 = section title -->
  <section data-k="quiz"><h3>Test</h3><ol>                   <!-- quiz day; every question type uses options -->
    <li><p>[Doğru/Yanlış] Soru?</p><ol type="A"><li>Doğru</li><li>Yanlış</li></ol></li>   <!-- 2–4 options -->
    <li><p>[Eşleştirme] 1… 2… 3…<br>a… b… c…</p><ol type="A"><li>1-a, 2-c, 3-b</li><li>…</li><li>…</li><li>…</li></ol></li></ol></section>
  <section data-k="sorular"><h3>Bugünün 3 sorusu</h3><ol><li>…</li></ol></section>
  <section data-k="ipuclari"><h3>Cevap ipuçları</h3><ol><li>…</li></ol></section>   <!-- short answers to sorular -->
  <section data-k="gozlem"><h3>İzlerken dikkat et</h3><p>…</p></section>   <!-- one sentence, not a task -->
  <!-- data-k="analiz" is legacy: no homework since Dec 2026 (older lessons keep it) -->
  <section data-k="terimler"><h3>Bugünün terimleri</h3><table>
    <tr><th>Türkçe</th><th>English</th><th>Tanım</th></tr>
    <tr><td data-orijinal="politique des auteurs">Yazar politikası</td><td><i>auteur policy</i></td><td>…</td></tr>
  </table></section>
  <section data-k="filmler"><h3>Filmler</h3><ul>
    <li data-ad="Bronenosets Potyomkin" data-yil="1925" data-yonetmen="Sergei Eisenstein" data-not="Potemkin Zırhlısı">…</li>
  </ul></section>
  <section data-k="yarin"><h3>Yarın</h3><p>…</p></section>
  <section data-k="cevaplar"><h3>Cevap anahtarı</h3><ol>      <!-- one line per quiz question, same order -->
    <li data-dogru="B">1-B. Kısa açıklama</li></ol></section>
</article>
```

`python3 scripts/lesson_from_html.py <file.html> --write` saves `content/<tarih>-hafta-XX-gun-Y.json`
(skips if that week/day already exists) and exits with an error if a required part is missing.

## Publishing (conflict-free)

```bash
git add -A && git commit -m "Hafta X · Gün Y: topic"
git fetch origin main && git -c merge.ours.driver=true rebase origin/main
python3 scripts/build.py && git add -A && (git diff --cached --quiet || git commit -m "Rebuild site")
git push origin main
```

`.gitattributes` resolves conflicts in generated files automatically; `build.py` regenerates them
from the content.

## Home page

The home page always shows the latest lesson itself. All other lessons are on the "all lessons"
page, newest week first.

## Building locally

```bash
python3 scripts/build.py
```

The books and articles used as sources are not stored in this repo; the lessons explain the ideas
in their own words.
