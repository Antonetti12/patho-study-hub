# Weekly quiz reviews — generator

Re-run from this folder:

1. `python3 collect.py`  — gathers guide questions (Gould test bank + guide extras, with rationales) from /workspace/gould_guides and the site's practice-test questions from data/quizzes + data/suggested_answers.json into all_items.json
2. `python3 pools.py`    — assigns each site question to a chapter (site_chapters.txt), drops unscored / rationale-less questions, removes duplicates, writes pool.json
3. `python3 build_quiz_reviews.py` — writes quiz-reviews/*.html, css/quiz-reviews.css, js/quiz-reviews.js and adds the links on the home page and the Practice Tests page (idempotent)

Each quiz review = 15 random questions drawn in the browser from the embedded pool, spread across the covered week's chapters.
