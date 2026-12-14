"""Original charts/diagrams added to the chapter review guides (both the with-images and text-only PDFs).
Each chart: chapter -> list of (section heading it follows, html). Labelled "Original chart made for this site".
Content is taken from the chapter guide (chNN.md) and its disorder cards."""

LABEL = '<span class="gchart-label">Original chart made for this site</span>'

def table(title, cols, rows, note=""):
    th = "".join(f"<th>{c}</th>" for c in cols)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    n = f'<p class="gchart-note">{note}</p>' if note else ""
    return (f'<div class="gchart"><div class="gchart-title">{title}{LABEL}</div>'
            f'<table class="gchart-table"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>{n}</div>')

def steps(title, items):
    cells = []
    for i, (t, d) in enumerate(items):
        cells.append(f'<div class="gstep"><span class="gstep-n">{i+1}</span><strong>{t}</strong><span>{d}</span></div>')
        if i < len(items) - 1: cells.append('<div class="gstep-arrow">&#8594;</div>')
    return (f'<div class="gchart"><div class="gchart-title">{title}{LABEL}</div>'
            f'<div class="gsteps">{"".join(cells)}</div></div>')

CHARTS = {
 2: [
  ("Electrolyte Imbalances", table("Electrolyte imbalances: signs at a glance",
   ["Imbalance", "Key signs in the guide"],
   [["<strong>Hyponatremia</strong> (Na⁺ &lt; 135)", "Fatigue, muscle cramps, nausea; confusion, headache, lethargy (cells swell)"],
    ["<strong>Hypernatremia</strong> (Na⁺ &gt; 145)", "Weakness, agitation, dry rough mucous membranes, intense thirst, oliguria"],
    ["<strong>Hypokalemia</strong> (&lt; 3.5)", "Paresthesias, muscle weakness, ↓ GI motility (ileus), shallow respirations, polyuria"],
    ["<strong>Hyperkalemia</strong> (&gt; 5.0)", "Fatigue, nausea, paresthesias, ascending muscle weakness → paralysis; cardiac effects"],
    ["<strong>Hypocalcemia</strong>", "Twitching, Chvostek and Trousseau signs, carpopedal spasm, tetany, weak heart contractions"],
    ["<strong>Hypercalcemia</strong>", "Depressed neuromuscular activity, weakness, lethargy, personality changes, polyuria"],
    ["<strong>Hypophosphatemia / Hyperphosphatemia</strong>", "Hypo: weakness, bone pain. Hyper: signs of hypocalcemia (tetany), soft-tissue calcification"],
    ["<strong>Hypomagnesemia / Hypermagnesemia</strong>", "Hypo: tremors, hyperreflexia, tetany, seizures. Hyper: ↓ deep tendon reflexes, weakness, bradycardia"],
    ["<strong>Hypochloremia / Hyperchloremia</strong>", "Hypo: alkalosis signs (twitching, shallow breathing). Hyper: acidosis signs (tachypnea, lethargy)"]],
   "Each imbalance also has its own disorder card below; this table is a quick comparison.")),
  ("Types of Acid-Base Imbalance", table("Acid-base imbalances: ABG pattern at a glance",
   ["Imbalance", "pH", "PaCO₂", "HCO₃⁻", "Compensation"],
   [["Respiratory acidosis", "↓", "<strong>↑</strong> (cause)", "↑ when compensated", "Kidneys retain HCO₃⁻, excrete H⁺"],
    ["Respiratory alkalosis", "↑", "<strong>↓</strong> (cause)", "↓ when compensated", "Kidneys excrete HCO₃⁻, retain H⁺"],
    ["Metabolic acidosis", "↓", "↓ when compensated", "<strong>↓</strong> (cause)", "Lungs: Kussmaul (deep, rapid) breathing"],
    ["Metabolic alkalosis", "↑", "mild ↑ when compensated", "<strong>↑</strong> (cause)", "Lungs: slow, shallow breathing"]])),
 ],
 4: [
  ("Basic Classifications of Pain", table("Acute pain vs. chronic pain",
   ["Feature", "Acute pain", "Chronic pain"],
   [["Onset and duration", "Usually sudden and severe, short-term", "Extended time; may be recurrent"],
    ["Meaning", "Indicates tissue damage", "Specific cause may be less apparent"],
    ["Location", "Localized or generalized", "Often perceived as generalized"],
    ["Body response", "Stress response: ↑ BP and heart rate, cool pale moist skin, ↑ respirations", "Fatigue, irritability, depression, sleep and appetite changes"],
    ["Treatment and tolerance", "Often easier to control", "More difficult to treat; usually reduces tolerance to additional pain"]])),
 ],
 5: [
  ("Local Effects", table("Cardinal signs of inflammation (local effects)",
   ["Sign", "Latin name (memory aid)", "Why it happens"],
   [["<strong>Redness</strong>", "Rubor", "Hyperemia: increased blood flow"],
    ["<strong>Warmth</strong>", "Calor", "Hyperemia: increased blood flow"],
    ["<strong>Swelling</strong>", "Tumor", "Fluid and protein leave the capillaries into tissue (edema)"],
    ["<strong>Pain</strong>", "Dolor", "Chemical mediators (e.g., prostaglandins, bradykinin) and pressure of fluid"],
    ["<strong>Loss of function</strong>", "Functio laesa (immobility)", "Swelling and pain limit movement"]],
   "Memory aid in the guide: PRISH = Pain, Redness, Immobility (loss of function), Swelling, Heat. Nausea is NOT a cardinal sign.")),
  ("Steps of Inflammation", steps("Steps of inflammation immediately after injury",
   [("Vasoconstriction", "Transient, brief"), ("Vessel dilation", "Arterioles dilate"), ("Hyperemia", "↑ blood flow: redness and warmth"),
    ("↑ permeability", "Fluid and protein move into tissue (edema)"), ("Leukocyte migration", "Chemotaxis, then phagocytosis")])),
  ("Classifications of Burns", table("Burn depth comparison",
   ["Feature", "Superficial partial-thickness (1st°)", "Deep partial-thickness (2nd°)", "Full-thickness (3rd° &amp; 4th°)"],
   [["Depth", "Epidermis (deck: epidermis + superficial dermis)", "Epidermis and part of the dermis", "All skin layers; 4th° reaches fat, muscle or bone"],
    ["Appearance", "Red, mild swelling, little or no blistering", "Red/mottled, blisters, weeping surface", "Dry, firm, charred or hard white/waxy; leathery eschar"],
    ["Pain", "Painful", "Intensely painful (exposed nerve endings)", "Painless at the center; painful at the borders"],
    ["Healing", "Heals on its own", "Deep follicles/sweat glands intact for regeneration", "Cannot regenerate; needs grafts or substitutes"],
    ["Main care", "Stop burning, clean cool/tepid water", "Leave blisters intact; sterile dressings; analgesia", "Sterile covering, fluids, debridement, grafts"]])),
 ],
 10: [
  ("Anemias", table("Anemia types compared",
   ["Anemia", "Main cause", "RBC picture", "Distinctive clues"],
   [["Iron-deficiency", "Blood loss, low intake, malabsorption, pregnancy", "Microcytic, hypochromic", "Low ferritin and serum iron, high TIBC; stomatitis, brittle hair/nails"],
    ["Pernicious (B₁₂)", "No intrinsic factor (autoimmune)", "Macrocytic / megaloblastic", "Glossitis; paresthesias and ataxia; lifelong B₁₂ injections"],
    ["Aplastic", "Bone marrow stem-cell destruction", "Normocytic; pancytopenia", "Bleeding and infections too; hypocellular marrow"],
    ["Hemolytic", "Premature RBC destruction", "High reticulocytes", "Jaundice, dark urine, splenomegaly; Coombs test if immune"],
    ["Sickle cell", "HbS genes (autosomal recessive)", "Sickle-shaped RBCs under hypoxia", "Painful vaso-occlusive crises; hemoglobin electrophoresis"],
    ["Thalassemia", "α or β globin-chain defect", "Microcytic, hypochromic", "Hepatosplenomegaly, bone changes; transfusions + iron chelation"]])),
 ],
 16: [
  ("Type 1 and Type 2 Diabetes Mellitus", table("Type 1 vs. type 2 diabetes mellitus",
   ["Feature", "Type 1", "Type 2"],
   [["Problem", "Autoimmune destruction of β cells → absolute insulin deficit", "Insulin resistance and β-cell fatigue → relative deficit"],
    ["Typical onset", "Often childhood/adolescence", "Usually adults; rising in teens"],
    ["Onset of signs", "Abrupt polyuria, polydipsia, polyphagia, weight loss", "Insidious; may be asymptomatic until complications"],
    ["Treatment", "Lifelong insulin", "Weight loss, diet, exercise, oral agents; insulin if needed"],
    ["Acute complication", "Hypoglycemia and DKA more often", "HHNK / HHNC more common than DKA"]])),
  ("Thyroid Disorders", table("Hyperthyroidism vs. hypothyroidism",
   ["Feature", "Hyperthyroidism (Graves)", "Hypothyroidism (myxedema / cretinism)"],
   [["Metabolism", "Hypermetabolic", "Slowed metabolism"],
    ["Temperature", "Heat intolerance, diaphoresis", "Cold intolerance"],
    ["Heart", "Tachycardia", "Bradycardia"],
    ["Weight", "Weight loss (reduced BMI)", "Weight gain, ↓ appetite"],
    ["Other signs", "Exophthalmos, goiter, insomnia, hyperactivity", "Nonpitting facial edema, thickened tongue, lethargy, constipation"],
    ["Labs", "↓ TSH, ↑ free T₃/T₄", "↑ TSH (primary), ↓ free T₄/T₃"],
    ["Crisis", "Thyrotoxic storm (hyperthermia)", "Myxedema coma (hypothermia)"]])),
 ],
 17: [
  ("Chronic Inflammatory Bowel Disease", table("Crohn disease vs. ulcerative colitis",
   ["Feature", "Crohn disease", "Ulcerative colitis"],
   [["Where", "Often ileum; any GI segment", "Colon, starting in the rectum and spreading proximally"],
    ["Pattern", "Skip lesions (alternating inflamed and normal areas)", "Continuous inflammation"],
    ["Depth", "Transmural (all layers); “rubber-hose” wall", "Mucosa and submucosa only"],
    ["Stools", "Diarrhea, steatorrhea", "Frequent liquid stools with mucus and frank blood"],
    ["Complications", "Obstruction, fistulas, abscesses, malabsorption", "Toxic megacolon, perforation, hemorrhage, colorectal cancer risk"]])),
 ],
 18: [
  ("Inflammatory Disorders", table("Acute post-streptococcal glomerulonephritis vs. nephrotic syndrome",
   ["Feature", "Acute PSGN (nephritic)", "Nephrotic syndrome"],
   [["Problem", "Type III immune complexes inflame glomeruli → ↓ GFR", "Glomerular basement-membrane injury → massive proteinuria"],
    ["Urine", "Dark (tea/cola-colored), oliguria; hematuria, RBC casts", "Milky frothy urine (lipiduria); &gt; 3.5 g protein/day"],
    ["Edema", "Facial and periorbital first, then generalized", "Marked generalized edema (ascites)"],
    ["Blood pressure", "Hypertension", "Normal or elevated"],
    ["Blood tests", "↑ ASO titer, ↓ C3, ↑ BUN/creatinine", "Low serum albumin, high serum lipids"]])),
  ("Renal Failure", table("Acute vs. chronic renal failure",
   ["Feature", "Acute renal failure (ARF / AKI)", "Chronic renal failure (CRF)"],
   [["Course", "Sudden drop in GFR", "Progressive, irreversible nephron loss"],
    ["Causes", "Prolonged shock, nephrotoxins/ATN, bilateral glomerulonephritis, obstruction", "Most often diabetes mellitus; also hypertension, polycystic disease"],
    ["Urine output", "Oliguria early", "Polyuria early (lost concentrating ability), oliguria in end stage"],
    ["Reversibility", "Often reversible once the cause is removed", "Irreversible; dialysis or transplant at end stage"],
    ["Shared", "↑ BUN/creatinine, metabolic acidosis, hyperkalemia", "↑ BUN/creatinine, acidosis, hyperkalemia; anemia, uremia"]])),
 ],
 20: [
  ("Characteristics of Benign and Malignant Tumors", table("Benign vs. malignant tumors",
   ["Feature", "Benign", "Malignant"],
   [["Cells", "Relatively normal (differentiated)", "Undifferentiated; abnormal mitotic figures"],
    ["Growth", "Slow-growing", "Rapid mitosis"],
    ["Capsule and spread", "Encapsulated", "Unencapsulated, invasive; infiltrates surrounding tissue"],
    ["Metastasis", "None", "Yes (blood, lymph, seeding)"],
    ["Systemic effects", "None, but can be dangerous by location (e.g., brain: ↑ ICP)", "Yes"]])),
 ],
 21: [
  ("Single-Gene Disorders", table("Inheritance patterns of single-gene disorders",
   ["Pattern", "Chance per pregnancy", "Examples"],
   [["Autosomal dominant", "Affected parent: 50% affected; males = females; no carriers", "Huntington disease, adult polycystic kidney disease, Marfan syndrome"],
    ["Autosomal recessive", "Two carrier parents: 25% affected, 50% carriers, 25% normal", "Cystic fibrosis, sickle cell anemia, PKU, Tay-Sachs disease"],
    ["X-linked recessive", "Carrier mother: 50% of sons affected, 50% of daughters carriers; affected father: all daughters carriers, no sons affected", "Hemophilia A"]])),
 ],
}
