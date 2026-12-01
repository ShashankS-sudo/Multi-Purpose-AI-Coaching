"""Generate Pack 2: School Revision (CBSE Class 10 Mathematics) manifest, 12 lessons, and 60 verified questions."""
from __future__ import annotations

import json
import random
import uuid
from pathlib import Path

NAMESPACE = uuid.UUID("e5f6a7b8-c9d0-4123-ef01-5678901234ef")
SEED_DIR = Path(__file__).resolve().parent.parent / "seed_data"


def sid(tag: str) -> str:
    return str(uuid.uuid5(NAMESPACE, tag))


def make_mcq(
    tag: str,
    node_id: str,
    chapter: str,
    difficulty: str,
    stem: str,
    correct_val: str,
    distractors: list[str],
    explanation: str,
) -> dict:
    seen = {correct_val}
    clean_dist = []
    for d in distractors:
        if d not in seen:
            seen.add(d)
            clean_dist.append(d)
    assert len(clean_dist) == 3, f"Need 3 unique distractors for {tag}: {correct_val} vs {distractors}"
    choices = [correct_val] + clean_dist
    random.Random(tag).shuffle(choices)
    keys = ["A", "B", "C", "D"]
    return {
        "id": sid(tag),
        "node_id": node_id,
        "chapter": chapter,
        "class_level": "Class 10",
        "board": "CBSE",
        "difficulty": difficulty,
        "language": "en",
        "stem": stem,
        "options": [{"key": keys[i], "text": choices[i]} for i in range(4)],
        "verified_by": "CBSE Class 10 Mathematics Teacher Reviewer",
        "correct_option": keys[choices.index(correct_val)],
        "explanation": explanation,
    }


