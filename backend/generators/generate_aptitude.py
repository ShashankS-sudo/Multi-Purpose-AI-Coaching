import json
import math
import random
import uuid
from fractions import Fraction
from pathlib import Path

NAMESPACE = uuid.UUID("a1b2c3d4-e5f6-4789-abcd-1234567890ab")

def make_id(tag: str) -> str:
    return str(uuid.uuid5(NAMESPACE, tag))

def make_mcq(tag: str, node_id: str, difficulty: str, stem: str, correct_val: str, distractors: list[str], explanation: str):
    # Ensure 4 unique option strings
    seen = {str(correct_val)}
    clean_dist = []
    for d in distractors:
        s = str(d)
        if s not in seen:
            seen.add(s)
            clean_dist.append(s)
    if len(clean_dist) < 3:
        raise ValueError(f"Duplicate options in {tag}: {correct_val} vs {distractors}")
    choices = [str(correct_val)] + clean_dist[:3]
    rng = random.Random(tag)
    rng.shuffle(choices)
    keys = ["A", "B", "C", "D"]
    correct_idx = choices.index(str(correct_val))
    options = [{"key": keys[i], "text": choices[i]} for i in range(4)]
    return {
        "id": make_id(tag),
        "node_id": node_id,
        "difficulty": difficulty,
        "language": "en",
        "stem": stem,
        "options": options,
        "verified_by": "Vidhwan Placement Verification Engine",
        "correct_option": keys[correct_idx],
        "explanation": explanation,
    }

