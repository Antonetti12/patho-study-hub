# Credited images (Wikimedia Commons, open licenses only)

Everything lives in `data/image_credits.json`:
`images` (id -> title, author, license, license_url, source_url, modifications, file), `maps` (concept-map slug -> image id),
`guides` (chapter -> [{id, section}]), `questions` (rationale images for the quiz reviews and practice tests).

Pipeline (run from this folder; Wikimedia calls are single-threaded with backoff):
1. `queries.tsv` / `wp_all.tsv` (slug -> search query / English-Wikipedia article title).
2. `search.py`, `wikipedia.py` -> `candidates.json` (only CC0, public domain, CC BY, CC BY-SA candidates are kept; NC/ND/fair-use/unknown dropped).
3. `select_imgs.py` (+ `overrides.json`, hand review) -> `selection.json`.
4. `build_images.py` downloads, resizes to <=800px, JPEG <=150KB into `images/` and fills `maps` + `images` in the credits JSON.
5. `question_images.py` picks the few quiz/practice questions that get a rationale image.
6. `apply_site_assets.py` writes the Image Credits page (`credits/`), the footer link (js/common.js), figure CSS, and practice-test JSON.
7. Rebuild consumers: `/workspace/concept_maps/build_concept_maps.py`, `tools/quiz-reviews/build_quiz_reviews.py`,
   and `/workspace/gould_guides/build.py --all` then `publish_site.py` (guides; does not touch the offline zips).
`figure.py` is the shared caption/figure helper. Images flagged `sensitive` sit behind a "Show clinical image" toggle on the web and are left out of the PDFs.