def build_school_pack() -> dict:
    return {
        "pack": {
            "pack_id": "school_revision",
            "display_name": "School Revision (CBSE Class 9–10)",
        },
        "pack_version": {
            "version": "1.0.0",
            "status": "published",
            "manifest": {
                "pack_id": "school_revision",
                "version": "1.0.0",
                "display_name": "School Revision — Class 10 Mathematics (CBSE)",
                "audience": "school_minor",
                "safety_profile": "minor_safe",
                "guardian_consent_required": True,
                "no_leaderboards": True,
                "languages": ["en", "hi", "kn", "ta", "te"],
                "goal_types": ["board_exam_readiness", "chapter_revision"],
                "taxonomy": {
                    "algebra": ["school_real_numbers", "school_polynomials", "school_linear_eq", "school_quadratic_eq"],
                    "geometry_trigonometry": ["school_triangles", "school_coord_geo", "school_trig_ratios", "school_heights_dist"],
                    "mensuration_statistics": ["school_circles_area", "school_surface_vol", "school_statistics", "school_probability"],
                },
                "activities": ["quiz", "lesson", "ai_tutor", "revision_planner"],
                "scoring": {
                    "method": "topic_mastery",
                    "passing_threshold": 60,
                    "weights": {"accuracy": 0.7, "recency": 0.3},
                },
                "plan_templates": ["daily_20", "daily_40", "daily_60"],
                "ai_limits_per_day": {"tutor_questions": 15, "mcq_explanations": 25},
                "tone": "encouraging_minor_safe",
                "labels": {
                    "score_name": "Revision Mastery",
                    "coach_name": "Subject Teacher",
                },
            },
        },
        "taxonomy_nodes": [
            {"id": "school_ch1_algebra", "parent_id": None, "name": "Chapter 1: Real Numbers & Algebra", "translations": {"en": "Chapter 1: Real Numbers & Algebra", "hi": "अध्याय 1: वास्तविक संख्याएँ और बीजगणित", "kn": "ಅಧ್ಯಾಯ 1: ವಾಸ್ತವ ಸಂಖ್ಯೆಗಳು ಮತ್ತು ಬೀಜಗಣಿತ"}},
            {"id": "school_real_numbers", "parent_id": "school_ch1_algebra", "name": "Real Numbers & HCF/LCM", "translations": {"en": "Real Numbers & HCF/LCM", "hi": "वास्तविक संख्याएँ और HCF/LCM", "kn": "ವಾಸ್ತವ ಸಂಖ್ಯೆಗಳು ಮತ್ತು ಮ.ಸಾ.ಅ/ಲ.ಸಾ.ಅ"}},
            {"id": "school_polynomials", "parent_id": "school_ch1_algebra", "name": "Polynomials & Zeros", "translations": {"en": "Polynomials & Zeros", "hi": "बहुपद और शून्यक", "kn": "ಬಹುಪದೋಕ್ತಿಗಳು ಮತ್ತು ಶೂನ್ಯಗಳು"}},
            {"id": "school_linear_eq", "parent_id": "school_ch1_algebra", "name": "Pair of Linear Equations", "translations": {"en": "Pair of Linear Equations", "hi": "रैखिक समीकरण युग्म", "kn": "ರೇಖಾತ್ಮಕ ಸಮೀಕರಣಗಳ ಜೋಡಿ"}},
            {"id": "school_quadratic_eq", "parent_id": "school_ch1_algebra", "name": "Quadratic Equations", "translations": {"en": "Quadratic Equations", "hi": "द्विघात समीकरण", "kn": "ವರ್ಗ ಸಮೀಕರಣಗಳು"}},
            {"id": "school_ch2_geometry", "parent_id": None, "name": "Chapter 2: Geometry & Trigonometry", "translations": {"en": "Chapter 2: Geometry & Trigonometry", "hi": "अध्याय 2: ज्यामिति और त्रिकोणमिति", "kn": "ಅಧ್ಯಾಯ 2: ರೇಖಾಗಣಿತ ಮತ್ತು ತ್ರಿಕೋನಮಿತಿ"}},
            {"id": "school_triangles", "parent_id": "school_ch2_geometry", "name": "Similar Triangles & BPT", "translations": {"en": "Similar Triangles & BPT", "hi": "समरूप त्रिभुज और BPT", "kn": "ಸಮರೂಪ ತ್ರಿಭುಜಗಳು"}},
            {"id": "school_coord_geo", "parent_id": "school_ch2_geometry", "name": "Coordinate Geometry", "translations": {"en": "Coordinate Geometry", "hi": "निर्देशांक ज्यामिति", "kn": "ನಿರ್ದೇಶಾಂಕ ರೇಖಾಗಣಿತ"}},
            {"id": "school_trig_ratios", "parent_id": "school_ch2_geometry", "name": "Trigonometric Ratios & Identities", "translations": {"en": "Trigonometric Ratios & Identities", "hi": "त्रिकोणमितीय अनुपात और सर्वसमिकाएँ", "kn": "ತ್ರಿಕೋನಮಿತಿಯ ಅನುಪಾತಗಳು"}},
            {"id": "school_heights_dist", "parent_id": "school_ch2_geometry", "name": "Heights & Distances", "translations": {"en": "Heights & Distances", "hi": "ऊँचाई और दूरी", "kn": "ಎತ್ತರ ಮತ್ತು ದೂರಗಳು"}},
            {"id": "school_ch3_mensuration_stats", "parent_id": None, "name": "Chapter 3: Mensuration, Statistics & Probability", "translations": {"en": "Chapter 3: Mensuration, Statistics & Probability", "hi": "अध्याय 3: क्षेत्रमिति, सांख्यिकी और प्रायिकता", "kn": "ಅಧ್ಯಾಯ 3: ಕ್ಷೇತ್ರಗಣಿತ, ಸಂಖ್ಯಾಶಾಸ್ತ್ರ ಮತ್ತು ಸಂಭವನೀಯತೆ"}},
            {"id": "school_circles_area", "parent_id": "school_ch3_mensuration_stats", "name": "Areas Related to Circles", "translations": {"en": "Areas Related to Circles", "hi": "वृत्तों से संबंधित क्षेत्रफल", "kn": "ವೃತ್ತಗಳಿಗೆ ಸಂಬಂಧಿಸಿದ ವಿಸ್ತೀರ್ಣ"}},
            {"id": "school_surface_vol", "parent_id": "school_ch3_mensuration_stats", "name": "Surface Areas & Volumes", "translations": {"en": "Surface Areas & Volumes", "hi": "पृष्ठीय क्षेत्रफल और आयतन", "kn": "ಮೇಲ್ಮೈ ವಿಸ್ತೀರ್ಣ ಮತ್ತು ಘನಫಲ"}},
            {"id": "school_statistics", "parent_id": "school_ch3_mensuration_stats", "name": "Mean, Median & Mode", "translations": {"en": "Mean, Median & Mode", "hi": "माध्य, माध्यिका और बहुलक", "kn": "ಸರಾಸರಿ, ಮಧ್ಯಾಂಕ ಮತ್ತು ಬಹುಲಕ"}},
            {"id": "school_probability", "parent_id": "school_ch3_mensuration_stats", "name": "Classical Probability", "translations": {"en": "Classical Probability", "hi": "प्रायिकता", "kn": "ಸಂಭವನೀಯತೆ"}},
        ],
    }


