#!/usr/bin/env python3
"""Choose a few questions whose rationale feedback gets a related, credited image (sparse by design).
Writes data/image_credits.json['questions'] = {'pool': {ref: image_id}, 'practice': {quiz_id: {index: image_id}}}.
Images appear only in the post-Submit feedback, never beside the question. NOT/EXCEPT stems are skipped."""
import json, re
from pathlib import Path
SITE = Path(__file__).resolve().parents[2]
D = SITE / "data" / "image_credits.json"
RULES = [  # (prompt regex, map-slug whose image to use)
 ("Reed-Sternberg", "ch11-hodgkin-lymphoma"), ("butterfly", "ch07-systemic-lupus-erythematosus-sle"),
 ("signs and symptoms of epiglottitis", "ch13-epiglottitis-haemophilus-influenzae-type-b"), ("berry aneurysm", "ch14-cerebral-berry-aneurysm"),
 ("ventricular septal defect", "ch12-ventricular-septal-defect-vsd"), ("tetralogy of Fallot", "ch12-tetralogy-of-fallot"),
 ("hiatal hernia", "ch17-hiatal-hernia-sliding-rolling"), ("pyloric stenosis", "ch17-pyloric-stenosis-congenital-acquired"),
 ("cleft palate", "ch17-cleft-lip-cleft-palate"), ("myelomeningocele", "ch14-spina-bifida-occulta-meningocele-myelomeningocel"),
 ("communicating hydrocephalus", "ch14-hydrocephalus-communicating-noncommunicating"), ("tension pneumothorax", "ch13-pneumothorax-simple-open-tension"),
 ("referred pain", "ch04-referred-pain"), ("glaucoma", "ch15-chronic-open-angle-wide-angle-glaucoma"),
 ("urolithiasis|presence of kidney stones", "ch18-urolithiasis-kidney-stones-calculi"), ("benign prostatic", "ch19-benign-prostatic-hyperplasia-bph"),
 ("endometriosis", "ch19-endometriosis"), ("gallstone|cholelithiasis", "ch17-cholelithiasis-choledocholithiasis-cholangitis"),
 ("multiple sclerosis", "ch14-multiple-sclerosis-ms"), ("diabetes insipidus|deficit of antidiuretic", "ch16-diabetes-insipidus-di"),
 ("sickle cell", "ch10-sickle-cell-anemia-sickle-cell-trait"), ("Down syndrome", "ch21-down-syndrome-trisomy-21"),
 ("tetany", "ch02-hypocalcemia-4-meq-l-8-5-mg-dl"), ("hypokalemia and hyperkalemia", "ch02-hyperkalemia-5-0-meq-l"),
 ("AV node", "ch12-cardiac-dysrhythmias-conduction-blocks"), ("cause edema", "ch02-edema-excess-interstitial-fluid"),
 ("full-thickness", "ch05-full-thickness-burns-3rd-4th"), ("osteoporosis", "ch09-osteoporosis"),
 ("asthma", "ch13-asthma-status-asthmaticus"), ("iron.deficiency anemia", "ch10-iron-deficiency-anemia"),
]
NEG = re.compile(r"\b(EXCEPT|NOT|FALSE)\b")
def main():
    d = json.loads(D.read_text()); m = d["maps"]; pool = json.loads((SITE / "tools/quiz-reviews/pool.json").read_text())
    qs = {"pool": {}, "practice": {}}
    for pat, slug in RULES:
        iid = m.get(slug)
        if not iid: print("no image for", slug); continue
        rx = re.compile(pat, re.I)
        # one pool question per rule (multiple-choice only, no NOT/EXCEPT stems, rationale present)
        for q in pool:
            if q["kind"] == "multiple_choice" and rx.search(q["prompt"]) and not NEG.search(q["prompt"]) and q["rationale"]:
                qs["pool"][q["ref"]] = iid; break
        # one practice-test question per rule
        done = False
        for f in sorted((SITE / "data/quizzes").glob("*.json")):
            if f.stem.startswith("final-exam"): continue
            z = json.loads(f.read_text())
            for i, q in enumerate(z["questions"]):
                if q.get("kind") == "multiple_choice" and rx.search(q.get("prompt", "")) and not NEG.search(q["prompt"]) and q.get("suggestedRationale"):
                    qs["practice"].setdefault(z["id"], {})[str(i)] = iid; done = True; break
            if done: break
    d["questions"] = qs; D.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    print("pool questions:", len(qs["pool"]), "practice questions:", sum(len(v) for v in qs["practice"].values()), {k: len(v) for k, v in qs["practice"].items()})
main()