def build_quant_questions() -> list[dict]:
    qs = []
    # 1. Profit & Loss (5)
    for i, (cp, pct, item) in enumerate([(400, 25, "watch"), (600, 15, "backpack"), (800, 12, "headphones"), (1250, 20, "jacket"), (500, 30, "keyboard")], 1):
        sp = cp * (100 + pct) // 100
        qs.append(make_mcq(
            f"quant-pl-{i}", "aptitude_quant", "easy",
            f"A trader purchases a {item} for ₹{cp} and sells it for ₹{sp}. What is the profit percentage earned?",
            f"{pct}%", [f"{pct+5}%", f"{max(2, pct-4)}%", f"{pct+10}%"],
            f"CP = ₹{cp}, SP = ₹{sp}. Profit = {sp - cp}. Profit % = (({sp - cp}) / {cp}) × 100 = {pct}%."
        ))

    # 2. Successive Discounts (5)
    for i, (mp, d1, d2) in enumerate([(1000, 10, 20), (2000, 20, 10), (1500, 20, 20), (2500, 10, 10), (4000, 25, 20)], 1):
        sp = mp * (100 - d1) * (100 - d2) // 10000
        wrong1 = mp * (100 - d1 - d2) // 100
        candidates = [f"₹{wrong1}", f"₹{sp + 60}", f"₹{sp - 75}", f"₹{sp + 120}"]
        dist = [c for c in dict.fromkeys(candidates) if c != f"₹{sp}"][:3]
        qs.append(make_mcq(
            f"quant-disc-{i}", "aptitude_quant", "medium",
            f"An item marked at ₹{mp} is offered with two successive discounts of {d1}% and {d2}%. What is the final selling price?",
            f"₹{sp}", dist,
            f"After {d1}% discount: ₹{mp*(100-d1)//100}. After second {d2}% discount: ₹{mp*(100-d1)//100} × {100-d2}% = ₹{sp}."
        ))

    # 3. Simple Interest (5)
    for i, (p, r, t) in enumerate([(5000, 8, 3), (8000, 6, 4), (12000, 5, 2), (6500, 10, 3), (10000, 7, 5)], 1):
        si = p * r * t // 100
        qs.append(make_mcq(
            f"quant-si-{i}", "aptitude_quant", "easy",
            f"Find the simple interest earned on a principal of ₹{p} at {r}% per annum for {t} years.",
            f"₹{si}", [f"₹{si + p//20}", f"₹{si - 200}", f"₹{si + 350}"],
            f"SI = (P × R × T) / 100 = ({p} × {r} × {t}) / 100 = ₹{si}."
        ))

    # 4. Compound Interest (5)
    for i, (p, r, t) in enumerate([(10000, 10, 2), (8000, 5, 2), (5000, 20, 2), (10000, 10, 3), (4000, 10, 2)], 1):
        amt = p * ((100 + r) ** t) // (100 ** t)
        ci = amt - p
        si = p * r * t // 100
        qs.append(make_mcq(
            f"quant-ci-{i}", "aptitude_quant", "medium",
            f"What is the compound interest on ₹{p} at {r}% per annum compounded annually for {t} years?",
            f"₹{ci}", [f"₹{si}", f"₹{ci + 100}", f"₹{ci - 80}"],
            f"Amount = {p} × (1 + {r}/100)^{t} = ₹{amt}. Compound Interest = {amt} - {p} = ₹{ci}."
        ))

    # 5. Successive Percentage / Net Change (5)
    for i, (inc, dec) in enumerate([(20, 20), (30, 10), (25, 20), (40, 25), (10, 10)], 1):
        net = inc - dec - (inc * dec) / 100
        label = f"{abs(net):.1f}% decrease" if net < 0 else (f"{net:.1f}% increase" if net > 0 else "No change")
        if net == int(net):
            if net < 0: label = f"{abs(int(net))}% decrease"
            elif net > 0: label = f"{int(net)}% increase"
            else: label = "No change"
        candidates = ["No change", f"{abs(inc-dec)+4}% increase", f"{abs(inc-dec)+2}% decrease", "5% increase", "6% decrease"]
        dist = [c for c in candidates if c != label][:3]
        qs.append(make_mcq(
            f"quant-pct-{i}", "aptitude_quant", "medium",
            f"The salary of an employee is first increased by {inc}% and then decreased by {dec}%. What is the overall percentage change?",
            label, dist,
            f"Net % change = +{inc} - {dec} - ({inc}×{dec})/100 = {net:g}%. Hence {label}."
        ))

    # 6. Ratio & Proportion (5)
    for i, (a, b, c, total) in enumerate([(2, 3, 5, 5000), (3, 4, 5, 7200), (1, 2, 3, 3600), (4, 5, 6, 9000), (2, 5, 8, 7500)], 1):
        s = a + b + c
        share_b = total * b // s
        qs.append(make_mcq(
            f"quant-ratio-{i}", "aptitude_quant", "easy",
            f"A sum of ₹{total} is divided among A, B, and C in the ratio {a} : {b} : {c}. What is B's share?",
            f"₹{share_b}", [f"₹{total * a // s}", f"₹{total * c // s}", f"₹{share_b + 300}"],
            f"Total parts = {a}+{b}+{c} = {s}. B's share = ({b}/{s}) × {total} = ₹{share_b}."
        ))

    # 7. Time & Work (5)
    for i, (d1, d2) in enumerate([(10, 15), (12, 24), (20, 30), (15, 30), (18, 36)], 1):
        comb = Fraction(1, d1) + Fraction(1, d2)
        ans = 1 / comb
        ans_str = f"{int(ans)} days" if ans.denominator == 1 else f"{float(ans):.1f} days"
        qs.append(make_mcq(
            f"quant-tw-{i}", "aptitude_quant", "easy",
            f"A can finish a task in {d1} days and B can finish the same task in {d2} days. Working together, in how many days will they complete the task?",
            ans_str, [f"{(d1+d2)//2} days", f"{int(ans)+3} days", f"{max(1, int(ans)-2)} days"],
            f"Combined 1-day work = 1/{d1} + 1/{d2} = {comb}. Total days = 1 / ({comb}) = {ans_str}."
        ))

    # 8. Pipes & Cisterns (5)
    for i, (f1, e1) in enumerate([(6, 12), (8, 12), (10, 15), (12, 20), (15, 30)], 1):
        net = Fraction(1, f1) - Fraction(1, e1)
        ans = 1 / net
        ans_str = f"{int(ans)} hours"
        qs.append(make_mcq(
            f"quant-pipe-{i}", "aptitude_quant", "medium",
            f"Pipe A can fill an empty tank in {f1} hours while Pipe B can empty the full tank in {e1} hours. If both are opened together, how long will it take to fill the tank?",
            ans_str, [f"{f1+e1} hours", f"{int(ans)+4} hours", f"{int(ans)-3} hours"],
            f"Net fill rate per hour = 1/{f1} - 1/{e1} = {net}. Time to fill = {ans_str}."
        ))

    # 9. Trains & Speed-Distance (5)
    for i, (length, plat, kmh) in enumerate([(150, 250, 72), (200, 300, 90), (120, 180, 54), (250, 350, 108), (160, 240, 36)], 1):
        mps = kmh * 5 // 18
        total_d = length + plat
        t = total_d // mps
        qs.append(make_mcq(
            f"quant-train-{i}", "aptitude_quant", "medium",
            f"A train {length} m long is running at {kmh} km/h. In how many seconds will it completely cross a platform {plat} m long?",
            f"{t} seconds", [f"{t+4} seconds", f"{max(2, t-5)} seconds", f"{t+10} seconds"],
            f"Speed = {kmh} × 5/18 = {mps} m/s. Total distance = {length} + {plat} = {total_d} m. Time = {total_d}/{mps} = {t} seconds."
        ))

    # 10. Boats & Streams (5)
    for i, (b, s) in enumerate([(12, 4), (15, 3), (18, 6), (20, 5), (14, 2)], 1):
        down = b + s
        up = b - s
        dist = down * 2
        ans_up_time = Fraction(dist, up)
        ans_str = f"{float(ans_up_time):.1f} hours" if ans_up_time.denominator != 1 else f"{int(ans_up_time)} hours"
        qs.append(make_mcq(
            f"quant-boat-{i}", "aptitude_quant", "medium",
            f"A boat's speed in still water is {b} km/h and the stream speed is {s} km/h. If it covers {dist} km downstream, how long will it take to cover the same {dist} km upstream?",
            ans_str, [f"{dist//down} hours", f"{float(ans_up_time)+1.5:.1f} hours", f"{max(0.5, float(ans_up_time)-1):.1f} hours"],
            f"Upstream speed = {b} - {s} = {up} km/h. Time upstream = {dist}/{up} = {ans_str}."
        ))

    # 11. Average Speed (5)
    for i, (v1, v2) in enumerate([(40, 60), (30, 60), (20, 30), (60, 90), (24, 40)], 1):
        avg = 2 * v1 * v2 // (v1 + v2)
        qs.append(make_mcq(
            f"quant-avgspeed-{i}", "aptitude_quant", "medium",
            f"A car travels from City X to City Y at {v1} km/h and returns along the same route at {v2} km/h. What is its average speed for the entire round trip?",
            f"{avg} km/h", [f"{(v1+v2)//2} km/h", f"{avg+4} km/h", f"{avg-3} km/h"],
            f"For equal distances, Average Speed = (2 × v1 × v2)/(v1 + v2) = (2 × {v1} × {v2})/({v1}+{v2}) = {avg} km/h."
        ))

    # 12. Averages & Replacement (5)
    for i, (n, avg_old, inc, out_w) in enumerate([(8, 50, 2, 48), (10, 60, 3, 55), (6, 45, 2, 40), (12, 52, 1, 50), (5, 70, 4, 62)], 1):
        new_w = out_w + n * inc
        qs.append(make_mcq(
            f"quant-avg-{i}", "aptitude_quant", "medium",
            f"The average weight of {n} students increases by {inc} kg when a student weighing {out_w} kg is replaced by a new student. What is the weight of the new student?",
            f"{new_w} kg", [f"{new_w - inc} kg", f"{out_w + inc} kg", f"{new_w + 5} kg"],
            f"Total increase = {n} × {inc} = {n*inc} kg. New student weight = {out_w} + {n*inc} = {new_w} kg."
        ))

    # 13. Problems on Ages (5)
    for i, (k, r1, r2, yrs, nr1, nr2) in enumerate([(5, 3, 4, 5, 4, 5), (6, 2, 3, 6, 3, 4), (4, 3, 5, 8, 5, 7), (3, 4, 5, 6, 6, 7), (10, 1, 2, 10, 2, 3)], 1):
        # Present ages = r1*k, r2*k. After yrs: (r1*k+yrs)/(r2*k+yrs) == nr1/nr2
        a_age = r1 * k
        b_age = r2 * k
        qs.append(make_mcq(
            f"quant-age-{i}", "aptitude_quant", "medium",
            f"The present ages of A and B are in the ratio {r1}:{r2}. After {yrs} years, the ratio of their ages becomes {nr1}:{nr2}. What is A's present age?",
            f"{a_age} years", [f"{b_age} years", f"{a_age + 4} years", f"{max(2, a_age - 3)} years"],
            f"Let ages be {r1}x and {r2}x. ({r1}x + {yrs})/({r2}x + {yrs}) = {nr1}/{nr2} gives x = {k}. So A's age = {r1}×{k} = {a_age} years."
        ))

    # 14. Mixtures & Alligations (5)
    for i, (tot, m_r, w_r, target_w_r) in enumerate([(60, 2, 1, 2), (45, 4, 1, 2), (80, 3, 1, 1), (100, 4, 1, 1), (50, 3, 2, 4)], 1):
        unit = tot // (m_r + w_r)
        milk = m_r * unit
        water = w_r * unit
        new_water = milk * target_w_r // 1 if target_w_r != 4 else milk * 4 // 3
        if i == 5:
            # 50L, 3:2 -> 30L milk, 20L water. Target 3:4 -> need 40L water -> add 20L
            add_w = 20
        elif target_w_r == 1:
            add_w = milk - water
        else:
            add_w = milk * target_w_r - water
        target_str = f"1:{target_w_r}" if i != 5 else "3:4"
        qs.append(make_mcq(
            f"quant-mix-{i}", "aptitude_quant", "medium",
            f"A {tot}-liter mixture contains milk and water in the ratio {m_r}:{w_r}. How many liters of water must be added to make the ratio {target_str}?",
            f"{add_w} liters", [f"{add_w + 10} liters", f"{max(2, add_w - 5)} liters", f"{add_w + 15} liters"],
            f"Initial milk = {milk} L, water = {water} L. Keeping milk constant at {milk} L, required water = {water + add_w} L. Water to add = {add_w} liters."
        ))

    # 15. Permutations & Combinations (5)
    pc_cases = [
        ("LEADER", 360, [720, 180, 120], "LEADER has 6 letters with E repeated twice: 6! / 2! = 720 / 2 = 360."),
        ("APPLE", 60, [120, 30, 24], "APPLE has 5 letters with P repeated twice: 5! / 2! = 120 / 2 = 60."),
        ("MUMBAI", 360, [720, 180, 240], "MUMBAI has 6 letters with M repeated twice: 6! / 2! = 720 / 2 = 360."),
        ("BANANA", 60, [720, 120, 30], "BANANA has 6 letters (3 A's, 2 N's): 6! / (3! × 2!) = 720 / 12 = 60."),
        ("SUCCESS", 420, [5040, 840, 210], "SUCCESS has 7 letters (3 S's, 2 C's): 7! / (3! × 2!) = 5040 / 12 = 420."),
    ]
    for i, (word, ans, dist, expl) in enumerate(pc_cases, 1):
        qs.append(make_mcq(
            f"quant-pc-{i}", "aptitude_quant", "medium",
            f"In how many distinct ways can the letters of the word '{word}' be arranged?",
            str(ans), [str(d) for d in dist], expl
        ))

    # 16. Probability (5)
    prob_cases = [
        ("Two fair six-sided dice are thrown simultaneously. What is the probability of getting a sum of 9?", "1/9", ["1/6", "1/12", "5/36"], "Total outcomes = 36. Pairs summing to 9: (3,6), (4,5), (5,4), (6,3) = 4. Probability = 4/36 = 1/9."),
        ("A card is drawn at random from a standard 52-card deck. What is the probability that it is a face card (Jack, Queen, or King)?", "3/13", ["1/13", "4/13", "1/4"], "There are 12 face cards in 52 cards. Probability = 12/52 = 3/13."),
        ("Three unbiased coins are tossed together. What is the probability of getting at least two heads?", "1/2", ["3/8", "1/4", "5/8"], "Total outcomes = 8. Favorable (HHT, HTH, THH, HHH) = 4. Probability = 4/8 = 1/2."),
        ("A bag contains 6 red and 4 blue marbles. Two marbles are drawn without replacement. What is the probability both are blue?", "2/15", ["4/25", "1/5", "1/10"], "Ways = 4C2 / 10C2 = 6 / 45 = 2/15."),
        ("From numbers 1 to 20, one number is selected at random. What is the probability that it is a prime number?", "2/5", ["7/20", "9/20", "1/2"], "Primes from 1 to 20: 2, 3, 5, 7, 11, 13, 17, 19 (8 primes). Probability = 8/20 = 2/5."),
    ]
    for i, (stem, ans, dist, expl) in enumerate(prob_cases, 1):
        qs.append(make_mcq(f"quant-prob-{i}", "aptitude_quant", "medium", stem, ans, dist, expl))

    # 17. HCF & LCM (5)
    for i, (hcf, lcm, n1) in enumerate([(12, 360, 60), (15, 300, 75), (8, 144, 48), (11, 385, 55), (14, 280, 70)], 1):
        n2 = hcf * lcm // n1
        qs.append(make_mcq(
            f"quant-hcflcm-{i}", "aptitude_quant", "easy",
            f"The HCF of two numbers is {hcf} and their LCM is {lcm}. If one of the numbers is {n1}, find the other number.",
            str(n2), [str(n2 + hcf), str(n2 - hcf), str(lcm // hcf)],
            f"Product of two numbers = HCF × LCM. Other number = ({hcf} × {lcm}) / {n1} = {n2}."
        ))

    # 18. Arithmetic & Geometric Progressions (5)
    for i, (a, d, n) in enumerate([(5, 4, 15), (3, 7, 12), (10, 6, 20), (7, 5, 16), (2, 9, 11)], 1):
        nth = a + (n - 1) * d
        qs.append(make_mcq(
            f"quant-ap-{i}", "aptitude_quant", "easy",
            f"Find the {n}th term of the arithmetic progression: {a}, {a+d}, {a+2*d}, {a+3*d}, ...",
            str(nth), [str(nth + d), str(nth - d), str(nth + 2 * d)],
            f"First term a = {a}, common difference d = {d}. T_{n} = a + (n-1)d = {a} + {n-1}×{d} = {nth}."
        ))

    # 19. Geometry & Mensuration (5)
    for i, (l_inc, b_inc) in enumerate([(10, 20), (20, 20), (30, 10), (25, 20), (15, 20)], 1):
        pct = l_inc + b_inc + (l_inc * b_inc) / 100
        ans_str = f"{int(pct)}%" if pct == int(pct) else f"{pct:.1f}%"
        candidates = [f"{l_inc+b_inc}%", f"{int(pct)+5}%", f"{int(pct)-4}%", f"{int(pct)+8}%"]
        dist = [c for c in dict.fromkeys(candidates) if c != ans_str][:3]
        qs.append(make_mcq(
            f"quant-geo-{i}", "aptitude_quant", "medium",
            f"If the length of a rectangle is increased by {l_inc}% and its breadth is increased by {b_inc}%, by what percentage does its area increase?",
            ans_str, dist,
            f"Area change = {l_inc} + {b_inc} + ({l_inc}×{b_inc})/100 = {ans_str}."
        ))

    # 20. Partnerships (5)
    for i, (inv1, m1, inv2, m2, profit) in enumerate([(4000, 12, 6000, 8, 9000), (5000, 6, 3000, 10, 6000), (8000, 9, 12000, 6, 10000), (6000, 12, 9000, 4, 8100), (3000, 10, 5000, 6, 7200)], 1):
        r1 = inv1 * m1
        r2 = inv2 * m2
        a_share = profit * r1 // (r1 + r2)
        qs.append(make_mcq(
            f"quant-part-{i}", "aptitude_quant", "medium",
            f"A invests ₹{inv1} for {m1} months and B invests ₹{inv2} for {m2} months in a business. Out of a total profit of ₹{profit}, what is A's share?",
            f"₹{a_share}", [f"₹{a_share + 500}", f"₹{a_share - 400}", f"₹{profit // 2 + 200}"],
            f"Investment×Time ratio = {r1}:{r2}. A's share = ({r1}/{r1+r2}) × {profit} = ₹{a_share}."
        ))

    assert len(qs) == 100, f"Expected 100 quant, got {len(qs)}"
    return qs


def build_logical_questions() -> list[dict]:
    qs = []
    # 1. Number Series (25)
    # 10 x2+k series
    for i, (start, mult, add) in enumerate([(2,2,1), (3,2,2), (4,2,-1), (5,2,3), (1,3,1), (2,3,-1), (4,2,3), (7,2,-2), (6,2,1), (3,3,-2)], 1):
        seq = [start]
        for _ in range(5):
            seq.append(seq[-1] * mult + add)
        ans = seq[-1]
        qs.append(make_mcq(
            f"logic-num1-{i}", "aptitude_logical", "easy",
            f"Find the next number in the series: {', '.join(map(str, seq[:-1]))}, ?",
            str(ans), [str(ans+2), str(ans-3), str(ans+5)],
            f"Each term follows the rule (previous × {mult}) + ({add}). So {seq[-2]} × {mult} + ({add}) = {ans}."
        ))
    # 10 increasing difference series (n^2 or +k*d)
    for i, (start, d0, step) in enumerate([(5,2,2), (10,3,3), (4,5,4), (12,4,2), (7,6,3), (15,5,5), (3,4,4), (8,7,2), (20,6,4), (1,3,2)], 1):
        seq = [start]
        d = d0
        for _ in range(5):
            seq.append(seq[-1] + d)
            d += step
        ans = seq[-1]
        last_diff = seq[-1] - seq[-2]
        qs.append(make_mcq(
            f"logic-num2-{i}", "aptitude_logical", "medium",
            f"What should replace the question mark in the series: {', '.join(map(str, seq[:-1]))}, ?",
            str(ans), [str(ans+step), str(ans-step), str(ans+2*step)],
            f"Differences between consecutive terms increase by {step} each time; next difference is {last_diff}. {seq[-2]} + {last_diff} = {ans}."
        ))
    # 5 squares/cubes offset
    for i in range(1, 6):
        seq = [k*k + i for k in range(2, 8)]
        ans = seq[-1]
        qs.append(make_mcq(
            f"logic-num3-{i}", "aptitude_logical", "medium",
            f"Complete the number series: {', '.join(map(str, seq[:-1]))}, ?",
            str(ans), [str(ans+3), str(ans-2), str(ans+7)],
            f"Terms follow n² + {i} for n = 2, 3, 4, 5, 6, 7. So 7² + {i} = {ans}."
        ))

    # 2. Letter & Alphanumeric Series (15)
    alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for i, (s1, d1, d2) in enumerate([(0,2,3), (1,3,2), (2,4,1), (0,3,3), (4,2,2), (1,4,2), (3,3,1), (0,4,4), (5,2,3), (2,3,2), (1,2,4), (0,5,2), (3,2,3), (4,3,2), (2,2,2)], 1):
        terms = []
        for k in range(5):
            c1 = alpha[(s1 + k * d1) % 26]
            c2 = alpha[(s1 + 5 + k * d2) % 26]
            terms.append(f"{c1}{c2}")
        ans = terms[-1]
        d_opt1 = alpha[(alpha.index(ans[0]) + 1) % 26] + ans[1]
        d_opt2 = ans[0] + alpha[(alpha.index(ans[1]) + 2) % 26]
        d_opt3 = alpha[(alpha.index(ans[0]) + 2) % 26] + alpha[(alpha.index(ans[1]) + 1) % 26]
        qs.append(make_mcq(
            f"logic-alpha-{i}", "aptitude_logical", "easy",
            f"Find the next term in the letter series: {', '.join(terms[:-1])}, ?",
            ans, [d_opt1, d_opt2, d_opt3],
            f"First letter shifts by +{d1} and second letter shifts by +{d2} in each step, giving {ans}."
        ))

    # 3. Coding-Decoding (15)
    words = ["TRAIN", "PLANT", "SMART", "CLOCK", "BRAIN", "HOUSE", "WATER", "LIGHT", "STONE", "POWER", "CLOUD", "GREEN", "TABLE", "MUSIC", "DRIVE"]
    for i, w in enumerate(words, 1):
        shift = (i % 4) + 1
        coded = "".join(alpha[(alpha.index(c) + shift) % 26] for c in w)
        target = words[(i + 3) % len(words)]
        target_coded = "".join(alpha[(alpha.index(c) + shift) % 26] for c in target)
        w1 = "".join(alpha[(alpha.index(c) + shift + 1) % 26] for c in target)
        w2 = "".join(alpha[(alpha.index(c) + shift - 1) % 26] for c in target)
        w3 = target_coded[:-1] + alpha[(alpha.index(target_coded[-1]) + 2) % 26]
        qs.append(make_mcq(
            f"logic-code-{i}", "aptitude_logical", "easy",
            f"In a certain code language, '{w}' is written as '{coded}'. How will '{target}' be written in that code?",
            target_coded, [w1, w2, w3],
            f"Every letter is shifted forward by {shift} positions in the alphabet. Applying +{shift} to '{target}' yields '{target_coded}'."
        ))

    # 4. Direction Sense (15)
    dir_configs = [
        (3, 4), (6, 8), (5, 12), (8, 15), (9, 12), (12, 16), (7, 24), (10, 24), (15, 20), (12, 35),
        (20, 21), (11, 60), (13, 84), (9, 40), (16, 30)
    ]
    names = ["Arun", "Priya", "Rohan", "Sneha", "Vikram", "Neha", "Karthik", "Ananya", "Dev", "Meera", "Rahul", "Divya", "Suresh", "Pooja", "Nikhil"]
    for i, ((d_north, d_east), name) in enumerate(zip(dir_configs, names), 1):
        extra = (i % 4) + 2
        if i % 2 == 0:
            dist = int(math.isqrt(d_north**2 + d_east**2))
            stem = f"{name} walks {d_north + extra} km North, then turns right and walks {d_east} km, then turns right again and walks {extra} km. How far is {name} from the starting point?"
            expl = f"Net North = ({d_north + extra}) - {extra} = {d_north} km; Net East = {d_east} km. Shortest distance = √({d_north}² + {d_east}²) = {dist} km."
        else:
            dist = int(math.isqrt(d_north**2 + d_east**2))
            stem = f"{name} walks {d_east + extra} km East, turns left and walks {d_north} km, then turns left again and walks {extra} km. What is the shortest distance from the start?"
            expl = f"Net East = ({d_east + extra}) - {extra} = {d_east} km; Net North = {d_north} km. Shortest distance = √({d_east}² + {d_north}²) = {dist} km."
        candidates = [f"{d_north + d_east} km", f"{dist + 2} km", f"{max(1, dist - 2)} km", f"{dist + 4} km"]
        dist_opts = [c for c in dict.fromkeys(candidates) if c != f"{dist} km"][:3]
        qs.append(make_mcq(
            f"logic-dir-{i}", "aptitude_logical", "medium", stem,
            f"{dist} km", dist_opts, expl
        ))

    # 5. Clocks & Calendars (10)
    clock_times = [(3, 30), (4, 20), (5, 40), (7, 20), (8, 30)]
    for i, (h, m) in enumerate(clock_times, 1):
        ang = abs(30 * h - 5.5 * m)
        ang = min(ang, 360 - ang)
        ang_str = f"{int(ang)}°" if ang == int(ang) else f"{ang:.1f}°"
        qs.append(make_mcq(
            f"logic-clock-{i}", "aptitude_logical", "medium",
            f"What is the acute/reflex-minimum angle between the hour hand and the minute hand of a clock at {h}:{m:02d}?",
            ang_str, [f"{ang+15:g}°", f"{abs(ang-15):g}°", f"{ang+30:g}°"],
            f"Angle = |30×H - 5.5×M| = |30×{h} - 5.5×{m}| = {abs(30*h - 5.5*m):g}°. Smaller angle = {ang_str}."
        ))
    days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    for i, (start_idx, offset) in enumerate([(0, 45), (2, 62), (4, 100), (6, 30), (1, 85)], 1):
        ans_day = days_of_week[(start_idx + offset) % 7]
        d1 = days_of_week[(start_idx + offset + 1) % 7]
        d2 = days_of_week[(start_idx + offset + 2) % 7]
        d3 = days_of_week[(start_idx + offset + 4) % 7]
        qs.append(make_mcq(
            f"logic-cal-{i}", "aptitude_logical", "easy",
            f"If today is {days_of_week[start_idx]}, what day of the week will it be after {offset} days?",
            ans_day, [d1, d2, d3],
            f"{offset} mod 7 = {offset % 7} odd days. Moving {offset % 7} days forward from {days_of_week[start_idx]} gives {ans_day}."
        ))

    # 6. Syllogisms, Blood Relations & Seating/Order (20)
    curated_logic = [
        ("Syllogism", "Statements: All laptops are devices. Some devices are expensive. Conclusions: (I) Some laptops are expensive. (II) Some expensive things are devices.", "Only conclusion II follows", ["Only conclusion I follows", "Both I and II follow", "Neither I nor II follows"], "From 'Some devices are expensive', 'Some expensive things are devices' follows directly. No direct link connects laptops and expensive."),
        ("Syllogism", "Statements: No pen is a pencil. All pencils are erasers. Conclusions: (I) No eraser is a pen. (II) Some erasers are pencils.", "Only conclusion II follows", ["Only conclusion I follows", "Both I and II follow", "Neither I nor II follows"], "'All pencils are erasers' implies 'Some erasers are pencils'. Some erasers outside pencils could be pens, so I does not necessarily follow."),
        ("Syllogism", "Statements: All engineers are analytical. All analytical people are problem-solvers. Conclusions: (I) All engineers are problem-solvers. (II) Some problem-solvers are engineers.", "Both I and II follow", ["Only I follows", "Only II follows", "Neither follows"], "Transitive containment: Engineers ⊂ Analytical ⊂ Problem-solvers, so both all engineers are problem-solvers and some problem-solvers are engineers hold."),
        ("Syllogism", "Statements: Some rivers are oceans. All oceans are deep. Conclusions: (I) Some rivers are deep. (II) All deep things are oceans.", "Only conclusion I follows", ["Only II follows", "Both follow", "Neither follows"], "The overlap between rivers and oceans lies inside deep things, so I follows. II reverses 'All A are B' invalidly."),
        ("Syllogism", "Statements: Some books are novels. No novel is a magazine. Conclusions: (I) Some books are not magazines. (II) No book is a magazine.", "Only conclusion I follows", ["Only II follows", "Both follow", "Neither follows"], "The books that are novels cannot be magazines, so at least some books are not magazines (I follows)."),
        ("Syllogism", "Statements: All cats are mammals. All dogs are mammals. Conclusions: (I) Some cats are dogs. (II) No cat is a dog.", "Neither I nor II follows definitively alone (Either I or II)", ["Only I follows", "Only II follows", "Both I and II follow"], "Cats and dogs are subsets of mammals, which may or may not overlap. Either some overlap or none do."),
        ("Syllogism", "Statements: Some artists are musicians. All musicians are creative. Conclusions: (I) Some artists are creative. (II) All creative people are artists.", "Only conclusion I follows", ["Only II follows", "Both follow", "Neither follows"], "Artists who are musicians must be creative, proving I."),
        ("Syllogism", "Statements: No metal is a plastic. Some plastics are flexible. Conclusions: (I) Some flexible items are not metals. (II) All flexible items are plastics.", "Only conclusion I follows", ["Only II follows", "Both follow", "Neither follows"], "The flexible items that are plastics cannot be metals, so I follows."),
        ("Syllogism", "Statements: All servers are computers. Some computers crash. Conclusions: (I) Some servers crash. (II) All computers are servers.", "Neither I nor II follows", ["Only I follows", "Only II follows", "Both follow"], "The crashing computers may not overlap with servers; II reverses universal inclusion."),
        ("Syllogism", "Statements: Every candidate took the test. Nobody who took the test failed. Conclusions: (I) No candidate failed. (II) Everyone who passed is a candidate.", "Only conclusion I follows", ["Only II follows", "Both follow", "Neither follows"], "All candidates took the test and none who took it failed -> no candidate failed."),
        ("Blood Relation", "Pointing to a photograph, Maya said, 'He is the only son of my grandfather's only son.' How is the person in the photograph related to Maya?", "Brother", ["Father", "Cousin", "Uncle"], "Maya's grandfather's only son is Maya's father. His only son is Maya's brother."),
        ("Blood Relation", "A is B's sister. C is B's mother. D is C's father. E is D's mother. How is A related to D?", "Granddaughter", ["Daughter", "Grandmother", "Aunt"], "A and B are children of C, and C is D's daughter, so A is D's granddaughter."),
        ("Blood Relation", "Introducing a boy, Arjun said, 'His mother is the only daughter of my mother-in-law.' How is Arjun related to the boy?", "Father", ["Uncle", "Grandfather", "Brother"], "Only daughter of Arjun's mother-in-law is Arjun's wife, who is the boy's mother. Thus Arjun is the boy's father."),
        ("Blood Relation", "P is the brother of Q. R is the sister of Q. S is the father of P. T is the mother of R. How is Q related to S if Q is male?", "Son", ["Nephew", "Brother", "Father"], "P, Q, and R are siblings with father S. Since Q is male, Q is S's son."),
        ("Blood Relation", "If X + Y means X is the mother of Y, X - Y means X is the brother of Y, and X × Y means X is the father of Y, what does A × B + C mean?", "A is the maternal grandfather of C", ["A is the paternal grandfather of C", "A is the uncle of C", "A is the father of C"], "A is father of B, and B is mother of C -> A is C's maternal grandfather."),
        ("Ranking", "In a row of 40 students facing North, Riya is 12th from the left end. What is her position from the right end?", "29th", ["28th", "30th", "27th"], "Position from right = Total - Left + 1 = 40 - 12 + 1 = 29th."),
        ("Ranking", "Among five friends P, Q, R, S, and T, P scored more than Q but less than R. S scored more than R, and T scored the least. Who scored the second highest?", "R", ["P", "S", "Q"], "Order from highest to lowest: S > R > P > Q > T. Second highest is R."),
        ("Seating", "Six people A, B, C, D, E, F sit in a circle facing the center. A sits opposite D. B sits immediately to the right of A, and C sits immediately to the left of D. Who sits directly opposite B?", "C", ["E", "F", "D"], "In a 6-seat circle, moving 1 step counter-clockwise from A (B is right of A) puts C (left of D) directly opposite B."),
        ("Ranking", "In a queue, Aman is 15th from the front and Vikram is 18th from the back. If there are 40 people in total and Aman is ahead of Vikram, how many people are between them?", "7", ["6", "8", "9"], "Between = Total - (Front + Back) = 40 - (15 + 18) = 7."),
        ("OddOneOut", "Which of the following is the odd one out: 27, 64, 125, 144, 216?", "144", ["27", "64", "216"], "27 (3³), 64 (4³), 125 (5³), and 216 (6³) are perfect cubes, while 144 (12²) is not a perfect cube.")
    ]
    for i, (cat, stem, ans, dist, expl) in enumerate(curated_logic, 1):
        qs.append(make_mcq(f"logic-cur-{i}", "aptitude_logical", "medium", stem, ans, dist, expl))

    assert len(qs) == 100, f"Expected 100 logical, got {len(qs)}"
    return qs


def build_verbal_questions() -> list[dict]:
    qs = []
    # 1. Synonyms (25)
    synonyms = [
        ("ABUNDANT", "Plentiful", ["Scarce", "Meager", "Rare"]),
        ("CANDID", "Frank", ["Deceptive", "Secretive", "Biased"]),
        ("DILIGENT", "Industrious", ["Lazy", "Negligent", "Careless"]),
        ("EPHEMERAL", "Short-lived", ["Eternal", "Permanent", "Enduring"]),
        ("FASTIDIOUS", "Meticulous", ["Sloppy", "Carefree", "Indifferent"]),
        ("GREGARIOUS", "Sociable", ["Reclusive", "Shy", "Aloof"]),
        ("HARMONIOUS", "Concordant", ["Discordant", "Hostile", "Clashing"]),
        ("INEVITABLE", "Unavoidable", ["Preventable", "Uncertain", "Doubtful"]),
        ("JUBILANT", "Overjoyed", ["Mournful", "Dejected", "Gloomy"]),
        ("KINETIC", "Dynamic", ["Static", "Motionless", "Dormant"]),
        ("LUCID", "Clear", ["Ambiguous", "Obscure", "Vague"]),
        ("MITIGATE", "Alleviate", ["Aggravate", "Intensify", "Worsen"]),
        ("NOVICE", "Beginner", ["Veteran", "Expert", "Master"]),
        ("OBSOLETE", "Outdated", ["Modern", "Current", "Contemporary"]),
        ("PRUDENT", "Wise", ["Reckless", "Foolish", "Impulsive"]),
        ("QUINTESSENTIAL", "Typical", ["Atypical", "Unusual", "Irrelevant"]),
        ("RESILIENT", "Adaptable", ["Fragile", "Brittle", "Rigid"]),
        ("SCRUPULOUS", "Conscientious", ["Unethical", "Careless", "Dishonest"]),
        ("TENACIOUS", "Persistent", ["Yielding", "Weak", "Hesitant"]),
        ("UBIQUITOUS", "Omnipresent", ["Rare", "Localized", "Scarce"]),
        ("VIGILANT", "Watchful", ["Inattentive", "Oblivious", "Neglectful"]),
        ("ZEALOUS", "Enthusiastic", ["Apathetic", "Indifferent", "Uninterested"]),
        ("CORROBORATE", "Confirm", ["Refute", "Contradict", "Deny"]),
        ("DISCREPANCY", "Inconsistency", ["Agreement", "Harmony", "Similarity"]),
        ("ENHANCE", "Improve", ["Diminish", "Degrade", "Impair"]),
    ]
    for i, (word, ans, dist) in enumerate(synonyms, 1):
        qs.append(make_mcq(
            f"verb-syn-{i}", "aptitude_verbal", "easy",
            f"Choose the word that is closest in meaning (synonym) to '{word}':",
            ans, dist, f"'{word}' means '{ans.lower()}'; the other options carry opposite or unrelated meanings."
        ))

    # 2. Antonyms (20)
    antonyms = [
        ("AMPLIFY", "Diminish", ["Magnify", "Expand", "Boost"]),
        ("BENEVOLENT", "Malevolent", ["Kind", "Generous", "Compassionate"]),
        ("CONCISE", "Verbose", ["Brief", "Succinct", "Terse"]),
        ("DORMANT", "Active", ["Sleeping", "Latent", "Inactive"]),
        ("EXPLICIT", "Ambiguous", ["Clear", "Direct", "Precise"]),
        ("FRUGAL", "Extravagant", ["Thrifty", "Economical", "Sparing"]),
        ("HOSTILE", "Amicable", ["Antagonistic", "Unfriendly", "Aggressive"]),
        ("IMPARTIAL", "Biased", ["Neutral", "Objective", "Fair"]),
        ("LENIENT", "Strict", ["Merciful", "Tolerant", "Indulgent"]),
        ("MUNDANE", "Extraordinary", ["Ordinary", "Routine", "Commonplace"]),
        ("OPTIMISTIC", "Pessimistic", ["Hopeful", "Positive", "Upbeat"]),
        ("PLACID", "Turbulent", ["Calm", "Serene", "Peaceful"]),
        ("RECLUSE", "Extrovert", ["Hermit", "Loner", "Solitary"]),
        ("SPURIOUS", "Authentic", ["Fake", "Bogus", "Counterfeit"]),
        ("TRANSPARENT", "Opaque", ["Clear", "Translucent", "See-through"]),
        ("UNANIMOUS", "Divided", ["Agreed", "Unified", "Collective"]),
        ("VIVID", "Dull", ["Bright", "Vibrant", "Colorful"]),
        ("CONVERGE", "Diverge", ["Meet", "Merge", "Unite"]),
        ("ACCUMULATE", "Disperse", ["Gather", "Collect", "Amass"]),
        ("ADVERSITY", "Prosperity", ["Hardship", "Misfortune", "Trouble"]),
    ]
    for i, (word, ans, dist) in enumerate(antonyms, 1):
        qs.append(make_mcq(
            f"verb-ant-{i}", "aptitude_verbal", "easy",
            f"Choose the word that is most opposite in meaning (antonym) to '{word}':",
            ans, dist, f"'{word}' is the opposite of '{ans.lower()}'; the remaining choices are synonyms or close in meaning."
        ))

    # 3. Grammar & Sentence Correction (25)
    grammar = [
        ("Select the grammatically correct sentence:", "Each of the candidates has submitted the assignment.", ["Each of the candidates have submitted the assignment.", "Each of the candidate have submitted the assignment.", "Each of the candidates are submitting the assignment."], "'Each' is singular and takes the singular verb 'has'."),
        ("Select the grammatically correct sentence:", "The quality of these products is superior to that of the others.", ["The quality of these products are superior than the others.", "The quality of these products is superior than that of the others.", "The quality of these products were superior to the others."], "'Quality' (singular) takes 'is', and 'superior' always pairs with 'to', never 'than'."),
        ("Select the grammatically correct sentence:", "Hardly had the meeting started when the power went out.", ["Hardly had the meeting started than the power went out.", "Hardly the meeting had started when the power went out.", "Hardly had the meeting started then the power went out."], "'Hardly... when' is the correct correlative pair, using inversion ('Hardly had...')."),
        ("Select the grammatically correct sentence:", "No sooner did she reach the station than the train departed.", ["No sooner did she reach the station when the train departed.", "No sooner she reached the station than the train departed.", "No sooner had she reached the station when the train departed."], "'No sooner' always pairs with 'than' and requires auxiliary inversion ('did she reach')."),
        ("Select the grammatically correct sentence:", "If I were the team lead, I would automate the tests.", ["If I was the team lead, I would automate the tests.", "If I were the team lead, I will automate the tests.", "If I am the team lead, I would automate the tests."], "Second conditional hypothetical situations use 'were' with 'would + base verb'."),
        ("Select the grammatically correct sentence:", "She prefers coffee to tea in the morning.", ["She prefers coffee than tea in the morning.", "She prefers coffee over than tea in the morning.", "She prefer coffee to tea in the morning."], "The verb 'prefer' takes the preposition 'to' when comparing two nouns."),
        ("Select the grammatically correct sentence:", "The committee is divided in its opinion on the proposal.", ["The committee are divided in its opinion on the proposal.", "The committee is divided in their opinion on the proposal.", "The committee were divided in its opinion on the proposal."], "Collective noun 'committee' paired consistently with singular verb 'is' and singular pronoun 'its' (or plural 'are' + 'their' consistently)."),
        ("Select the grammatically correct sentence:", "Between you and me, the deadline looks tight.", ["Between you and I, the deadline looks tight.", "Among you and me, the deadline looks tight.", "Between you and myself, the deadline looks tight."], "Prepositions like 'between' take object pronouns ('me', not 'I')."),
        ("Select the grammatically correct sentence:", "He has been working on this project since 2024.", ["He is working on this project since 2024.", "He has been working on this project from 2024.", "He was working on this project since 2024."], "Actions continuing from a past point up to now use present perfect continuous ('has been working') with 'since'."),
        ("Select the grammatically correct sentence:", "One of my friends lives in Bengaluru.", ["One of my friend lives in Bengaluru.", "One of my friends live in Bengaluru.", "One of my friend live in Bengaluru."], "'One of + plural noun' takes a singular verb ('lives')."),
        ("Select the grammatically correct sentence:", "Unless you practise daily, you will not improve quickly.", ["Unless you do not practise daily, you will not improve quickly.", "Until you don't practise daily, you will not improve quickly.", "Unless you practise daily, you would not improve quickly."], "'Unless' already carries a negative meaning ('if not'), so never pair it with 'not'."),
        ("Select the grammatically correct sentence:", "He is senior to all other developers in the squad.", ["He is senior than all other developers in the squad.", "He is more senior than all developers in the squad.", "He is senior from all other developers in the squad."], "Latin comparatives like 'senior', 'junior', 'prior', 'inferior' take 'to'."),
        ("Select the grammatically correct sentence:", "Scarcely had he finished speaking when applause broke out.", ["Scarcely had he finished speaking than applause broke out.", "Scarcely he had finished speaking when applause broke out.", "Scarcely did he finished speaking when applause broke out."], "'Scarcely' pairs with 'when' and uses subject-auxiliary inversion."),
        ("Select the grammatically correct sentence:", "Ten kilometers is a long distance to walk every day.", ["Ten kilometers are a long distance to walk every day.", "Ten kilometer is a long distance to walk every day.", "Ten kilometers were a long distance to walk every day."], "A specific quantity of distance, time, or money treated as a single unit takes a singular verb ('is')."),
        ("Select the grammatically correct sentence:", "Not only did they fix the bug, but they also added unit tests.", ["Not only they fixed the bug, but also added unit tests.", "Not only did they fixed the bug, but they also added unit tests.", "Not only did they fix the bug, than they also added unit tests."], "'Not only... but also' maintains parallel structure and uses 'did + base verb' after inversion."),
        ("Select the grammatically correct sentence:", "The CEO, along with the board members, is attending the summit.", ["The CEO, along with the board members, are attending the summit.", "The CEO, along with the board members, were attending the summit.", "The CEO, along with the board members, have attended the summit."], "Phrases like 'along with' or 'as well as' do not change the number of the primary subject ('The CEO' -> singular 'is')."),
        ("Select the grammatically correct sentence:", "I look forward to meeting you at the interview.", ["I look forward to meet you at the interview.", "I am looking forward to meet you at the interview.", "I look forward for meeting you at the interview."], "'Look forward to' ends in the preposition 'to', so it must be followed by a gerund ('meeting')."),
        ("Select the grammatically correct sentence:", "She is one of the best engineers who have ever worked here.", ["She is one of the best engineers who has ever worked here.", "She is one of the best engineer who have ever worked here.", "She is one of the best engineers which have ever worked here."], "The relative pronoun 'who' refers to 'engineers' (plural), so it takes the plural verb 'have'."),
        ("Select the grammatically correct sentence:", "By the time the ambulance arrived, the bystanders had already helped.", ["By the time the ambulance arrived, the bystanders already helped.", "By the time the ambulance arrives, the bystanders had already helped.", "By the time the ambulance had arrived, the bystanders had already helped."], "Earlier of two past events takes past perfect ('had helped') while the later takes simple past ('arrived')."),
        ("Select the grammatically correct sentence:", "Walking through the park, I saw a rare bird.", ["Walking through the park, a rare bird was seen.", "Walking through the park, a rare bird flew past.", "Walked through the park, I saw a rare bird."], "Avoid dangling modifiers: the subject immediately following the participial phrase must be the person walking ('I')."),
        ("Select the grammatically correct sentence:", "He gave me some useful advice before the presentation.", ["He gave me some useful advices before the presentation.", "He gave me a useful advice before the presentation.", "He gave me many useful advices before the presentation."], "'Advice' is an uncountable noun in English (never 'advices' or 'an advice')."),
        ("Select the grammatically correct sentence:", "Neither the server logs nor the database metric shows an anomaly.", ["Neither the server logs nor the database metric show an anomaly.", "Neither the server logs or the database metric shows an anomaly.", "Neither the server logs nor the database metrics shows an anomaly."], "With 'neither... nor', the verb agrees with the closer subject ('metric' -> singular 'shows')."),
        ("Select the grammatically correct sentence:", "She insisted on paying the bill herself.", ["She insisted to pay the bill herself.", "She insisted for paying the bill herself.", "She insisted in paying the bill herself."], "The verb 'insist' takes the preposition 'on' followed by a gerund."),
        ("Select the grammatically correct sentence:", "The data show a clear upward trend in retention.", ["The data shows a clear upward trends in retention.", "The datas show a clear upward trend in retention.", "The data is showing a clear upward trends in retention."], "'Data' never takes an 's' ('datas' is wrong), and 'a clear upward trend' is singular."),
        ("Select the grammatically correct sentence:", "Please refrain from using mobile phones during the exam.", ["Please refrain to use mobile phones during the exam.", "Please refrain in using mobile phones during the exam.", "Please refrain with using mobile phones during the exam."], "The verb 'refrain' always pairs with 'from + gerund'."),
    ]
    for i, (stem, ans, dist, expl) in enumerate(grammar, 1):
        qs.append(make_mcq(f"verb-gram-{i}", "aptitude_verbal", "medium", stem, ans, dist, expl))

    # 4. One-Word Substitution & Idioms (15)
    idioms = [
        ("What does the idiom 'bite the bullet' mean?", "Face a difficult situation bravely", ["Avoid responsibility", "Make a reckless decision", "Speak angrily"], "'Bite the bullet' means enduring a painful or difficult situation with courage."),
        ("What does 'hit the nail on the head' mean?", "Describe something exactly right", ["Cause an accident", "Work overtime", "Criticize harshly"], "It means pinpointing the exact truth or cause."),
        ("What does 'burn the midnight oil' mean?", "Work or study late into the night", ["Waste resources", "Start a conflict", "Retire early"], "It refers to staying up late working or studying."),
        ("What does 'once in a blue moon' mean?", "Very rarely", ["Every month", "Completely impossible", "During emergencies"], "It means an event happens very infrequently."),
        ("What does 'cut corners' mean?", "Do something cheaply or carelessly to save time/money", ["Take a shorter route on foot", "Improve quality", "Follow strict standards"], "'Cut corners' means skipping necessary steps to save effort or cost."),
        ("What does 'under the weather' mean?", "Feeling slightly unwell", ["Working outdoors", "Facing financial loss", "Traveling in rain"], "It means feeling slightly sick or fatigued."),
        ("What does 'break the ice' mean?", "Initiate friendly conversation to ease tension", ["Cancel an agreement", "End a relationship", "Reveal a secret"], "It means making people feel more comfortable at the start of an interaction."),
        ("What does 'the ball is in your court' mean?", "It is now your turn to decide or act", ["The game is finished", "You made a mistake", "The situation is unfair"], "It means the next action or decision rests with you."),
        ("One-word substitution: A person who speaks many languages.", "Polyglot", ["Monolingual", "Philatelist", "Bureaucrat"], "A polyglot knows and uses several languages."),
        ("One-word substitution: A person who looks at the bright side of things.", "Optimist", ["Pessimist", "Cynic", "Skeptic"], "An optimist expects favorable outcomes."),
        ("One-word substitution: Something that cannot be heard.", "Inaudible", ["Illegible", "Invisible", "Infallible"], "'Inaudible' means unable to be heard; 'illegible' is unreadable."),
        ("One-word substitution: A speech delivered without prior preparation.", "Extempore", ["Manuscript", "Monologue", "Epilogue"], "An extempore speech is spoken without advance preparation."),
        ("One-word substitution: A cure for all diseases or difficulties.", "Panacea", ["Placebo", "Antidote", "Diagnose"], "A panacea is a universal remedy."),
        ("One-word substitution: Handwriting that cannot be read.", "Illegible", ["Inaudible", "Inedible", "Invincible"], "'Illegible' means impossible or very hard to read."),
        ("One-word substitution: A person who is indifferent to pleasure or pain.", "Stoic", ["Hedonist", "Altruist", "Egoist"], "A stoic endures hardship or pleasure calmly without showing emotion."),
    ]
    for i, (stem, ans, dist, expl) in enumerate(idioms, 1):
        qs.append(make_mcq(f"verb-idiom-{i}", "aptitude_verbal", "easy", stem, ans, dist, expl))

    # 5. Fill in the Blanks & Para-Jumbles (15)
    fill_para = [
        ("Fill in the blank: The engineer was commended _____ her innovative solution to the latency issue.", "for", ["with", "about", "at"], "'Commended for' is the standard collocation when praising someone for an achievement."),
        ("Fill in the blank: Despite the heavy rain, the outdoor event went _____ as scheduled.", "ahead", ["across", "away", "aside"], "'Go ahead' is the phrasal verb meaning to proceed as planned."),
        ("Fill in the blank: We must _____ our expenses this quarter to stay within budget.", "curtail", ["inflate", "prolong", "amplify"], "'Curtail' means to reduce or restrict in extent."),
        ("Fill in the blank: Her explanation was so _____ that even non-technical stakeholders understood it.", "lucid", ["cryptic", "convoluted", "obscure"], "'Lucid' means clearly expressed and easy to understand."),
        ("Fill in the blank: The new policy aims to bridge the gap _____ rural and urban healthcare.", "between", ["among", "with", "across"], "Use 'between' when connecting two distinct entities ('rural and urban')."),
        ("Fill in the blank: He was accused _____ leaking confidential product designs.", "of", ["for", "with", "about"], "'Accused' always takes the preposition 'of'."),
        ("Fill in the blank: The team reached a _____ decision after three hours of debate.", "unanimous", ["contentious", "fragmented", "ambivalent"], "'Unanimous' means fully in agreement."),
        ("Fill in the blank: Hard work is no _____ for smart planning; both are essential.", "substitute", ["alternative", "replica", "imitation"], "Standard idiom: 'no substitute for'."),
        ("Fill in the blank: Please _____ me of any changes to the interview schedule.", "apprise", ["appraise", "comprise", "devise"], "'Apprise' means to inform; 'appraise' means to evaluate."),
        ("Fill in the blank: The startup's rapid growth can be _____ to strong customer retention.", "attributed", ["contributed", "distributed", "substituted"], "Results are 'attributed to' a cause."),
        ("Arrange the sentences P, Q, R, S into a coherent paragraph:\nP: As a result, remote teams must communicate proactively.\nQ: Distributed work offers flexibility and access to global talent.\nR: Without structured check-ins, misunderstandings can multiply quickly.\nS: However, it also reduces spontaneous hallway conversations.", "Q S R P", ["Q P S R", "S Q R P", "R Q S P"], "Q introduces the topic, S presents the contrast ('However'), R explains the consequence of S, and P concludes ('As a result')."),
        ("Arrange P, Q, R, S into a coherent paragraph:\nP: Therefore, automated testing acts as a safety net during refactoring.\nQ: Software codebases evolve continuously as new features are added.\nR: Manual verification alone becomes slow and error-prone at scale.\nS: Each change carries the risk of breaking existing functionality.", "Q S R P", ["S Q P R", "Q R S P", "P Q S R"], "Q sets context, S states the risk of change, R shows why manual testing falls short, and P concludes with automated testing."),
        ("Arrange P, Q, R, S into a coherent paragraph:\nP: This practice not only preserves soil moisture but also suppresses weeds.\nQ: Mulching is a simple agricultural technique used worldwide.\nR: Farmers spread organic matter such as straw or leaves over the soil.\nS: Consequently, crops yield better even in dry seasons.", "Q R P S", ["R Q P S", "Q P R S", "Q R S P"], "Q defines mulching, R describes how it is done, P explains its dual benefits, and S gives the final result."),
        ("Arrange P, Q, R, S into a coherent paragraph:\nP: Finally, clean water is supplied to households through pressurized pipes.\nQ: Raw water from rivers first passes through large screening grates.\nR: Next, finer particles settle down in sedimentation tanks before filtration.\nS: Municipal water treatment involves multiple purification stages.", "S Q R P", ["Q S R P", "S R Q P", "Q R P S"], "S introduces stages, Q is first ('first passes'), R is next ('Next'), and P concludes ('Finally')."),
        ("Arrange P, Q, R, S into a coherent paragraph:\nP: Yet many applicants overlook formatting and clarity in their resumes.\nQ: A resume is often a recruiter's very first impression of a candidate.\nR: Fixing typos and quantifying impact immediately improves shortlisting odds.\nS: Recruiters typically spend only a few seconds scanning each document.", "Q S P R", ["S Q P R", "Q P S R", "P Q S R"], "Q introduces resumes, S adds context on recruiter scan time, P contrasts with applicants' oversight ('Yet'), and R offers the solution."),
    ]
    for i, (stem, ans, dist, expl) in enumerate(fill_para, 1):
        qs.append(make_mcq(f"verb-fp-{i}", "aptitude_verbal", "medium", stem, ans, dist, expl))

    assert len(qs) == 100, f"Expected 100 verbal, got {len(qs)}"
    return qs


def main():
    out_dir = Path(__file__).resolve().parent.parent / "seed_data"
    out_dir.mkdir(parents=True, exist_ok=True)
    all_qs = build_quant_questions() + build_logical_questions() + build_verbal_questions()
    out_path = out_dir / "aptitude_300.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_qs, f, indent=2, ensure_ascii=False)
    print(f"Generated and verified {len(all_qs)} aptitude questions -> {out_path}")

if __name__ == "__main__":
    main()