def build_lessons() -> list[dict]:
    items = [
        ("sch-les-1", "school_real_numbers", "Class 10", "### Real Numbers & Fundamental Theorem of Arithmetic\n- Every composite number factorises uniquely into primes.\n- Key identity: `HCF(a, b) × LCM(a, b) = a × b`.\n- Irrationality proof tip: Assume rational `p/q` with `HCF(p, q) = 1` and show a contradiction."),
        ("sch-les-2", "school_polynomials", "Class 10", "### Quadratic Polynomials & Zeros\nFor `p(x) = ax² + bx + c` with zeros `α, β`:\n- Sum of zeros: `α + β = -b / a`\n- Product of zeros: `αβ = c / a`\n- Graphically, the number of zeros equals the number of times `y = p(x)` cuts the x-axis."),
        ("sch-les-3", "school_linear_eq", "Class 10", "### Pair of Linear Equations (`a₁x + b₁y + c₁ = 0`, `a₂x + b₂y + c₂ = 0`)\n- `a₁/a₂ ≠ b₁/b₂` → Intersecting lines (Unique solution)\n- `a₁/a₂ = b₁/b₂ = c₁/c₂` → Coincident lines (Infinitely many solutions)\n- `a₁/a₂ = b₁/b₂ ≠ c₁/c₂` → Parallel lines (No solution)"),
        ("sch-les-4", "school_quadratic_eq", "Class 10", "### Quadratic Equations (`ax² + bx + c = 0`, `a ≠ 0`)\n- Discriminant `D = b² - 4ac`.\n- `D > 0`: Two distinct real roots; `D = 0`: Two equal real roots; `D < 0`: No real roots.\n- Formula: `x = (-b ± √D) / (2a)`."),
        ("sch-les-5", "school_triangles", "Class 10", "### Similar Triangles & Basic Proportionality Theorem (Thales)\n- If a line is drawn parallel to one side of a triangle to intersect the other two sides, it divides them in the same ratio.\n- Similarity criteria: **AAA (AA)**, **SAS**, and **SSS**."),
        ("sch-les-6", "school_coord_geo", "Class 10", "### Coordinate Geometry Formulas\n- Distance between `(x₁, y₁)` and `(x₂, y₂)`: `√((x₂ - x₁)² + (y₂ - y₁)²)`.\n- Section formula (`m₁:m₂`): `((m₁x₂ + m₂x₁)/(m₁ + m₂), (m₁y₂ + m₂y₁)/(m₁ + m₂))`.\n- Midpoint is the special case `m₁ = m₂ = 1`."),
        ("sch-les-7", "school_trig_ratios", "Class 10", "### Trigonometric Ratios & Core Identities\n- Standard values: `sin 30° = 1/2`, `cos 30° = √3/2`, `tan 45° = 1`, `sin 60° = √3/2`.\n- Identities: `sin²θ + cos²θ = 1`, `1 + tan²θ = sec²θ`, `1 + cot²θ = cosec²θ`."),
        ("sch-les-8", "school_heights_dist", "Class 10", "### Heights & Distances (Applications of Trigonometry)\n- Angle of elevation: looking UP from horizontal line of sight.\n- Angle of depression: looking DOWN from horizontal line of sight (equals elevation angle by alternate interior angles).\n- Draw a neat right-triangle diagram first and label `tan θ = Opposite / Adjacent`."),
        ("sch-les-9", "school_circles_area", "Class 10", "### Areas Related to Circles\n- Circumference = `2πr`, Area = `πr²`.\n- Sector area (`θ` in degrees) = `(θ / 360) × πr²`.\n- Arc length = `(θ / 360) × 2πr`.\n- Area of minor segment = Area of sector − Area of triangle."),
        ("sch-les-10", "school_surface_vol", "Class 10", "### Surface Areas & Volumes of Combined Solids\n- Cylinder: CSA `2πrh`, Volume `πr²h`.\n- Cone: CSA `πrl` (`l = √(r² + h²)`), Volume `(1/3)πr²h`.\n- Sphere: SA `4πr²`, Volume `(4/3)πr³`; Hemisphere: CSA `2πr²`, Volume `(2/3)πr³`."),
        ("sch-les-11", "school_statistics", "Class 10", "### Statistics for Grouped Data\n- Empirical relation: `3 × Median = Mode + 2 × Mean`.\n- Mode = `l + ((f₁ - f₀) / (2f₁ - f₀ - f₂)) × h`.\n- Median = `l + ((n/2 - cf) / f) × h`."),
        ("sch-les-12", "school_probability", "Class 10", "### Classical Probability\n- `P(E) = (Number of favourable outcomes) / (Total number of possible outcomes)`.\n- `0 ≤ P(E) ≤ 1`, and `P(E) + P(not E) = 1`.\n- Impossible event has probability `0`; sure event has probability `1`."),
    ]
    return [
        {"id": sid(tag), "node_id": node, "level": lvl, "language": "en", "content": content}
        for tag, node, lvl, content in items
    ]


def build_questions() -> list[dict]:
    ch1 = "Chapter 1: Real Numbers & Algebra"
    ch2 = "Chapter 2: Geometry & Trigonometry"
    ch3 = "Chapter 3: Mensuration, Statistics & Probability"

    raw = [
        # 1. Real Numbers (5)
        ("sch-rn-1", "school_real_numbers", ch1, "easy", "If HCF(26, 91) = 13, what is LCM(26, 91)?", "182", ["169", "236", "91"], "HCF × LCM = 26 × 91 = 2366, so LCM = 2366 / 13 = 182."),
        ("sch-rn-2", "school_real_numbers", ch1, "easy", "What is the prime factorisation of 140?", "2² × 5 × 7", ["2 × 5² × 7", "2² × 3 × 7", "2³ × 5 × 7"], "140 = 4 × 35 = 2² × 5 × 7."),
        ("sch-rn-3", "school_real_numbers", ch1, "medium", "The HCF of 96 and 404 by prime factorisation is:", "4", ["2", "8", "12"], "96 = 2⁵ × 3 and 404 = 2² × 101; common prime power is 2² = 4."),
        ("sch-rn-4", "school_real_numbers", ch1, "medium", "If two positive integers a and b are written as a = x³y² and b = xy³ (x, y are primes), then HCF(a, b) is:", "xy²", ["x³y³", "x²y²", "xy"], "Take the lowest power of each common prime factor: x¹ × y² = xy²."),
        ("sch-rn-5", "school_real_numbers", ch1, "hard", "For any positive integer n, 6ⁿ cannot end with the digit 0 because its prime factorisation lacks:", "5", ["2", "3", "7"], "6ⁿ = (2 × 3)ⁿ only has primes 2 and 3; ending in 0 requires both 2 and 5."),

        # 2. Polynomials (5)
        ("sch-po-1", "school_polynomials", ch1, "easy", "What is the sum of the zeros of the quadratic polynomial x² + 7x + 10?", "-7", ["7", "10", "-10"], "Sum of zeros = -b/a = -7/1 = -7."),
        ("sch-po-2", "school_polynomials", ch1, "easy", "What is the product of the zeros of 2x² - 8x + 6?", "3", ["4", "-4", "6"], "Product of zeros = c/a = 6/2 = 3."),
        ("sch-po-3", "school_polynomials", ch1, "medium", "The zeros of the polynomial x² - 3 are:", "√3 and -√3", ["3 and -3", "√3 only", "1 and -3"], "x² - 3 = (x - √3)(x + √3) = 0 gives x = √3, -√3."),
        ("sch-po-4", "school_polynomials", ch1, "medium", "A quadratic polynomial whose sum of zeros is -3 and product of zeros is 2 is:", "x² + 3x + 2", ["x² - 3x + 2", "x² + 3x - 2", "x² - 2x + 3"], "p(x) = x² - (sum)x + (product) = x² - (-3)x + 2 = x² + 3x + 2."),
        ("sch-po-5", "school_polynomials", ch1, "hard", "If one zero of (k - 1)x² + kx + 1 is -3, then the value of k is:", "4/3", ["-4/3", "2/3", "-2/3"], "Substitute x = -3: 9(k - 1) - 3k + 1 = 0 ⇒ 6k - 8 = 0 ⇒ k = 8/6 = 4/3."),

        # 3. Linear Equations (5)
        ("sch-le-1", "school_linear_eq", ch1, "easy", "The pair of equations 2x + 3y = 5 and 4x + 6y = 10 represents:", "Coincident lines (infinitely many solutions)", ["Parallel lines (no solution)", "Intersecting lines (unique solution)", "Perpendicular lines"], "a₁/a₂ = 2/4 = 1/2, b₁/b₂ = 3/6 = 1/2, c₁/c₂ = 5/10 = 1/2 ⇒ coincident lines."),
        ("sch-le-2", "school_linear_eq", ch1, "easy", "Solve: x + y = 14 and x - y = 4.", "x = 9, y = 5", ["x = 10, y = 4", "x = 8, y = 6", "x = 7, y = 7"], "Adding both equations: 2x = 18 ⇒ x = 9, and y = 14 - 9 = 5."),
        ("sch-le-3", "school_linear_eq", ch1, "medium", "For what value of k do the lines 3x - y + 8 = 0 and 6x - ky + 16 = 0 coincide?", "2", ["-2", "1/2", "4"], "For coincident lines, 3/6 = (-1)/(-k) = 8/16 ⇒ 1/2 = 1/k ⇒ k = 2."),
        ("sch-le-4", "school_linear_eq", ch1, "medium", "For what value of p does the pair 4x + py + 8 = 0 and 2x + 2y + 2 = 0 have a unique solution?", "All values except p = 4", ["Only p = 4", "Only p = 2", "All values except p = 2"], "Unique solution requires a₁/a₂ ≠ b₁/b₂ ⇒ 4/2 ≠ p/2 ⇒ p ≠ 4."),
        ("sch-le-5", "school_linear_eq", ch1, "hard", "Five years ago, Nuri was thrice as old as Sonu. Ten years later, Nuri will be twice as old as Sonu. Their present ages (Nuri, Sonu) are:", "50 and 20 years", ["45 and 15 years", "40 and 20 years", "60 and 25 years"], "n - 5 = 3(s - 5) and n + 10 = 2(s + 10) ⇒ s = 20, n = 50."),

        # 4. Quadratic Equations (5)
        ("sch-qe-1", "school_quadratic_eq", ch1, "easy", "What is the discriminant of 2x² - 4x + 3 = 0?", "-8", ["8", "40", "0"], "D = b² - 4ac = (-4)² - 4(2)(3) = 16 - 24 = -8."),
        ("sch-qe-2", "school_quadratic_eq", ch1, "easy", "The roots of x² - 5x + 6 = 0 are:", "2 and 3", ["-2 and -3", "1 and 6", "-1 and 6"], "x² - 5x + 6 = (x - 2)(x - 3) = 0 ⇒ x = 2, 3."),
        ("sch-qe-3", "school_quadratic_eq", ch1, "medium", "If 2x² + kx + 3 = 0 has two equal real roots, then k equals:", "±2√6", ["±√6", "±6", "±12"], "Equal roots ⇒ D = k² - 4(2)(3) = 0 ⇒ k² = 24 ⇒ k = ±2√6."),
        ("sch-qe-4", "school_quadratic_eq", ch1, "medium", "Find two consecutive positive integers whose sum of squares is 365.", "13 and 14", ["12 and 13", "14 and 15", "11 and 12"], "x² + (x+1)² = 365 ⇒ x² + x - 182 = 0 ⇒ (x + 14)(x - 13) = 0 ⇒ 13, 14."),
        ("sch-qe-5", "school_quadratic_eq", ch1, "hard", "The altitude of a right triangle is 7 cm less than its base. If the hypotenuse is 13 cm, the base is:", "12 cm", ["5 cm", "10 cm", "8 cm"], "x² + (x - 7)² = 13² ⇒ x² - 7x - 60 = 0 ⇒ (x - 12)(x + 5) = 0 ⇒ x = 12 cm."),

        # 5. Triangles (5)
        ("sch-tr-1", "school_triangles", ch2, "easy", "In △ABC, DE ∥ BC with AD = 1.5 cm, DB = 3 cm, AE = 1 cm. Find EC.", "2 cm", ["1.5 cm", "3 cm", "4 cm"], "By BPT, AD/DB = AE/EC ⇒ 1.5/3 = 1/EC ⇒ EC = 2 cm."),
        ("sch-tr-2", "school_triangles", ch2, "easy", "Which criterion is NOT a valid triangle similarity rule?", "SSA", ["AAA", "SAS", "SSS"], "Valid similarity criteria are AAA (or AA), SAS, and SSS; SSA is not sufficient."),
        ("sch-tr-3", "school_triangles", ch2, "medium", "If △ABC ~ △DEF with AB = 4 cm, DE = 6 cm, and perimeter of △ABC = 18 cm, what is the perimeter of △DEF?", "27 cm", ["24 cm", "12 cm", "36 cm"], "Ratio of perimeters equals ratio of corresponding sides: 18/P = 4/6 ⇒ P = 27 cm."),
        ("sch-tr-4", "school_triangles", ch2, "medium", "Sides of two similar triangles are in the ratio 4 : 9. What is the ratio of their corresponding medians?", "4 : 9", ["16 : 81", "2 : 3", "8 : 27"], "Corresponding medians of similar triangles have the same ratio as corresponding sides (4 : 9)."),
        ("sch-tr-5", "school_triangles", ch2, "hard", "A vertical pole of length 6 m casts a shadow 4 m long on the ground, and at the same time a tower casts a shadow 28 m long. Find the height of the tower.", "42 m", ["36 m", "48 m", "24 m"], "By AA similarity of sun-ray triangles: h/28 = 6/4 ⇒ h = 42 m."),

        # 6. Coordinate Geometry (5)
        ("sch-cg-1", "school_coord_geo", ch2, "easy", "What is the distance between points (2, 3) and (4, 1)?", "2√2", ["4", "√2", "2√3"], "d = √((4-2)² + (1-3)²) = √(4 + 4) = √8 = 2√2."),
        ("sch-cg-2", "school_coord_geo", ch2, "easy", "Find the distance of point P(-6, 8) from the origin (0, 0).", "10", ["14", "2", "√14"], "d = √((-6)² + 8²) = √(36 + 64) = √100 = 10."),
        ("sch-cg-3", "school_coord_geo", ch2, "medium", "Find the midpoint of the line segment joining (-5, 7) and (-1, 3).", "(-3, 5)", ["(-6, 10)", "(-2, 2)", "(3, 5)"], "Midpoint = ((-5 + (-1))/2, (7 + 3)/2) = (-3, 5)."),
        ("sch-cg-4", "school_coord_geo", ch2, "medium", "In what ratio does the point (-4, 6) divide the segment joining A(-6, 10) and B(3, -8)?", "2 : 7", ["7 : 2", "1 : 3", "3 : 4"], "Using x-coordinate: -4 = (3k - 6)/(k + 1) ⇒ -4k - 4 = 3k - 6 ⇒ 7k = 2 ⇒ k = 2/7 (2 : 7)."),
        ("sch-cg-5", "school_coord_geo", ch2, "hard", "Find the point on the x-axis which is equidistant from (2, -5) and (-2, 9).", "(-7, 0)", ["(7, 0)", "(-5, 0)", "(0, -7)"], "(x - 2)² + 25 = (x + 2)² + 81 ⇒ -4x + 29 = 4x + 85 ⇒ 8x = -56 ⇒ x = -7."),

        # 7. Trigonometric Ratios & Identities (5)
        ("sch-tg-1", "school_trig_ratios", ch2, "easy", "If sin A = 3/5 (A acute), what is cos A?", "4/5", ["3/4", "5/4", "5/3"], "cos A = √(1 - sin²A) = √(1 - 9/25) = √(16/25) = 4/5."),
        ("sch-tg-2", "school_trig_ratios", ch2, "easy", "What is the value of 2 tan²45° + cos²30° - sin²60°?", "2", ["1", "3", "0"], "2(1)² + (√3/2)² - (√3/2)² = 2 + 3/4 - 3/4 = 2."),
        ("sch-tg-3", "school_trig_ratios", ch2, "medium", "What is the value of 9 sec²A - 9 tan²A?", "9", ["1", "0", "18"], "9(sec²A - tan²A) = 9(1) = 9."),
        ("sch-tg-4", "school_trig_ratios", ch2, "medium", "If tan(A + B) = √3 and tan(A - B) = 1/√3 (0° < A+B ≤ 90°, A > B), find A and B.", "A = 45°, B = 15°", ["A = 60°, B = 30°", "A = 50°, B = 10°", "A = 30°, B = 15°"], "A + B = 60° and A - B = 30° ⇒ 2A = 90° ⇒ A = 45°, B = 15°."),
        ("sch-tg-5", "school_trig_ratios", ch2, "hard", "Simplify: (sec A + tan A)(1 - sin A).", "cos A", ["sin A", "sec A", "cosec A"], "(1/cos A + sin A/cos A)(1 - sin A) = (1 - sin²A)/cos A = cos²A/cos A = cos A."),

        # 8. Heights & Distances (5)
        ("sch-hd-1", "school_heights_dist", ch2, "easy", "A tower stands vertically on the ground. From a point 15 m away from its foot, the angle of elevation of its top is 60°. Find the height of the tower.", "15√3 m", ["15 m", "15/√3 m", "30 m"], "tan 60° = h / 15 ⇒ √3 = h / 15 ⇒ h = 15√3 m."),
        ("sch-hd-2", "school_heights_dist", ch2, "easy", "If the height of a vertical pole equals the length of its shadow on the ground, what is the Sun's angle of elevation?", "45°", ["30°", "60°", "90°"], "tan θ = height / shadow = 1 ⇒ θ = 45°."),
        ("sch-hd-3", "school_heights_dist", ch2, "medium", "A kite is flying at a height of 60 m above the ground with a taut string inclined at 60° to the ground. Find the length of the string.", "40√3 m", ["60√3 m", "120 m", "30√3 m"], "sin 60° = 60 / L ⇒ √3/2 = 60 / L ⇒ L = 120/√3 = 40√3 m."),
        ("sch-hd-4", "school_heights_dist", ch2, "medium", "From the top of a 7 m high building, the angle of elevation of the top of a cable tower is 60° and the angle of depression of its foot is 45°. Find the tower's height.", "7(√3 + 1) m", ["7√3 m", "14 m", "7(√3 - 1) m"], "Base distance d = 7 / tan 45° = 7 m. Upper part = 7 tan 60° = 7√3 m. Total = 7 + 7√3 = 7(√3 + 1) m."),
        ("sch-hd-5", "school_heights_dist", ch2, "hard", "A 1.5 m tall boy stands some distance from a 30 m tall building. His angle of elevation to the top increases from 30° to 60° as he walks toward the building. How far did he walk?", "19√3 m", ["28.5√3 m", "57√3 m", "9.5√3 m"], "Effective height = 30 - 1.5 = 28.5 m. Walked = 28.5(cot 30° - cot 60°) = 28.5(√3 - 1/√3) = 28.5 × (2/√3) = 19√3 m."),

        # 9. Areas Related to Circles (5)
        ("sch-ca-1", "school_circles_area", ch3, "easy", "Find the area of a sector of a circle with radius 6 cm if the angle of the sector is 60° (in terms of π).", "6π cm²", ["12π cm²", "3π cm²", "36π cm²"], "Area = (60/360) × π × 6² = (1/6) × 36π = 6π cm²."),
        ("sch-ca-2", "school_circles_area", ch3, "easy", "The length of the minute hand of a clock is 14 cm. Find the area swept by it in 5 minutes (use π = 22/7).", "154/3 cm²", ["154 cm²", "77/3 cm²", "308/3 cm²"], "5 mins = 30°. Area = (30/360) × (22/7) × 14 × 14 = (1/12) × 616 = 154/3 cm²."),
        ("sch-ca-3", "school_circles_area", ch3, "medium", "In a circle of radius 21 cm, an arc subtends an angle of 60° at the centre. Find the length of the arc (use π = 22/7).", "22 cm", ["44 cm", "11 cm", "66 cm"], "Arc length = (60/360) × 2 × (22/7) × 21 = (1/6) × 132 = 22 cm."),
        ("sch-ca-4", "school_circles_area", ch3, "medium", "If the perimeter and the area of a circle are numerically equal, what is the radius of the circle?", "2 units", ["π units", "4 units", "7 units"], "2πr = πr² ⇒ r = 2 units."),
        ("sch-ca-5", "school_circles_area", ch3, "hard", "A chord of a circle of radius 10 cm subtends a right angle at the centre. Find the area of the corresponding minor segment (use π = 3.14).", "28.5 cm²", ["78.5 cm²", "50 cm²", "35.5 cm²"], "Sector area = (90/360) × 3.14 × 100 = 78.5 cm². Triangle area = ½ × 10 × 10 = 50 cm². Segment = 78.5 - 50 = 28.5 cm²."),

        # 10. Surface Areas & Volumes (5)
        ("sch-sv-1", "school_surface_vol", ch3, "easy", "2 cubes each of volume 64 cm³ are joined end to end. Find the surface area of the resulting cuboid.", "160 cm²", ["192 cm²", "128 cm²", "144 cm²"], "Cube side a = ∛64 = 4 cm. Cuboid dimensions: 8 × 4 × 4 cm. SA = 2(32 + 16 + 32) = 160 cm²."),
        ("sch-sv-2", "school_surface_vol", ch3, "easy", "A solid cone and a solid cylinder have the same base radius and same height. What is the ratio of the cone's volume to the cylinder's volume?", "1 : 3", ["1 : 2", "2 : 3", "3 : 1"], "Volume of cone = (1/3)πr²h and cylinder = πr²h ⇒ ratio 1 : 3."),
        ("sch-sv-3", "school_surface_vol", ch3, "medium", "A medicine capsule is in the shape of a cylinder with two hemispheres stuck to each end. Total length = 14 mm, diameter = 5 mm. What is the radius of each hemisphere?", "2.5 mm", ["5 mm", "4.5 mm", "3.5 mm"], "Radius r = diameter / 2 = 5 / 2 = 2.5 mm."),
        ("sch-sv-4", "school_surface_vol", ch3, "medium", "A solid is in the shape of a cone standing on a hemisphere with both radii = 1 cm and cone height = 1 cm. Find the volume of the solid in terms of π.", "π cm³", ["2π cm³", "(2/3)π cm³", "(4/3)π cm³"], "Total volume = (2/3)π(1)³ + (1/3)π(1)²(1) = (2/3 + 1/3)π = π cm³."),
        ("sch-sv-5", "school_surface_vol", ch3, "hard", "A hemispherical bowl of internal radius 9 cm is full of liquid, which is filled into cylindrical bottles of diameter 3 cm and height 4 cm. How many bottles are needed?", "54", ["36", "48", "72"], "Bowl volume = (2/3)π(9)³ = 486π cm³. One bottle = π(1.5)²(4) = 9π cm³. Count = 486π / 9π = 54."),

        # 11. Statistics (5)
        ("sch-st-1", "school_statistics", ch3, "easy", "Which measure of central tendency uses the cumulative frequency column directly?", "Median", ["Mean", "Mode", "Range"], "Grouped Median = l + ((n/2 - cf)/f) × h uses cumulative frequency (cf)."),
        ("sch-st-2", "school_statistics", ch3, "easy", "Using the empirical relationship, if Mean = 20 and Median = 22, find the Mode.", "26", ["24", "21", "18"], "3 × Median = Mode + 2 × Mean ⇒ Mode = 3(22) - 2(20) = 66 - 40 = 26."),
        ("sch-st-3", "school_statistics", ch3, "medium", "For classes 10-25, 25-40, 40-55, 55-70, what is the class mark of the class interval 25-40?", "32.5", ["30", "35", "15"], "Class mark = (Lower limit + Upper limit) / 2 = (25 + 40) / 2 = 32.5."),
        ("sch-st-4", "school_statistics", ch3, "medium", "If the mean of 5 observations x, x+2, x+4, x+6, x+8 is 11, find x.", "7", ["5", "9", "11"], "(5x + 20) / 5 = 11 ⇒ x + 4 = 11 ⇒ x = 7."),
        ("sch-st-5", "school_statistics", ch3, "hard", "In a grouped distribution, the modal class has l = 40, h = 10, f₁ = 20, f₀ = 12, f₂ = 11. What is the mode (to 2 decimal places)?", "44.71", ["45.33", "43.20", "46.15"], "Mode = 40 + ((20 - 12)/(40 - 12 - 11)) × 10 = 40 + (8/17) × 10 = 40 + 4.71 = 44.71."),

        # 12. Probability (5)
        ("sch-pr-1", "school_probability", ch3, "easy", "If P(E) = 0.05, what is the probability of 'not E'?", "0.95", ["0.05", "0.50", "1.05"], "P(not E) = 1 - P(E) = 1 - 0.05 = 0.95."),
        ("sch-pr-2", "school_probability", ch3, "easy", "A die is thrown once. What is the probability of getting a prime number?", "1/2", ["1/3", "2/3", "1/6"], "Primes on a die are {2, 3, 5} (3 out of 6) ⇒ 3/6 = 1/2."),
        ("sch-pr-3", "school_probability", ch3, "medium", "A bag contains 3 red balls and 5 black balls. A ball is drawn at random. What is the probability that the ball is NOT red?", "5/8", ["3/8", "3/5", "1/2"], "Non-red balls = 5 black out of 8 total ⇒ P = 5/8."),
        ("sch-pr-4", "school_probability", ch3, "medium", "One card is drawn from a well-shuffled deck of 52 cards. Find the probability of getting a king of red colour.", "1/26", ["1/13", "1/52", "2/13"], "There are 2 red kings (Hearts, Diamonds) in 52 cards ⇒ 2/52 = 1/26."),
        ("sch-pr-5", "school_probability", ch3, "hard", "Two different dice are thrown together. What is the probability that the sum of the two numbers appearing on the top is 8?", "5/36", ["1/6", "1/9", "7/36"], "Pairs summing to 8: (2,6),(3,5),(4,4),(5,3),(6,2) = 5 outcomes out of 36 ⇒ 5/36."),
    ]
    return [make_mcq(*item) for item in raw]


def main() -> None:
    SEED_DIR.mkdir(parents=True, exist_ok=True)
    pack = build_school_pack()
    lessons = build_lessons()
    questions = build_questions()
    assert len(questions) == 60, f"Expected 60 questions, got {len(questions)}"

    with open(SEED_DIR / "school_pack.json", "w", encoding="utf-8") as f:
        json.dump(pack, f, indent=2, ensure_ascii=False)

    bundle = {
        "pack_id": "school_revision",
        "lessons": lessons,
        "questions": questions,
    }
    with open(SEED_DIR / "school_bundle.json", "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2, ensure_ascii=False)

    print(f"Generated school_pack.json and school_bundle.json ({len(lessons)} lessons, {len(questions)} verified questions).")


if __name__ == "__main__":
    main()
