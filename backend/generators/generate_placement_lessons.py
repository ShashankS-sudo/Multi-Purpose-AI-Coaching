"""
Generate and verify 20 original W3Schools-style Placement Lesson Cards
(2 per taxonomy node across all 10 Pack 1 nodes) into backend/seed_data/placement_lessons.json.
Every Python runnable snippet is executed during generation to verify stdout cleanly.
"""
from __future__ import annotations

import json
import subprocess
import sys
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = BASE_DIR / "seed_data" / "placement_lessons.json"
NS_LESSON = uuid.UUID("e5f6a7b8-c9d0-4123-89ab-0123456789ef")


def _verify_python_snippet(code: str, stdin_data: str) -> str:
    proc = subprocess.run(
        [sys.executable, "-c", code],
        input=stdin_data,
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    return proc.stdout.strip()


def _lesson(
    node_id: str,
    title: str,
    level: str,
    summary: str,
    key_points: list[str],
    common_trap: str,
    try_it: dict | None,
    checks: list[dict],
) -> dict:
    content_lines = [
        f"## {title}",
        "",
        summary.strip(),
        "",
        "### Key Concepts & Formulas",
        *[f"- {kp}" for kp in key_points],
        "",
        f"### Common Trap\n{common_trap.strip()}",
    ]
    if try_it and try_it.get("python"):
        verified_out = _verify_python_snippet(try_it["python"], try_it.get("stdin", ""))
        assert verified_out == try_it["expected_output"].strip(), (
            f"Snippet output mismatch in '{title}': expected {try_it['expected_output']!r}, got {verified_out!r}"
        )

    for ck in checks:
        assert ck["correct_option"] in ("A", "B", "C", "D")
        assert len(ck["options"]) == 4

    return {
        "id": str(uuid.uuid5(NS_LESSON, f"{node_id}::{title}")),
        "node_id": node_id,
        "level": level,
        "language": "en",
        "title": title,
        "content": "\n".join(content_lines),
        "try_it_code": try_it or {},
        "check_questions": checks,
    }


def build_lessons() -> list[dict]:
    lessons = [
        # 1. aptitude_quant (2)
        _lesson(
            "aptitude_quant",
            "Percentages, Profit & Loss Shortcuts",
            "Core",
            "Master fraction-to-percentage equivalents and successive percentage changes to solve placement quant questions in under 30 seconds.",
            [
                "Fraction shortcuts: 1/6 = 16.67%, 1/7 = 14.28%, 1/8 = 12.5%, 1/9 = 11.11%.",
                "Successive % change of a% then b%: net % = a + b + (a * b) / 100.",
                "If price rises by r%, reduce consumption by r / (100 + r) * 100% to keep spend fixed.",
                "Profit% and Loss% are ALWAYS calculated on Cost Price (CP) unless explicitly stated otherwise.",
            ],
            "Increase by 20% then decrease by 20% is NOT 0% — net change is 20 - 20 - (400/100) = -4%.",
            {
                "default_lang": "python",
                "stdin": "1000 20 -20\n",
                "expected_output": "Final value: 960.00 (Net -4.00%)",
                "python": (
                    "base, a, b = map(float, input().split())\n"
                    "final = base * (1 + a / 100) * (1 + b / 100)\n"
                    "net = a + b + (a * b) / 100\n"
                    "print(f'Final value: {final:.2f} (Net {net:.2f}%)')\n"
                ),
            },
            [
                {
                    "stem": "A shopkeeper increases an item's price by 25% and then offers a 20% discount. What is the net gain or loss %?",
                    "options": {"A": "5% gain", "B": "0% (no profit, no loss)", "C": "5% loss", "D": "4% loss"},
                    "correct_option": "B",
                    "explanation": "Net = 25 - 20 + (25 * -20)/100 = 5 - 5 = 0%.",
                },
                {
                    "stem": "If selling price of 12 pens equals cost price of 15 pens, what is the profit percentage?",
                    "options": {"A": "20%", "B": "25%", "C": "30%", "D": "15%"},
                    "correct_option": "B",
                    "explanation": "Profit = 3 pens on CP of 12 pens -> (3/12)*100 = 25%.",
                },
            ],
        ),
        _lesson(
            "aptitude_quant",
            "Time, Speed, Distance & Ratios",
            "Core",
            "Avoid average-speed traps and solve trains, boats, and work-rate ratios reliably with unit conversions.",
            [
                "km/h to m/s: multiply by 5/18; m/s to km/h: multiply by 18/5.",
                "Equal distance covered at speeds u and v -> Average Speed = 2*u*v / (u + v) (harmonic mean).",
                "Trains crossing: same direction subtracts speeds |u - v|; opposite direction adds speeds (u + v).",
                "Time & Work: if A takes x days and B takes y days, together = (x*y)/(x + y) days.",
            ],
            "Do NOT average speeds as (u + v)/2 when distances are equal — always use 2uv/(u+v).",
            {
                "default_lang": "python",
                "stdin": "40 60\n",
                "expected_output": "Average speed: 48.00 km/h",
                "python": (
                    "u, v = map(float, input().split())\n"
                    "avg = (2 * u * v) / (u + v)\n"
                    "print(f'Average speed: {avg:.2f} km/h')\n"
                ),
            },
            [
                {
                    "stem": "A train travels from A to B at 30 km/h and returns at 60 km/h. What is its average speed for the round trip?",
                    "options": {"A": "45 km/h", "B": "40 km/h", "C": "42 km/h", "D": "50 km/h"},
                    "correct_option": "B",
                    "explanation": "Harmonic mean: (2 * 30 * 60) / (30 + 60) = 3600 / 90 = 40 km/h.",
                },
                {
                    "stem": "Convert 72 km/h into m/s.",
                    "options": {"A": "18 m/s", "B": "20 m/s", "C": "22 m/s", "D": "25 m/s"},
                    "correct_option": "B",
                    "explanation": "72 * (5 / 18) = 4 * 5 = 20 m/s.",
                },
            ],
        ),
        # 2. aptitude_logical (2)
        _lesson(
            "aptitude_logical",
            "Number Series & Syllogism Venn Rules",
            "Core",
            "Identify multi-level difference progressions quickly and test syllogism conclusions using standard minimal Venn diagrams.",
            [
                "First compute first-order differences d1; if irregular, check second-order differences d2 or alternating sequences.",
                "Common series multipliers: *n +- k, squares +- k (n^2 - 1), cubes +- n, or prime steps.",
                "Syllogisms: 'Some A are B' NEVER implies 'Some A are not B'.",
                "'Some' + 'No' conclusions form a complementary Either/Or pair only when both statements individually fail certainty.",
            ],
            "Never assume unstated 'All B are A' from 'All A are B' — always draw the overlapping subset case too.",
            {
                "default_lang": "python",
                "stdin": "2 6 12 20 30\n",
                "expected_output": "Next term: 42 (diffs: [4, 6, 8, 10])",
                "python": (
                    "nums = list(map(int, input().split()))\n"
                    "diffs = [nums[i+1] - nums[i] for i in range(len(nums) - 1)]\n"
                    "step = diffs[-1] + (diffs[-1] - diffs[-2])\n"
                    "print(f'Next term: {nums[-1] + step} (diffs: {diffs})')\n"
                ),
            },
            [
                {
                    "stem": "Find the next number in the series: 3, 9, 19, 33, 51, ?",
                    "options": {"A": "69", "B": "73", "C": "75", "D": "71"},
                    "correct_option": "B",
                    "explanation": "Differences are +6, +10, +14, +18 (+4 each step), so next diff is +22 -> 51 + 22 = 73.",
                },
                {
                    "stem": "Statements: All laptops are devices. Some devices are tablets. Valid conclusion?",
                    "options": {"A": "All tablets are laptops", "B": "Some laptops are tablets", "C": "No laptop is a tablet", "D": "None necessarily follows"},
                    "correct_option": "D",
                    "explanation": "Middle term 'devices' is undistributed in both uses, so tablets need not overlap laptops.",
                },
            ],
        ),
        _lesson(
            "aptitude_logical",
            "Seating Arrangements & Blood Relations",
            "Core",
            "Eliminate backtracking in logical puzzles by locking definite negative clues and fixing a reference direction first.",
            [
                "Circular facing center: Left = clockwise, Right = counter-clockwise; facing outward reverses both.",
                "Always place fixed opposite/definite seats first before branching conditional pairs.",
                "Blood relations: decode equations backwards from right to left or represent generation levels (+1 parent, 0 sibling/spouse, -1 child).",
                "Check gender explicitly — 'A is B's sibling' or 'C is parent of D' leaves A/C's gender unknown unless stated.",
            ],
            "Assuming someone's gender from a name or unstated role is the #1 cause of wrong blood-relation answers.",
            {},
            [
                {
                    "stem": "Pointing to a photo, Riya says, 'He is the only son of my mother's father.' Who is in the photo?",
                    "options": {"A": "Riya's brother", "B": "Riya's uncle", "C": "Riya's father", "D": "Riya's cousin"},
                    "correct_option": "B",
                    "explanation": "Mother's father is maternal grandfather; his only son is mother's brother (maternal uncle).",
                },
                {
                    "stem": "Six people sit facing the center around a circle. Who sits clockwise adjacent to X?",
                    "options": {"A": "Immediate right of X", "B": "Immediate left of X", "C": "Opposite X", "D": "Two seats right"},
                    "correct_option": "B",
                    "explanation": "When facing inward toward the circle center, moving left goes clockwise.",
                },
            ],
        ),
        # 3. aptitude_verbal (2)
        _lesson(
            "aptitude_verbal",
            "Subject-Verb Agreement & Sentence Correction",
            "Core",
            "Spot subtle agreement errors around indefinite pronouns, correlative conjunctions, and intervening prepositional phrases.",
            [
                "Match the verb to the TRUE subject, ignoring words inside 'along with', 'as well as', or 'of ...' phrases.",
                "'Neither A nor B' / 'Either A or B' agrees with the CLOSER noun B.",
                "Each, everyone, anyone, nobody, and 'the number of + plural' always take SINGULAR verbs.",
                "'A number of students' takes a PLURAL verb; 'The number of students' takes a SINGULAR verb.",
            ],
            "Seeing a plural noun right before the verb (e.g., 'One of the engineers ARE') tricks students into choosing plural instead of singular 'IS'.",
            {},
            [
                {
                    "stem": "Choose the grammatically correct sentence:",
                    "options": {
                        "A": "Neither the manager nor the interns was informed.",
                        "B": "Neither the manager nor the interns were informed.",
                        "C": "Neither the manager or the interns were informed.",
                        "D": "Each of the interns were informed.",
                    },
                    "correct_option": "B",
                    "explanation": "With 'neither...nor', the verb agrees with the closer subject 'interns' (plural -> were).",
                },
                {
                    "stem": "'The quality of these APIs ___ improved noticeably.' Fill in the blank:",
                    "options": {"A": "have", "B": "are", "C": "has", "D": "were"},
                    "correct_option": "C",
                    "explanation": "True subject is singular 'quality', not 'APIs', so singular 'has' is required.",
                },
            ],
        ),
        _lesson(
            "aptitude_verbal",
            "Reading Comprehension & Para-Jumbles",
            "Core",
            "Locate mandatory pairs and opening topic sentences without rereading entire passages multiple times.",
            [
                "Opening sentence introduces a standalone noun/concept without dangling pronouns ('He', 'This', 'Therefore').",
                "Form mandatory pairs using acronym expansions (World Health Organization -> WHO) and cause-effect transitions.",
                "Chronological markers and 'However / Nevertheless' narrow middle positions fast.",
                "In RC inference questions, reject extreme words ('always', 'never', 'only') unsupported by the text.",
            ],
            "Do not bring outside domain assumptions into RC — choose only what the passage explicitly supports or implies.",
            {},
            [
                {
                    "stem": "Which sentence is least likely to be the opening sentence of a Para-Jumble?",
                    "options": {
                        "A": "Cloud computing has reshaped modern startup infrastructure.",
                        "B": "This shift reduced upfront server procurement costs dramatically.",
                        "C": "Engineering teams now provision compute clusters within minutes.",
                        "D": "Relational databases remain critical for transactional consistency.",
                    },
                    "correct_option": "B",
                    "explanation": "'This shift' relies on a prior antecedent sentence introducing the shift.",
                },
                {
                    "stem": "Which transition word typically links a problem statement to a contrasting solution?",
                    "options": {"A": "Moreover", "B": "However", "C": "Similarly", "D": "For instance"},
                    "correct_option": "B",
                    "explanation": "'However' signals contrast or pivot from an earlier limitation or problem.",
                },
            ],
        ),
        # 4. coding_arrays (2)
        _lesson(
            "coding_arrays",
            "Prefix Sums & Hash Map Indexing",
            "DSA",
            "Answer O(1) range-sum queries and solve unsorted target/frequency problems with hash tables.",
            [
                "Build prefix[i+1] = prefix[i] + arr[i]; range sum [L..R] = prefix[R+1] - prefix[L].",
                "Frequency maps / Two Sum: store seen[val] = index AFTER checking target - val to avoid reusing the same element twice.",
                "Subarray sum = K with negatives: store prefix_sum counts in a dict seeded with {0: 1}.",
            ],
            "Off-by-one errors at L = 0 vanish when prefix array has size N + 1 with prefix[0] = 0.",
            {
                "default_lang": "python",
                "stdin": "3 2 4\n6\n",
                "expected_output": "Match: [1, 2]",
                "python": (
                    "nums = list(map(int, input().split()))\n"
                    "target = int(input())\n"
                    "seen = {}\n"
                    "for i, x in enumerate(nums):\n"
                    "    if target - x in seen:\n"
                    "        print(f'Match: [{seen[target - x]}, {i}]')\n"
                    "        break\n"
                    "    seen[x] = i\n"
                ),
            },
            [
                {
                    "stem": "With prefix[0] = 0 and prefix[k] = sum(arr[0..k-1]), what equals sum(arr[L..R]) inclusive?",
                    "options": {"A": "prefix[R] - prefix[L]", "B": "prefix[R+1] - prefix[L]", "C": "prefix[R+1] - prefix[L+1]", "D": "prefix[R] - prefix[L-1]"},
                    "correct_option": "B",
                    "explanation": "prefix[R+1] holds sum 0..R and prefix[L] holds sum 0..L-1, leaving exact sum L..R.",
                },
                {
                    "stem": "Average lookup and insert complexity of a Python dict / C++ unordered_map is:",
                    "options": {"A": "O(1)", "B": "O(log N)", "C": "O(N)", "D": "O(N log N)"},
                    "correct_option": "A",
                    "explanation": "Hash table operations run in O(1) expected amortized time.",
                },
            ],
        ),
        _lesson(
            "coding_arrays",
            "Kadane's Max Subarray & Binary Search Bounds",
            "DSA",
            "Find maximum contiguous subarray sums in O(N) and locate lower/upper boundaries cleanly in O(log N).",
            [
                "Kadane's Algorithm: cur = max(x, cur + x); best = max(best, cur) — handles all-negative arrays cleanly when initialized to nums[0].",
                "Binary Search lower_bound (>= target): keep hi = len(arr), update mid = lo + (hi - lo)//2, set hi = mid when arr[mid] >= target.",
                "Binary Search on Answer: monotonic feasibility check f(mid) halves search space over speeds, capacities, or pages.",
            ],
            "Initializing Kadane's `best = 0` returns 0 wrongly when all elements are negative; start with `best = cur = nums[0]`.",
            {
                "default_lang": "python",
                "stdin": "-2 1 -3 4 -1 2 1 -5 4\n",
                "expected_output": "Max subarray sum: 6",
                "python": (
                    "nums = list(map(int, input().split()))\n"
                    "cur = best = nums[0]\n"
                    "for x in nums[1:]:\n"
                    "    cur = max(x, cur + x)\n"
                    "    best = max(best, cur)\n"
                    "print('Max subarray sum:', best)\n"
                ),
            },
            [
                {
                    "stem": "How should `best` be initialized in Kadane's algorithm to support arrays of all negative numbers?",
                    "options": {"A": "0", "B": "nums[0]", "C": "sum(nums)", "D": "len(nums)"},
                    "correct_option": "B",
                    "explanation": "Starting with nums[0] guarantees picking the least negative single element when all sums are < 0.",
                },
                {
                    "stem": "What is the worst-case time complexity of binary search on a sorted array of N elements?",
                    "options": {"A": "O(1)", "B": "O(log N)", "C": "O(N)", "D": "O(N log N)"},
                    "correct_option": "B",
                    "explanation": "Each comparison halves the candidate range, finishing in <= ceil(log2(N)) + 1 checks.",
                },
            ],
        ),
        # 5. coding_strings (2)
        _lesson(
            "coding_strings",
            "Two Pointers & Sliding Window Patterns",
            "DSA",
            "Reduce nested O(N^2) string/pair loops down to O(N) single-pass scans using monotonic pointers.",
            [
                "Two Pointers on sorted sequence / palindromes: expand or converge left (l) and right (r) inward in O(N).",
                "Fixed-size Sliding Window of width K: add incoming arr[R], subtract outgoing arr[L - 1] in O(1).",
                "Variable Sliding Window (longest substring without repeats): expand R, shrink L while frequency > 1.",
                "Zero extra heap allocation gives O(1) space complexity for ASCII 26/128 frequency arrays.",
            ],
            "Using Variable Sliding Window on signed arrays with negative numbers fails monotonicity (use Prefix Sum + Hash Map there!).",
            {
                "default_lang": "python",
                "stdin": "abcabcbb\n",
                "expected_output": "Longest unique length: 3",
                "python": (
                    "s = input().strip()\n"
                    "last, l, best = {}, 0, 0\n"
                    "for r, ch in enumerate(s):\n"
                    "    if ch in last and last[ch] >= l:\n"
                    "        l = last[ch] + 1\n"
                    "    last[ch] = r\n"
                    "    best = max(best, r - l + 1)\n"
                    "print('Longest unique length:', best)\n"
                ),
                "cpp": (
                    "#include <iostream>\n#include <vector>\nusing namespace std;\n"
                    "int main() {\n"
                    "    vector<int> a = {2, 7, 11, 15};\n"
                    "    int target = 9, l = 0, r = (int)a.size() - 1;\n"
                    "    while (l < r) {\n"
                    "        int s = a[l] + a[r];\n"
                    "        if (s == target) { cout << \"Pair indices: \" << l << \" \" << r << endl; break; }\n"
                    "        if (s < target) l++; else r--;\n"
                    "    }\n"
                    "    return 0;\n}\n"
                ),
            },
            [
                {
                    "stem": "When finding the longest substring without repeating characters, when you see `s[r]` already inside window `[l..r-1]`, how should `l` update?",
                    "options": {"A": "l = 0", "B": "l = max(l, last[s[r]] + 1)", "C": "l = r", "D": "r = r - 1"},
                    "correct_option": "B",
                    "explanation": "Advance l just past the previous occurrence inside the active window (never step backward).",
                },
                {
                    "stem": "What is the time complexity of Sliding Window across a string of length N?",
                    "options": {"A": "O(log N)", "B": "O(N)", "C": "O(N log N)", "D": "O(N^2)"},
                    "correct_option": "B",
                    "explanation": "Both pointers r and l advance at most N times total -> O(N).",
                },
            ],
        ),
        _lesson(
            "coding_strings",
            "Anagrams, String Parsing & Immutability",
            "DSA",
            "Avoid accidental O(N^2) string concatenation inside loops and master frequency-table comparisons.",
            [
                "Strings in Python and Java are immutable — concatenating inside loops allocates O(N^2); collect parts in a list/StringBuilder and join.",
                "Anagram check: compare two 26-slot letter counters in O(N) time and O(1) space instead of O(N log N) sorting.",
                "Palindrome check: strip non-alphanumeric chars and compare `l++` vs `r--` case-insensitively.",
            ],
            "Repeated `res += ch` inside a 10^5-iteration loop in Java (`String`) or Python can cause Time Limit Exceeded.",
            {
                "default_lang": "python",
                "stdin": "listen\nsilent\n",
                "expected_output": "Anagram: True",
                "python": (
                    "a, b = input().strip(), input().strip()\n"
                    "cnt = [0] * 26\n"
                    "for ch in a: cnt[ord(ch) - 97] += 1\n"
                    "for ch in b: cnt[ord(ch) - 97] -= 1\n"
                    "print('Anagram:', len(a) == len(b) and all(x == 0 for x in cnt))\n"
                ),
            },
            [
                {
                    "stem": "Which complexity improvement does a 26-bucket frequency count achieve over sorting for lowercase anagram detection?",
                    "options": {"A": "O(N log N) -> O(N)", "B": "O(N) -> O(N^2)", "C": "O(2^N) -> O(N!)", "D": "No improvement"},
                    "correct_option": "A",
                    "explanation": "Counting passes take O(N) time and O(1) space vs O(N log N) sorting.",
                },
                {
                    "stem": "In Java/Python, what is the best way to build a large dynamic string incrementally in a loop?",
                    "options": {"A": "Concatenate with += every iteration", "B": "Use StringBuilder (Java) or list + ''.join() (Python)", "C": "Recursion per char", "D": "Substring slicing"},
                    "correct_option": "B",
                    "explanation": "Amortized O(N) total copy cost instead of O(N^2) immutable reallocations.",
                },
            ],
        ),
        # 6. coding_recursion (2)
        _lesson(
            "coding_recursion",
            "Recursion Trees & Memoization (Top-Down DP)",
            "DSA",
            "Eliminate exponential O(2^N) recomputation in overlapping subproblems by caching state results.",
            [
                "A problem suits DP when it has (1) Optimal Substructure and (2) Overlapping Subproblems.",
                "Top-Down Memoization = ordinary recursion + memo dict/array keyed by the changing state parameters.",
                "Always trace the base case BEFORE the recursive step to avoid infinite recursion.",
                "Space complexity equals O(unique states) + O(recursion depth) stack frames.",
            ],
            "Memoizing mutable arguments (like lists) directly without converting to immutable tuples causes cache misses or TypeError.",
            {
                "default_lang": "python",
                "stdin": "10\n",
                "expected_output": "Ways(10) = 89",
                "python": (
                    "n = int(input())\n"
                    "memo = {0: 1, 1: 1}\n"
                    "def climb(k):\n"
                    "    if k in memo:\n"
                    "        return memo[k]\n"
                    "    memo[k] = climb(k - 1) + climb(k - 2)\n"
                    "    return memo[k]\n"
                    "print(f'Ways({n}) = {climb(n)}')\n"
                ),
            },
            [
                {
                    "stem": "Which two properties define Dynamic Programming applicability?",
                    "options": {
                        "A": "Greedy choice & sorting",
                        "B": "Overlapping subproblems & optimal substructure",
                        "C": "Divide-only & recursion",
                        "D": "Hashing & cyclic graphs",
                    },
                    "correct_option": "B",
                    "explanation": "DP caches solutions to overlapping subproblems built from optimal sub-solutions.",
                },
                {
                    "stem": "Reducing naive Fibonacci O(2^N) via memoization brings time complexity down to:",
                    "options": {"A": "O(N log N)", "B": "O(N^2)", "C": "O(N)", "D": "O(1)"},
                    "correct_option": "C",
                    "explanation": "Each state 0..N is computed once and looked up in O(1) thereafter -> O(N).",
                },
            ],
        ),
        _lesson(
            "coding_recursion",
            "1D/2D Tabulation & Knapsack Transitions",
            "DSA",
            "Convert top-down recurrence into iterative bottom-up tables and compress 2D space down to O(W).",
            [
                "0/1 Knapsack: can take each item at most once -> iterate weight capacity BACKWARDS in 1D DP (w = W down to wt[i]).",
                "Unbounded Knapsack / Coin Change (ways or min coins): can reuse items -> iterate weight FORWARDS (w = wt[i] up to W).",
                "Grid DP paths: dp[r][c] = dp[r-1][c] + dp[r][c-1] avoiding obstacle cells.",
            ],
            "Iterating weight forward in 0/1 Knapsack 1D compression accidentally reuses the same item multiple times!",
            {
                "default_lang": "python",
                "stdin": "5\n1 2 5\n",
                "expected_output": "Min coins for 5: 1",
                "python": (
                    "amt = int(input())\n"
                    "coins = list(map(int, input().split()))\n"
                    "dp = [amt + 1] * (amt + 1)\n"
                    "dp[0] = 0\n"
                    "for c in coins:\n"
                    "    for x in range(c, amt + 1):\n"
                    "        dp[x] = min(dp[x], dp[x - c] + 1)\n"
                    "print(f'Min coins for {amt}: {dp[amt] if dp[amt] <= amt else -1}')\n"
                ),
            },
            [
                {
                    "stem": "In 1D space-optimized 0/1 Knapsack, why must capacity loop run from W down to weight[i]?",
                    "options": {
                        "A": "To sort weights ascending",
                        "B": "To avoid overwriting prior-row values needed for single-use item constraint",
                        "C": "Because C++ loops cannot increment",
                        "D": "To reduce time from O(NW) to O(N)",
                    },
                    "correct_option": "B",
                    "explanation": "Going backwards ensures dp[w - wt] still holds the previous row (without current item i).",
                },
                {
                    "stem": "What is dp[0] typically initialized to in 'minimum coins to make amount' DP?",
                    "options": {"A": "infinity", "B": "-1", "C": "0", "D": "1"},
                    "correct_option": "C",
                    "explanation": "0 coins are needed to form sum 0, while higher sums start at infinity/sentinel.",
                },
            ],
        ),
        # 7. coding_trees (2)
        _lesson(
            "coding_trees",
            "BFS vs DFS & Binary Tree Traversals",
            "DSA",
            "Choose queue-based BFS for shortest unweighted paths/levels and stack/recursive DFS for height, LCA, and tree views.",
            [
                "Preorder: Root -> Left -> Right; Inorder (sorted for BST!): Left -> Root -> Right; Postorder: Left -> Right -> Root.",
                "Level-Order Traversal (BFS): push root into queue; process len(queue) nodes per level.",
                "Unweighted graph shortest path from source ALWAYS uses BFS (O(V + E)).",
                "Graph DFS/BFS must mark `visited` WHEN PUSHING to queue/visiting to prevent exponential duplicate pushes.",
            ],
            "Forgetting `visited` on cyclic graphs causes infinite loops; marking visited after popping instead of when enqueueing queues duplicates.",
            {
                "default_lang": "python",
                "stdin": "0\n",
                "expected_output": "BFS order: [0, 1, 2, 3]",
                "python": (
                    "from collections import deque\n"
                    "adj = {0: [1, 2], 1: [3], 2: [3], 3: []}\n"
                    "start = int(input())\n"
                    "vis, q, order = {start}, deque([start]), []\n"
                    "while q:\n"
                    "    u = q.popleft()\n"
                    "    order.append(u)\n"
                    "    for v in adj[u]:\n"
                    "        if v not in vis:\n"
                    "            vis.add(v)\n"
                    "            q.append(v)\n"
                    "print('BFS order:', order)\n"
                ),
            },
            [
                {
                    "stem": "Which traversal outputs a Binary Search Tree's keys in sorted ascending order?",
                    "options": {"A": "Preorder", "B": "Inorder", "C": "Postorder", "D": "Level-order"},
                    "correct_option": "B",
                    "explanation": "Inorder visits Left (< Root), Root, then Right (> Root), giving non-decreasing order.",
                },
                {
                    "stem": "Which data structure drives Breadth-First Search (BFS)?",
                    "options": {"A": "Min-Heap", "B": "FIFO Queue", "C": "LIFO Stack", "D": "Disjoint Set"},
                    "correct_option": "B",
                    "explanation": "BFS explores vertices layer-by-layer in First-In-First-Out order using a queue.",
                },
            ],
        ),
        _lesson(
            "coding_trees",
            "Topological Sort & Shortest Paths (Dijkstra)",
            "DSA",
            "Order dependency graphs (DAGs) with Kahn's algorithm and compute weighted non-negative shortest paths with a min-heap.",
            [
                "Kahn's Topological Sort: track indegree[v], enqueue 0-indegree nodes, decrement neighbors on pop; count < V means a CYCLE exists.",
                "Dijkstra's Algorithm: min-heap stores (dist, node); only works when ALL edge weights are >= 0.",
                "Skip stale heap entries where popped d > dist[u] to maintain O((V + E) log V) complexity.",
                "Negative weights require Bellman-Ford (O(VE)), which also detects negative cycles.",
            ],
            "Using Dijkstra on graphs containing negative edge weights produces wrong answers because already-popped nodes can become shorter later.",
            {
                "default_lang": "python",
                "stdin": "0\n",
                "expected_output": "Distances: {0: 0, 1: 2, 2: 3, 3: 6}",
                "python": (
                    "import heapq\n"
                    "g = {0: [(1, 2), (2, 5)], 1: [(2, 1), (3, 7)], 2: [(3, 3)], 3: []}\n"
                    "src = int(input())\n"
                    "dist = {u: 10**9 for u in g}; dist[src] = 0\n"
                    "pq = [(0, src)]\n"
                    "while pq:\n"
                    "    d, u = heapq.heappop(pq)\n"
                    "    if d > dist[u]: continue\n"
                    "    for v, w in g[u]:\n"
                    "        if d + w < dist[v]:\n"
                    "            dist[v] = d + w\n"
                    "            heapq.heappush(pq, (dist[v], v))\n"
                    "print('Distances:', dist)\n"
                ),
            },
            [
                {
                    "stem": "In Kahn's algorithm for Topological Sort on V vertices, how do you detect a directed cycle?",
                    "options": {"A": "Edges exceed V", "B": "Total popped vertices in output is less than V", "C": "Queue starts non-empty", "D": "In-degree is 1"},
                    "correct_option": "B",
                    "explanation": "Vertices inside or reachable only through a cycle never reach in-degree 0, so output count < V.",
                },
                {
                    "stem": "Which condition breaks Dijkstra's greedy shortest-path guarantee?",
                    "options": {"A": "Disconnected components", "B": "Self-loops of weight +1", "C": "Negative edge weights", "D": "Directed edges"},
                    "correct_option": "C",
                    "explanation": "Negative edge weights allow later paths to beat previously finalized minimum distances.",
                },
            ],
        ),
        # 7. cs_dbms (2)
        _lesson(
            "cs_dbms",
            "Normalization (1NF to BCNF) & Relational Keys",
            "DBMS",
            "Eliminate update, insertion, and deletion anomalies systematically using functional dependencies and normal forms.",
            [
                "Superkey: any attribute set uniquely identifying tuples; Candidate Key: minimal superkey.",
                "1NF -> Atomic values; 2NF -> No partial dependency on part of a candidate key.",
                "3NF -> No transitive dependency (every FD X -> Y has X superkey OR Y is a prime attribute).",
                "BCNF -> Strictest FD rule: for EVERY non-trivial FD X -> Y, X MUST be a superkey.",
            ],
            "Lossless BCNF decomposition is always achievable, whereas preserving ALL functional dependencies is sometimes only achievable up to 3NF.",
            {},
            [
                {
                    "stem": "Which anomaly is specifically targeted when decomposing from 2NF to 3NF?",
                    "options": {"A": "Repeating groups", "B": "Partial dependencies", "C": "Transitive dependencies of non-prime attributes", "D": "Multivalued dependencies"},
                    "correct_option": "C",
                    "explanation": "3NF removes non-prime -> non-prime transitive dependency chains.",
                },
                {
                    "stem": "In BCNF, for every non-trivial functional dependency X -> Y, what must X be?",
                    "options": {"A": "Foreign key", "B": "Prime attribute only", "C": "A superkey", "D": "Atomic integer"},
                    "correct_option": "C",
                    "explanation": "Boyce-Codd Normal Form requires every non-trivial determinant X to be a superkey.",
                },
            ],
        ),
        _lesson(
            "cs_dbms",
            "SQL Query Order, Joins, ACID & B+ Tree Indexes",
            "DBMS",
            "Write accurate analytical SQL queries and understand how WAL and B+ Trees preserve ACID guarantees at scale.",
            [
                "Logical SQL evaluation: FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> DISTINCT -> ORDER BY -> LIMIT.",
                "B+ Trees keep routing keys in internal nodes and all record pointers in linked leaf nodes for fast range scans.",
                "ACID: Atomicity (rollback/WAL), Consistency (constraints), Isolation (locks/MVCC), Durability (WAL flush).",
                "Write-Ahead Logging (WAL) flushes log records BEFORE modified dirty data pages reach disk.",
            ],
            "Putting aggregate conditions like `COUNT(*) > 3` in `WHERE` fails because `WHERE` executes BEFORE `GROUP BY` — use `HAVING`.",
            {
                "default_lang": "python",
                "stdin": "",
                "expected_output": "Dept Engineering: 2 staff (avg 85000.0)",
                "python": (
                    "import sqlite3\n"
                    "con = sqlite3.connect(':memory:')\n"
                    "con.execute('CREATE TABLE emp(name TEXT, dept TEXT, sal INT)')\n"
                    "con.executemany('INSERT INTO emp VALUES (?,?,?)', [('A','Engineering',80000),('B','Engineering',90000),('C','HR',50000)])\n"
                    "rows = con.execute('SELECT dept, COUNT(*), AVG(sal) FROM emp GROUP BY dept HAVING COUNT(*) >= 2').fetchall()\n"
                    "for d, c, avg in rows:\n"
                    "    print(f'Dept {d}: {c} staff (avg {avg})')\n"
                ),
            },
            [
                {
                    "stem": "Which SQL clause filters groups AFTER `GROUP BY`?",
                    "options": {"A": "WHERE", "B": "HAVING", "C": "ORDER BY", "D": "ON"},
                    "correct_option": "B",
                    "explanation": "WHERE filters individual rows before grouping; HAVING filters aggregated groups.",
                },
                {
                    "stem": "Why do B+ Trees place record references exclusively in linked leaf nodes?",
                    "options": {"A": "To prevent primary keys", "B": "Maximizes internal-node fan-out and speeds sequential range scans", "C": "Removes need for WAL", "D": "Supports only equality hash lookups"},
                    "correct_option": "B",
                    "explanation": "Higher fan-out keeps tree height shallow, and linked leaves scan ranges cleanly without tree backtracking.",
                },
            ],
        ),
        # 8. cs_os (2)
        _lesson(
            "cs_os",
            "Processes, Threads, Scheduling & Deadlocks",
            "OS",
            "Compare address-space isolation, CPU scheduler trade-offs, and Coffman's 4 deadlock conditions.",
            [
                "Processes own separate virtual address spaces; sibling threads share code/data/heap but keep private stacks & registers.",
                "SJF minimizes average waiting time; Round Robin guarantees bounded response time via quantum q; Aging fixes priority starvation.",
                "Coffman's 4 Deadlock Conditions: Mutual Exclusion, Hold & Wait, No Preemption, Circular Wait.",
                "Breaking Circular Wait via strict resource lock ordering guarantees deadlock-free lock acquisition.",
            ],
            "Banker's Algorithm checks for a SAFE state; an UNSAFE state does not automatically mean deadlock right now, only its potential.",
            {
                "default_lang": "python",
                "stdin": "5 3 8\n",
                "expected_output": "SJF average wait: 3.67 ms",
                "python": (
                    "bursts = sorted(map(int, input().split()))\n"
                    "wait, total_w = 0, 0\n"
                    "for b in bursts[:-1]:\n"
                    "    wait += b\n"
                    "    total_w += wait\n"
                    "print(f'SJF average wait: {total_w / len(bursts):.2f} ms')\n"
                ),
            },
            [
                {
                    "stem": "What happens if an allocated process exits cleanly while its parent hasn't called wait() yet?",
                    "options": {"A": "Orphan process", "B": "Zombie process", "C": "Deadlocked thread", "D": "Page fault"},
                    "correct_option": "B",
                    "explanation": "A Zombie keeps its minimal PCB entry with exit status until reaped via wait().",
                },
                {
                    "stem": "Which scheduling anomaly causes short I/O jobs to pile up behind one long CPU-bound process in FCFS?",
                    "options": {"A": "Belady's anomaly", "B": "Priority inversion", "C": "Convoy effect", "D": "Thrashing"},
                    "correct_option": "C",
                    "explanation": "Non-preemptive FCFS stalls fast jobs behind a slow CPU-bound head-of-line process.",
                },
            ],
        ),
        _lesson(
            "cs_os",
            "Virtual Memory, Paging, TLB & Thrashing",
            "OS",
            "Calculate Effective Access Time (EAT) with TLB hits and trace FIFO/LRU page faults cleanly.",
            [
                "Paging solves external fragmentation but leaves tiny internal fragmentation in the final page.",
                "TLB caches recent virtual-to-physical frame translations in fast associative hardware.",
                "EAT = h*(TLB + RAM) + (1 - h)*(TLB + PT_RAM + RAM) for 1-level page tables.",
                "Belady's Anomaly: FIFO page faults can INCREASE when more RAM frames are granted (LRU/OPT avoid this).",
            ],
            "Thrashing occurs when working sets exceed available physical frames, collapsing CPU utilization into constant swapping.",
            {
                "default_lang": "python",
                "stdin": "10 100 0.9\n",
                "expected_output": "Effective Access Time: 120.0 ns",
                "python": (
                    "tlb, ram, hit = map(float, input().split())\n"
                    "eat = hit * (tlb + ram) + (1 - hit) * (tlb + 2 * ram)\n"
                    "print(f'Effective Access Time: {eat:.1f} ns')\n"
                ),
            },
            [
                {
                    "stem": "Which page replacement algorithm can suffer from Belady's Anomaly?",
                    "options": {"A": "LRU", "B": "Optimal (OPT)", "C": "FIFO", "D": "LFU with stack"},
                    "correct_option": "C",
                    "explanation": "FIFO lacks the stack inclusion property, so certain sequences incur more faults with more frames.",
                },
                {
                    "stem": "When the MMU finds a virtual page's present bit = 0, what triggers immediately?",
                    "options": {"A": "Context switch to BIOS", "B": "Page fault trap into OS", "C": "Cache write-through", "D": "Thread fork"},
                    "correct_option": "B",
                    "explanation": "The hardware raises a page fault exception so the OS loads the page from disk.",
                },
            ],
        ),
        # 9. cs_cn (2)
        _lesson(
            "cs_cn",
            "OSI Layers, IP Subnetting & Longest Prefix Match",
            "CN",
            "Compute usable hosts per CIDR block rapidly and trace how MAC vs IP addresses transform across hops.",
            [
                "Usable host IPs in `/p` IPv4 subnet = 2^(32 - p) - 2 (reserving network & broadcast).",
                "Layer 3 IP endpoints remain end-to-end (barring NAT); Layer 2 MAC addresses change on every router hop.",
                "Routers apply Longest Prefix Match (e.g., `/24` beats `/16` when both match).",
                "ARP maps local IPv4 -> 48-bit MAC on LAN; DNS maps domain -> IP across recursive/iterative queries.",
            ],
            "Do NOT subtract only 1 from 2^(host_bits) — BOTH network address (all 0s) and broadcast (all 1s) are reserved.",
            {
                "default_lang": "python",
                "stdin": "192.168.10.0/26\n",
                "expected_output": "Network: 192.168.10.0 | Broadcast: 192.168.10.63 | Usable: 62",
                "python": (
                    "import ipaddress\n"
                    "net = ipaddress.ip_network(input().strip(), strict=False)\n"
                    "usable = max(0, net.num_addresses - 2)\n"
                    "print(f'Network: {net.network_address} | Broadcast: {net.broadcast_address} | Usable: {usable}')\n"
                ),
            },
            [
                {
                    "stem": "How many usable host addresses are available in `10.0.5.0/27`?",
                    "options": {"A": "32", "B": "30", "C": "14", "D": "62"},
                    "correct_option": "B",
                    "explanation": "32 - 27 = 5 host bits -> 2^5 - 2 = 30 usable hosts.",
                },
                {
                    "stem": "As an IP packet crosses 3 intermediate routers, what changes at every router?",
                    "options": {"A": "Source IP", "B": "Destination IP", "C": "Source & Destination MAC addresses", "D": "TCP port"},
                    "correct_option": "C",
                    "explanation": "Ethernet MAC frames are hop-to-hop across each link, while IPs stay end-to-end.",
                },
            ],
        ),
        _lesson(
            "cs_cn",
            "TCP Handshake, Congestion Control & HTTP/TLS",
            "CN",
            "Distinguish flow control (rwnd) from congestion control (cwnd) and understand TLS 1.3 and HTTP/2 multiplexing.",
            [
                "TCP 3-Way Handshake: SYN -> SYN-ACK -> ACK; TIME_WAIT holds 2*MSL to absorb delayed segments.",
                "Slow Start doubles cwnd per RTT until ssthresh; 3 duplicate ACKs trigger Fast Retransmit + halving cwnd.",
                "HTTPS/TLS uses asymmetric crypto (ECDHE + X.509 certs) to negotiate fast symmetric session keys (AES-GCM).",
                "HTTP/2 multiplexes concurrent streams on 1 TCP socket; HTTP/3 over QUIC removes TCP HoL blocking.",
            ],
            "Confusing `rwnd` (receiver buffer limit) with `cwnd` (network link congestion limit) — actual send window = min(rwnd, cwnd).",
            {},
            [
                {
                    "stem": "What immediately triggers TCP Fast Retransmit before timeout?",
                    "options": {"A": "FIN packet", "B": "3 duplicate ACKs for the same seq", "C": "1 ICMP echo", "D": "DNS expiry"},
                    "correct_option": "B",
                    "explanation": "Three duplicate ACKs signal a lost segment while later packets arrive, triggering instant retransmit.",
                },
                {
                    "stem": "Which standard default TCP port does HTTPS use?",
                    "options": {"A": "22", "B": "80", "C": "443", "D": "587"},
                    "correct_option": "C",
                    "explanation": "HTTPS runs HTTP over TLS on TCP port 443.",
                },
            ],
        ),
        # 10. cs_oop (2)
        _lesson(
            "cs_oop",
            "OOP Pillars, Dynamic Dispatch & Composition",
            "OOP",
            "Master runtime vs compile-time polymorphism, vtables, and why composition produces cleaner hierarchies than deep inheritance.",
            [
                "Four Pillars: Encapsulation (protect state), Abstraction (expose contract), Inheritance (IS-A), Polymorphism (many forms).",
                "Overloading = compile-time static binding; Overriding = runtime dynamic dispatch via vtable/vptr.",
                "IS-A uses Inheritance; HAS-A uses Composition — favor composition to avoid fragile base classes.",
                "C++ base classes with virtual methods MUST have a `virtual` destructor to avoid Derived memory leaks.",
            ],
            "In Java, overriding `equals()` without `hashCode()` breaks HashMap/HashSet lookups even when objects are logically equal.",
            {
                "default_lang": "python",
                "stdin": "",
                "expected_output": "Processing Card(500)\nProcessing UPI(500)",
                "python": (
                    "class Payment:\n"
                    "    def pay(self, amt): raise NotImplementedError\n"
                    "class Card(Payment):\n"
                    "    def pay(self, amt): print(f'Processing Card({amt})')\n"
                    "class UPI(Payment):\n"
                    "    def pay(self, amt): print(f'Processing UPI({amt})')\n"
                    "for p in (Card(), UPI()):\n"
                    "    p.pay(500)\n"
                ),
            },
            [
                {
                    "stem": "Method overriding resolved at runtime against the concrete object instance demonstrates:",
                    "options": {"A": "Compile-time polymorphism", "B": "Runtime (dynamic) polymorphism", "C": "Object slicing", "D": "Static binding"},
                    "correct_option": "B",
                    "explanation": "Dynamic dispatch selects the subclass override at runtime via object type/vtable.",
                },
                {
                    "stem": "In C++, what happens if you `delete basePtr` pointing to a `Derived` object when `~Base()` is NOT virtual?",
                    "options": {"A": "Derived destructor runs automatically", "B": "Only ~Base() runs — Derived resources leak (UB)", "C": "Compiler turns it into unique_ptr", "D": "Stack clears twice"},
                    "correct_option": "B",
                    "explanation": "Without a virtual destructor, C++ performs static dispatch on ~Base() only.",
                },
            ],
        ),
        _lesson(
            "cs_oop",
            "SOLID Principles & Core Design Patterns",
            "OOP",
            "Apply SOLID cleanly in interviews and know when to reach for Strategy, Factory, Adapter, or Observer.",
            [
                "S = Single Responsibility; O = Open/Closed (extend via interfaces); L = Liskov Substitution (subtypes preserve invariants).",
                "I = Interface Segregation (no fat unused methods); D = Dependency Inversion (depend on abstractions via constructor DI).",
                "Strategy swaps interchangeable algorithms at runtime; Adapter bridges incompatible interfaces; Observer decouples event subscribers.",
            ],
            "Turning everything into a Singleton makes unit testing hard and hides global state — prefer Constructor Dependency Injection.",
            {},
            [
                {
                    "stem": "Which SOLID principle stops subclasses from breaking parent behavioral invariants when substituted?",
                    "options": {"A": "SRP", "B": "OCP", "C": "LSP (Liskov Substitution Principle)", "D": "ISP"},
                    "correct_option": "C",
                    "explanation": "LSP requires any subtype S to behave consistently wherever base type T is expected.",
                },
                {
                    "stem": "Which design pattern encapsulates interchangeable algorithms behind a common interface cleanly?",
                    "options": {"A": "Singleton", "B": "Strategy", "C": "Flyweight", "D": "Memento"},
                    "correct_option": "B",
                    "explanation": "Strategy lets callers swap behaviors/algorithms cleanly without large conditional blocks.",
                },
            ],
        ),
        # =====================================================================
        # SECOND WAVE: +22 LESSONS (4 PER NODE ACROSS ALL 11 PLACEMENT NODES)
        # =====================================================================
        _lesson(
            "aptitude_quant",
            "Permutations, Combinations & Probability",
            "Core",
            "Distinguish ordered arrangements (nPr) from unordered selections (nCr) and compute conditional or complement probabilities rapidly.",
            [
                "Permutations (order matters): nPr = n! / (n - r)!; Circular arrangements of n distinct items = (n - 1)!.",
                "Combinations (order does NOT matter): nCr = n! / (r!(n - r)!), with nCr = nC(n - r).",
                "At least one success: P(at least 1) = 1 - P(none), far faster than summing disjoint cases.",
                "Conditional probability: P(A | B) = P(A ∩ B) / P(B); independent events satisfy P(A ∩ B) = P(A) * P(B).",
            ],
            "Multiply probabilities across sequential AND steps; add probabilities across mutually exclusive OR cases (subtract overlap if not disjoint).",
            {
                "default_lang": "python",
                "stdin": "6 2\n",
                "expected_output": "6P2 = 30, 6C2 = 15",
                "python": (
                    "import math\n"
                    "n, r = map(int, input().split())\n"
                    "print(f'{n}P{r} = {math.perm(n, r)}, {n}C{r} = {math.comb(n, r)}')\n"
                ),
            },
            [
                {
                    "stem": "In how many ways can a committee of 3 be selected from 7 students?",
                    "options": {"A": "210", "B": "35", "C": "42", "D": "21"},
                    "correct_option": "B",
                    "explanation": "7C3 = (7 * 6 * 5) / (3 * 2 * 1) = 35.",
                },
                {
                    "stem": "Two fair dice are thrown together. What is the probability of getting a sum >= 10?",
                    "options": {"A": "1/6", "B": "1/9", "C": "5/36", "D": "1/12"},
                    "correct_option": "A",
                    "explanation": "Favorable outcomes: (4,6),(5,5),(6,4),(5,6),(6,5),(6,6) = 6 out of 36 -> 1/6.",
                },
            ],
        ),
        _lesson(
            "aptitude_quant",
            "Compound Interest, Mixtures & Alligation",
            "Core",
            "Compare SI vs CI growth differentials and balance weighted mixture concentrations with the cross-alligation shortcut.",
            [
                "Simple Interest: SI = (P * R * T) / 100; Compound Interest amount A = P * (1 + R/100)^T.",
                "2-year CI - SI difference shortcut: Diff = P * (R / 100)^2.",
                "Alligation Rule: Quantity_cheaper / Quantity_costlier = (Costlier - Mean) / (Mean - Cheaper).",
                "Repeated dilution of x out of V liters repeated n times leaves milk fraction = ((V - x) / V)^n.",
            ],
            "For half-yearly compounding at annual rate R% for T years, halve the rate (R/2)% and double the periods (2T).",
            {
                "default_lang": "python",
                "stdin": "10000 10 2\n",
                "expected_output": "SI: 2000.00 | CI: 2100.00 | Diff: 100.00",
                "python": (
                    "p, r, t = map(float, input().split())\n"
                    "si = (p * r * t) / 100\n"
                    "ci = p * ((1 + r / 100) ** t - 1)\n"
                    "print(f'SI: {si:.2f} | CI: {ci:.2f} | Diff: {ci - si:.2f}')\n"
                ),
            },
            [
                {
                    "stem": "What is the difference between CI and SI on Rs 5000 at 10% p.a. for 2 years?",
                    "options": {"A": "Rs 25", "B": "Rs 50", "C": "Rs 100", "D": "Rs 75"},
                    "correct_option": "B",
                    "explanation": "Diff = P*(R/100)^2 = 5000 * (0.10)^2 = Rs 50.",
                },
                {
                    "stem": "In what ratio must rice at Rs 40/kg and Rs 60/kg be mixed to get a mixture worth Rs 45/kg?",
                    "options": {"A": "3:1", "B": "1:3", "C": "2:1", "D": "4:1"},
                    "correct_option": "A",
                    "explanation": "Cheaper:Costlier = (60 - 45) : (45 - 40) = 15 : 5 = 3 : 1.",
                },
            ],
        ),
        _lesson(
            "aptitude_logical",
            "Coding-Decoding, Clocks & Directions",
            "Core",
            "Crack letter-shift ciphers quickly, compute exact clock hand angles, and track 2D Cartesian displacements without sign flips.",
            [
                "Alphabet lookup EJOTY = positions 5, 10, 15, 20, 25; opposite letter sum = 27 (A=1 <-> Z=26).",
                "Clock angle between hour and minute hands at H:M = |30*H - 5.5*M| degrees (take min with 360 - angle for reflex).",
                "Hands overlap 11 times in 12 hours (22 times/day) and form 90 degrees 44 times/day.",
                "Directions: track dx (+East/-West) and dy (+North/-South); final shortest distance = hypot(dx, dy).",
            ],
            "At 3:30, the hour hand is halfway past 3 (at 105 deg), NOT sitting squarely on 3 — always include +0.5 deg per minute.",
            {
                "default_lang": "python",
                "stdin": "3 30\n",
                "expected_output": "Clock angle at 3:30 = 75.0 deg",
                "python": (
                    "h, m = map(int, input().split())\n"
                    "ang = abs(30 * (h % 12) - 5.5 * m)\n"
                    "ang = min(ang, 360 - ang)\n"
                    "print(f'Clock angle at {h}:{m:02d} = {ang:.1f} deg')\n"
                ),
            },
            [
                {
                    "stem": "What is the acute angle between the hour and minute hands at 4:20?",
                    "options": {"A": "0 deg", "B": "10 deg", "C": "20 deg", "D": "15 deg"},
                    "correct_option": "B",
                    "explanation": "|30*4 - 5.5*20| = |120 - 110| = 10 degrees.",
                },
                {
                    "stem": "A runner walks 6 km North, then turns right and walks 8 km East. Shortest distance from start?",
                    "options": {"A": "14 km", "B": "10 km", "C": "12 km", "D": "7 km"},
                    "correct_option": "B",
                    "explanation": "sqrt(6^2 + 8^2) = sqrt(100) = 10 km.",
                },
            ],
        ),
        _lesson(
            "aptitude_logical",
            "Data Sufficiency & Statement-Assumption Traps",
            "Core",
            "Decide whether Statements I and II uniquely determine an answer without importing hidden outside guesses.",
            [
                "Test Statement I COMPLETELY ALONE first, forgetting Statement II temporarily.",
                "Test Statement II COMPLETELY ALONE second before trying I + II together.",
                "For value questions (e.g., 'What is X?'), getting two valid answers like X = 2 OR X = -2 makes data INSUFFICIENT.",
                "Yes/No questions: consistent definite 'No' STILL counts as sufficient!",
            ],
            "If Statement I gives y = x^2 - 4 = 0, x can be +2 or -2 (not unique), whereas a 'Is x > 0?' follow-up might check sign.",
            {},
            [
                {
                    "stem": "Question: What is integer X? Stmt I: X^2 = 16. Stmt II: X > 0. Which suffices?",
                    "options": {"A": "I alone", "B": "II alone", "C": "Both I and II together", "D": "Neither suffices"},
                    "correct_option": "C",
                    "explanation": "I gives +4 or -4; combining with II leaves unique X = 4.",
                },
                {
                    "stem": "Question: Is N even? Stmt I: N is divisible by 5. Stmt II: N = 7. Which statement(s) suffice?",
                    "options": {"A": "I alone", "B": "II alone", "C": "Both needed", "D": "Neither suffices"},
                    "correct_option": "B",
                    "explanation": "Statement II yields a definite 'No, 7 is odd', which completely answers a Yes/No sufficiency check.",
                },
            ],
        ),
        _lesson(
            "aptitude_verbal",
            "Tenses, Conditionals & Parallelism",
            "Core",
            "Fix broken sequence-of-tenses, misplaced modifiers, and asymmetric list clauses in verbal editing tests.",
            [
                "Parallelism: paired or listed items after 'and', 'or', 'both...and', 'not only...but also' MUST match grammatical form (e.g., all gerunds).",
                "2nd Conditional (hypothetical present): 'If I WERE you, I would deploy...' (use 'were', not 'was').",
                "3rd Conditional (past unreal): 'If he HAD tested, it WOULD HAVE passed.'",
                "Dangling modifier check: the subject immediately after an opening participle phrase must be the doer.",
            ],
            "Avoid 'If I would have known...' — use 'If I had known, I would have...' in standard formal grammar.",
            {},
            [
                {
                    "stem": "Pick the sentence with correct parallelism:",
                    "options": {
                        "A": "She enjoys coding, reading, and to hike.",
                        "B": "She enjoys coding, reading, and hiking.",
                        "C": "She enjoys to code, reading, and hike.",
                        "D": "She enjoys coding, read, and hiking.",
                    },
                    "correct_option": "B",
                    "explanation": "All three objects share consistent -ing gerund form.",
                },
                {
                    "stem": "Complete correctly: 'If the build ___ passed earlier, we would have released on time.'",
                    "options": {"A": "would have", "B": "has", "C": "had", "D": "was"},
                    "correct_option": "C",
                    "explanation": "3rd conditional 'if'-clause uses past perfect ('had + past participle').",
                },
            ],
        ),
        _lesson(
            "aptitude_verbal",
            "Contextual Vocabulary, Roots & Critical Reasoning",
            "Core",
            "Decode unfamiliar GRE/placement words using Greek/Latin roots and spot logical flaws in short argument passages.",
            [
                "Root patterns: 'bene-' (good), 'mal-' (bad), 'equi-' (equal), 'chron-' (time), 'ambi-' (both).",
                "Negation triggers like 'although', 'despite', 'yet' invert the tone of the missing blank.",
                "Strengthening an argument rules out an alternative cause; weakening introduces an alternate cause or counterexample.",
            ],
            "Beware words that merely sound like another common term (e.g., 'disinterested' = impartial, whereas 'uninterested' = bored).",
            {},
            [
                {
                    "stem": "Despite the manager's usually ___ tone, she praised the intern warmly after the demo.",
                    "options": {"A": "affable", "B": "acerbic", "C": "lenient", "D": "gregarious"},
                    "correct_option": "B",
                    "explanation": "'Despite' contrasts with 'praised warmly', pointing to sharp/harsh ('acerbic').",
                },
                {
                    "stem": "Which option weakens the claim 'Our new UI doubled signups because of dark mode'?",
                    "options": {
                        "A": "Users spend 3 minutes on the landing page.",
                        "B": "A major paid marketing campaign launched the exact same week as dark mode.",
                        "C": "The footer font changed slightly.",
                        "D": "Engineers like dark mode.",
                    },
                    "correct_option": "B",
                    "explanation": "Introducing a confounding alternate cause directly weakens causal attribution.",
                },
            ],
        ),
        _lesson(
            "coding_arrays",
            "Sorting, Merge Intervals & Dutch National Flag",
            "DSA",
            "Combine greedy interval sorting in O(N log N) and 3-way pointer partitioning in O(N) / O(1) space.",
            [
                "Merge Intervals: sort by start ascending; merge current into last if cur.start <= last.end via last.end = max(last.end, cur.end).",
                "Meeting Rooms II (min rooms needed): sort start and end arrays separately or sweep +1/-1 events in chronological order.",
                "Dutch National Flag (sort 0, 1, 2): low, mid, high pointers; on 2 swap mid<->high and high-- WITHOUT incrementing mid!",
            ],
            "Incrementing `mid++` right after swapping `nums[mid] == 2` with `nums[high]` skips inspecting the unexamined element pulled from `high`!",
            {
                "default_lang": "python",
                "stdin": "1 3\n2 6\n8 10\n15 18\n",
                "expected_output": "Merged: [[1, 6], [8, 10], [15, 18]]",
                "python": (
                    "import sys\n"
                    "iv = [list(map(int, ln.split())) for ln in sys.stdin.read().strip().splitlines() if ln.strip()]\n"
                    "iv.sort()\n"
                    "merged = [iv[0]]\n"
                    "for s, e in iv[1:]:\n"
                    "    if s <= merged[-1][1]:\n"
                    "        merged[-1][1] = max(merged[-1][1], e)\n"
                    "    else:\n"
                    "        merged.append([s, e])\n"
                    "print('Merged:', merged)\n"
                ),
            },
            [
                {
                    "stem": "When merging overlapping [start, end] intervals sorted by start, when does a new interval `[s, e]` overlap `last = [ls, le]`?",
                    "options": {"A": "s > le", "B": "s <= le", "C": "e < ls", "D": "s == e + 2"},
                    "correct_option": "B",
                    "explanation": "Because intervals are sorted by start (ls <= s), overlap holds whenever s <= le.",
                },
                {
                    "stem": "In Dutch National Flag sorting (0, 1, 2), after swapping `nums[mid] == 2` with `nums[high]`, why do we NOT increment `mid`?",
                    "options": {
                        "A": "To sort descending",
                        "B": "Because the swapped-in value from high hasn't been inspected yet",
                        "C": "To keep O(N^2) time",
                        "D": "Because high increases instead",
                    },
                    "correct_option": "B",
                    "explanation": "nums[high] could be 0, 1, or 2, so mid must re-check the swapped value before advancing.",
                },
            ],
        ),
        _lesson(
            "coding_arrays",
            "2D Matrix Rotation & Bitwise XOR Tricks",
            "DSA",
            "Rotate N x N matrices 90 degrees clockwise in-place and isolate unique elements in O(1) memory with XOR.",
            [
                "Rotate 90 deg clockwise in-place: (1) Transpose matrix (swap mat[i][j], mat[j][i] for j > i), (2) Reverse each row.",
                "XOR identities: x ^ x = 0, x ^ 0 = x, associative & commutative.",
                "Turn off lowest set bit: `n & (n - 1)` (checks power of 2 cleanly when n > 0 and `(n & (n - 1)) == 0`).",
            ],
            "Swapping ALL (i, j) pairs during matrix transpose swaps elements TWICE back to original positions — iterate only upper triangle `j > i`!",
            {
                "default_lang": "python",
                "stdin": "",
                "expected_output": "Rotated:\n[7, 4, 1]\n[8, 5, 2]\n[9, 6, 3]",
                "python": (
                    "m = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]\n"
                    "n = len(m)\n"
                    "for i in range(n):\n"
                    "    for j in range(i + 1, n):\n"
                    "        m[i][j], m[j][i] = m[j][i], m[i][j]\n"
                    "for row in m:\n"
                    "    row.reverse()\n"
                    "print('Rotated:')\n"
                    "for row in m:\n"
                    "    print(row)\n"
                ),
            },
            [
                {
                    "stem": "Every number appears twice in an array except one unique value. Which operation finds it in O(N) time and O(1) space?",
                    "options": {"A": "Prefix product", "B": "Bitwise XOR of all elements", "C": "Sort and binary search", "D": "Two pointers"},
                    "correct_option": "B",
                    "explanation": "Duplicate pairs cancel out via a ^ a = 0, leaving only the unique number.",
                },
                {
                    "stem": "For positive integer n > 0, `(n & (n - 1)) == 0` tests whether n is:",
                    "options": {"A": "Odd", "B": "Divisible by 10", "C": "A power of 2", "D": "Prime"},
                    "correct_option": "C",
                    "explanation": "Powers of 2 have exactly one set bit, which `n & (n - 1)` clears cleanly to 0.",
                },
            ],
        ),
        _lesson(
            "coding_strings",
            "Monotonic Stack & Balanced Brackets",
            "DSA",
            "Use stacks for nested bracket validation, expression decoding, and Next Greater Element queries in linear O(N) time.",
            [
                "Valid parentheses: push expected closing char on opener; on closer verify stack non-empty and top matches; final stack must be empty.",
                "Monotonic Decreasing Stack finds Next Greater Element in O(N) because every index is pushed and popped at most once.",
                "Histogram Largest Rectangle pushes increasing bar heights and calculates areas on pop.",
            ],
            "Forgetting to check BOTH empty stack before pop AND empty stack after finishing loop fails inputs like `']'` or `'(()'`.",
            {
                "default_lang": "python",
                "stdin": "{[()]}\n",
                "expected_output": "Balanced: True",
                "python": (
                    "s = input().strip()\n"
                    "pairs = {')': '(', ']': '[', '}': '{'}\n"
                    "st, ok = [], True\n"
                    "for ch in s:\n"
                    "    if ch in '([{': st.append(ch)\n"
                    "    elif not st or st.pop() != pairs.get(ch):\n"
                    "        ok = False; break\n"
                    "print('Balanced:', ok and not st)\n"
                ),
            },
            [
                {
                    "stem": "Why does a Monotonic Stack find Next Greater Element for all N elements in O(N) despite having an inner `while` loop?",
                    "options": {
                        "A": "Inner loop runs N times per element",
                        "B": "Each index is pushed at most once and popped at most once overall (2N ops total)",
                        "C": "Arrays are sorted first",
                        "D": "Stacks skip negative values",
                    },
                    "correct_option": "B",
                    "explanation": "Amortized O(1) work per element gives strict O(N) total iterations.",
                },
                {
                    "stem": "If input to balanced parentheses is `((()`, the loop finishes cleanly — which final check catches the error?",
                    "options": {"A": "len(stack) == 0", "B": "len(s) % 2 == 1", "C": "top == ')'", "D": "min == 0"},
                    "correct_option": "A",
                    "explanation": "Unmatched openers remain on the stack, so final emptiness (`not st`) must be verified.",
                },
            ],
        ),
        _lesson(
            "coding_strings",
            "KMP Pattern Matching (LPS Table) & Rolling Hash",
            "DSA",
            "Search substrings in guaranteed O(N + M) worst-case time without backtracking pointer `i` on mismatches.",
            [
                "LPS[j] stores length of longest proper prefix of pattern[0..j] that equals a suffix of pattern[0..j].",
                "On mismatch at pattern index `j`, keep text pointer `i` fixed and fall back `j = lps[j - 1]` (or advance `i` if `j == 0`).",
                "Rabin-Karp computes rolling polynomial hashes in O(1) window slide; double hashing avoids adversarial hash collisions.",
            ],
            "Proper prefix excludes the whole substring itself — so `lps[0]` is ALWAYS `0`!",
            {
                "default_lang": "python",
                "stdin": "ababaca\n",
                "expected_output": "LPS: [0, 0, 1, 2, 3, 0, 1]",
                "python": (
                    "p = input().strip()\n"
                    "lps = [0] * len(p)\n"
                    "ln, i = 0, 1\n"
                    "while i < len(p):\n"
                    "    if p[i] == p[ln]:\n"
                    "        ln += 1; lps[i] = ln; i += 1\n"
                    "    elif ln > 0:\n"
                    "        ln = lps[ln - 1]\n"
                    "    else:\n"
                    "        i += 1\n"
                    "print('LPS:', lps)\n"
                ),
            },
            [
                {
                    "stem": "What is the worst-case time complexity of KMP search for a pattern of length M inside text of length N?",
                    "options": {"A": "O(N * M)", "B": "O(N + M)", "C": "O(M^2)", "D": "O(N log M)"},
                    "correct_option": "B",
                    "explanation": "LPS build takes O(M) and scan takes O(N) -> O(N + M) worst-case guaranteed.",
                },
                {
                    "stem": "In the KMP LPS array for pattern `'aaaa'`, what is `lps[3]`?",
                    "options": {"A": "4", "B": "3", "C": "0", "D": "1"},
                    "correct_option": "B",
                    "explanation": "Longest PROPER prefix matching suffix of `'aaaa'` is `'aaa'` (length 3).",
                },
            ],
        ),
        _lesson(
            "coding_recursion",
            "Backtracking Templates: Subsets & Permutations",
            "DSA",
            "Structure exhaustive search cleanly using `choose -> recurse -> unchoose` and prune invalid branches early.",
            [
                "Subsets/Combinations pass `start` index (`i + 1`) to avoid generating duplicate orderings like [1,2] and [2,1].",
                "Deduplicating sorted input with repeats: skip `if i > start and nums[i] == nums[i-1]: continue`.",
                "Permutations use a `used` boolean array or swap `nums[idx], nums[i]` and swap back after recursion.",
            ],
            "Appending mutable `path` directly into `ans` without copying (`path[:]`) makes all entries mutate or end empty `[]`!",
            {
                "default_lang": "python",
                "stdin": "1 2 3\n",
                "expected_output": "Subsets count: 8 -> [[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]",
                "python": (
                    "nums = list(map(int, input().split()))\n"
                    "res, path = [], []\n"
                    "def bt(start):\n"
                    "    res.append(path[:])\n"
                    "    for i in range(start, len(nums)):\n"
                    "        path.append(nums[i])\n"
                    "        bt(i + 1)\n"
                    "        path.pop()\n"
                    "bt(0)\n"
                    "print(f'Subsets count: {len(res)} -> {res}')\n"
                ),
            },
            [
                {
                    "stem": "Why do Python/Java backtracking implementations copy `path` (`list(path)` / `new ArrayList<>(path)`) at base cases?",
                    "options": {
                        "A": "To sort elements",
                        "B": "Because later `.pop()` / backtracking mutates the shared path reference",
                        "C": "To reduce stack size",
                        "D": "Required for O(1) lookup",
                    },
                    "correct_option": "B",
                    "explanation": "Storing the reference without a shallow copy causes all saved answers to reflect subsequent mutations.",
                },
                {
                    "stem": "How many total subsets (including empty set) does an array of N distinct integers have?",
                    "options": {"A": "N!", "B": "2^N", "C": "N^2", "D": "N * (N + 1) / 2"},
                    "correct_option": "B",
                    "explanation": "Each element has 2 independent choices (include or exclude) -> 2^N total.",
                },
            ],
        ),
        _lesson(
            "coding_recursion",
            "2D String DP (LCS / Edit Distance) & O(N log N) LIS",
            "DSA",
            "Write exact string DP transitions and optimize Longest Increasing Subsequence from O(N^2) down to O(N log N).",
            [
                "LCS: if s1[i] == s2[j]: `1 + dp[i-1][j-1]`; else `max(dp[i-1][j], dp[i][j-1])`.",
                "Edit Distance: insert/delete/replace transitions take `1 + min(dp[i][j-1], dp[i-1][j], dp[i-1][j-1])` when chars differ.",
                "O(N log N) LIS: maintain smallest tail per length in `tails` and binary search with `bisect_left` (strictly increasing).",
            ],
            "Confusing `bisect_left` (strictly `<` LIS) with `bisect_right` (non-decreasing LNDS) changes duplicate handling in LIS.",
            {
                "default_lang": "python",
                "stdin": "abcde\nace\n",
                "expected_output": "LCS length: 3",
                "python": (
                    "a, b = input().strip(), input().strip()\n"
                    "dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]\n"
                    "for i in range(1, len(a) + 1):\n"
                    "    for j in range(1, len(b) + 1):\n"
                    "        dp[i][j] = 1 + dp[i-1][j-1] if a[i-1] == b[j-1] else max(dp[i-1][j], dp[i][j-1])\n"
                    "print('LCS length:', dp[len(a)][len(b)])\n"
                ),
            },
            [
                {
                    "stem": "What is the Length of LCS between `'AGGTAB'` and `'GXTXAYB'`?",
                    "options": {"A": "3", "B": "4", "C": "5", "D": "2"},
                    "correct_option": "B",
                    "explanation": "Subsequence `'GTAB'` has length 4.",
                },
                {
                    "stem": "Patience sorting + binary search reduces Longest Increasing Subsequence time complexity to:",
                    "options": {"A": "O(N)", "B": "O(N log N)", "C": "O(N^2)", "D": "O(log N)"},
                    "correct_option": "B",
                    "explanation": "Each of N elements runs one O(log N) binary search over `tails`.",
                },
            ],
        ),
        _lesson(
            "coding_trees",
            "BST Validation (Bounds) & Lowest Common Ancestor",
            "DSA",
            "Validate Binary Search Trees globally using `(low, high)` bounds and compute LCA cleanly in O(H) or O(N).",
            [
                "Validate BST by passing strict `(lo, hi)` bounds down recursion: root must satisfy `lo < root.val < hi`.",
                "BST LCA: if both p, q < root, go left; if both > root, go right; otherwise current root IS the split-point LCA.",
                "General Binary Tree LCA: return node if root in (p, q); if both left and right return non-null, current root is LCA.",
            ],
            "Checking only `left.val < root.val < right.val` locally misses violations deeper in a subtree (e.g., node 6 inside right subtree of 5 when left of 10).",
            {
                "default_lang": "python",
                "stdin": "",
                "expected_output": "Valid BST: False",
                "python": (
                    "# Tree [5, 1, 7, None, None, 3, 8] -> 3 is < 5 inside right subtree!\n"
                    "tree = {0: (5, 1, 2), 1: (1, None, None), 2: (7, 3, 4), 3: (3, None, None), 4: (8, None, None)}\n"
                    "def is_bst(idx, lo, hi):\n"
                    "    if idx is None: return True\n"
                    "    val, l, r = tree[idx]\n"
                    "    if not (lo < val < hi): return False\n"
                    "    return is_bst(l, lo, val) and is_bst(r, val, hi)\n"
                    "print('Valid BST:', is_bst(0, float('-inf'), float('inf')))\n"
                ),
            },
            [
                {
                    "stem": "Why does checking only immediate child `left.val < root.val < right.val` fail to validate a BST?",
                    "options": {
                        "A": "Leaf nodes have no children",
                        "B": "A deep node in the right subtree could still be <= an ancestor above its parent",
                        "C": "BSTs allow duplicate keys on both sides",
                        "D": "Trees need BFS",
                    },
                    "correct_option": "B",
                    "explanation": "Every node in a subtree must obey ALL ancestor upper/lower bounds.",
                },
                {
                    "stem": "Average search/insert complexity inside a balanced BST of N nodes is:",
                    "options": {"A": "O(1)", "B": "O(log N)", "C": "O(N)", "D": "O(N log N)"},
                    "correct_option": "B",
                    "explanation": "Balanced height H = O(log N) bounds search steps.",
                },
            ],
        ),
        _lesson(
            "coding_trees",
            "Union-Find (DSU) & Kruskal's Minimum Spanning Tree",
            "DSA",
            "Track dynamic connected components in near-O(1) time with Path Compression + Union by Rank, powering Kruskal's MST.",
            [
                "Path Compression inside `find(x)` flattens parent chains to point straight to the root.",
                "Union by Rank/Size attaches the shallower tree under the taller root to keep depth logarithmic.",
                "Together, operations run in amortized O(alpha(N)) (inverse Ackermann, effectively constant <= 4).",
                "Kruskal's MST: sort edges by weight ascending; add edge (u, v) iff find(u) != find(v) until V - 1 edges picked.",
            ],
            "Running Union-Find without Path Compression or Rank can degrade a skewed union chain to O(N) per lookup.",
            {
                "default_lang": "python",
                "stdin": "5\n0 1\n1 2\n3 4\n",
                "expected_output": "Connected components: 2",
                "python": (
                    "import sys\n"
                    "lines = [ln.strip() for ln in sys.stdin.read().splitlines() if ln.strip()]\n"
                    "n = int(lines[0])\n"
                    "parent = list(range(n))\n"
                    "def find(x):\n"
                    "    while parent[x] != x:\n"
                    "        parent[x] = parent[parent[x]]\n"
                    "        x = parent[x]\n"
                    "    return x\n"
                    "comps = n\n"
                    "for ln in lines[1:]:\n"
                    "    u, v = map(int, ln.split())\n"
                    "    ru, rv = find(u), find(v)\n"
                    "    if ru != rv:\n"
                    "        parent[rv] = ru\n"
                    "        comps -= 1\n"
                    "print('Connected components:', comps)\n"
                ),
            },
            [
                {
                    "stem": "With Path Compression + Union by Rank, what is the amortized time complexity per DSU operation?",
                    "options": {"A": "O(N)", "B": "O(log^2 N)", "C": "O(alpha(N)) ~ O(1)", "D": "O(V + E)"},
                    "correct_option": "C",
                    "explanation": "Inverse Ackermann alpha(N) grows slower than any practical bound (<= 4 for real inputs).",
                },
                {
                    "stem": "How many edges does a Minimum Spanning Tree of a connected graph with V vertices always contain?",
                    "options": {"A": "V", "B": "V - 1", "C": "E", "D": "V + 1"},
                    "correct_option": "B",
                    "explanation": "Every spanning tree connects V vertices minimally with exactly V - 1 acyclic edges.",
                },
            ],
        ),
        _lesson(
            "cs_dbms",
            "Concurrency Control, MVCC & SQL Isolation Levels",
            "DBMS",
            "Prevent dirty reads, non-repeatable reads, and phantom anomalies cleanly across concurrent transactions.",
            [
                "Four SQL Isolation Levels (weakest -> strongest): READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ, SERIALIZABLE.",
                "Two-Phase Locking (2PL) ensures conflict serializability; Strict 2PL holds X-locks until commit/abort to avoid cascading rollbacks.",
                "MVCC (PostgreSQL default): readers inspect consistent version snapshots without blocking writers.",
                "Wait-Die (non-preemptive: older waits, younger aborts) vs Wound-Wait (preemptive: older aborts younger).",
            ],
            "Snapshot isolation avoids single-row lost updates but still permits 'Write Skew' across disjoint rows unless SERIALIZABLE (SSI) or row locks are used.",
            {},
            [
                {
                    "stem": "Which concurrency anomaly occurs when Transaction T1 reads uncommitted data from T2 that later aborts?",
                    "options": {"A": "Lost update", "B": "Dirty read", "C": "Phantom read", "D": "Write skew"},
                    "correct_option": "B",
                    "explanation": "Reading rolled-back uncommitted mutations is a Dirty Read.",
                },
                {
                    "stem": "Which SQL isolation level guarantees protection against dirty reads, non-repeatable reads, AND phantom reads?",
                    "options": {"A": "READ UNCOMMITTED", "B": "READ COMMITTED", "C": "REPEATABLE READ", "D": "SERIALIZABLE"},
                    "correct_option": "D",
                    "explanation": "SERIALIZABLE prevents all classic anomalies by ensuring equivalence to a serial schedule.",
                },
            ],
        ),
        _lesson(
            "cs_dbms",
            "SQL Window Functions, CTEs & Query Optimization",
            "DBMS",
            "Write analytical rankings (`ROW_NUMBER`, `RANK`, `DENSE_RANK`) and optimize slow joins with covering indexes.",
            [
                "ROW_NUMBER() assigns unique 1,2,3,4; RANK() skips ties (1,1,3); DENSE_RANK() keeps contiguous ranks (1,1,2).",
                "CTEs (`WITH cte AS (...)`) improve readability cleanly over deeply nested subqueries.",
                "Covering Indexes contain all queried columns so Postgres answers via Index-Only Scan without heap table fetches.",
                "Clustered index defines physical disk row order (max 1 per table); secondary non-clustered indexes hold separate pointers.",
            ],
            "Adding unnecessary indexes to heavy OLTP write tables slows down every INSERT/UPDATE/DELETE because all indexes must stay synced.",
            {
                "default_lang": "python",
                "stdin": "",
                "expected_output": "Alice: row=1 rank=1 dense=1\nBob: row=2 rank=1 dense=1\nCara: row=3 rank=3 dense=2",
                "python": (
                    "import sqlite3\n"
                    "con = sqlite3.connect(':memory:')\n"
                    "con.execute('CREATE TABLE s(name TEXT, score INT)')\n"
                    "con.executemany('INSERT INTO s VALUES (?,?)', [('Alice',95),('Bob',95),('Cara',90)])\n"
                    "q = '''SELECT name, ROW_NUMBER() OVER (ORDER BY score DESC), RANK() OVER (ORDER BY score DESC), DENSE_RANK() OVER (ORDER BY score DESC) FROM s'''\n"
                    "for n, rn, rk, dr in con.execute(q):\n"
                    "    print(f'{n}: row={rn} rank={rk} dense={dr}')\n"
                ),
            },
            [
                {
                    "stem": "Two candidates tie at highest score 95, followed by 90. What rank does 90 get under `DENSE_RANK()` vs `RANK()`?",
                    "options": {"A": "Both give 3", "B": "DENSE_RANK gives 2; RANK gives 3", "C": "DENSE_RANK gives 3; RANK gives 2", "D": "Both give 2"},
                    "correct_option": "B",
                    "explanation": "DENSE_RANK never leaves numbering gaps after ties, whereas RANK skips tied slots.",
                },
                {
                    "stem": "How many Clustered Indexes can a relational table physically have?",
                    "options": {"A": "Unlimited", "B": "At most 1", "C": "One per foreign key", "D": "Exact 2"},
                    "correct_option": "B",
                    "explanation": "Physical table rows on disk can only be sorted in one primary physical sequence.",
                },
            ],
        ),
        _lesson(
            "cs_os",
            "Synchronization: Mutex, Semaphores & Condition Vars",
            "OS",
            "Avoid deadlocks, starvation, and race conditions when coordinating multi-threaded producer-consumer pipelines.",
            [
                "Mutex enforces thread ownership (locker unlocks it); Counting Semaphore is a signaling counter for N resource slots.",
                "Producer-Consumer: ALWAYS call `wait(empty/full)` BEFORE `wait(mutex)` to prevent deadlock when full/empty.",
                "Condition Variables ALWAYS check predicates with `while (!cond) wait(cv, mutex)` to guard against spurious wakeups.",
                "Priority Inversion occurs when low-priority lock holder stalls high-priority waiter -> fixed via Priority Inheritance.",
            ],
            "Spinlocks busy-wait on CPU cycles — only use them for ultra-short multi-core kernel critical sections, NEVER across sleeping I/O.",
            {},
            [
                {
                    "stem": "Why must Condition Variable waits use `while (!predicate)` instead of `if (!predicate)`?",
                    "options": {
                        "A": "Syntax requirement in Python",
                        "B": "Another thread can alter state before wakeup acquires the lock, or spurious wakeups occur",
                        "C": "Semaphores need loops",
                        "D": "Prevents paging",
                    },
                    "correct_option": "B",
                    "explanation": "Under Mesa semantics, predicate ownership isn't atomic across wakeups, so re-checking is mandatory.",
                },
                {
                    "stem": "In bounded-buffer Producer-Consumer, calling `wait(mutex)` BEFORE `wait(empty)` risks:",
                    "options": {"A": "Higher cache hit rate", "B": "Deadlock if the buffer is full when producer locks mutex", "C": "Extra heap allocation", "D": "TLB shootdown"},
                    "correct_option": "B",
                    "explanation": "Holding `mutex` while asleep on `empty` blocks the consumer from entering to drain items.",
                },
            ],
        ),
        _lesson(
            "cs_os",
            "File Systems, Inodes, Links & Disk Scheduling",
            "OS",
            "Understand POSIX inode separation, Copy-on-Write (`fork()`), hard vs symbolic links, and DMA I/O offloading.",
            [
                "Directory maps Filename -> Inode number; Inode stores metadata (permissions, size, timestamps, disk block pointers) — NOT filename.",
                "Hard Link shares the exact same inode within 1 filesystem (blocks stay until link count = 0); Symlink stores a path string.",
                "Copy-on-Write (CoW) `fork()` shares parent physical pages read-only until either process writes, saving RAM.",
                "SCAN reverses at both disk ends servicing requests both ways; C-SCAN sweeps one direction for uniform wait fairness.",
            ],
            "Deleting the original filename immediately breaks a Soft/Symbolic link (`ENOENT`), whereas a Hard link stays completely readable.",
            {},
            [
                {
                    "stem": "If file `a.txt` has hard link `b.txt` and you run `rm a.txt`, what happens when reading `b.txt`?",
                    "options": {"A": "Dangling broken link error", "B": "Data stays intact and readable until the final hard link is removed", "C": "Both delete immediately", "D": "Converts to symlink"},
                    "correct_option": "B",
                    "explanation": "Hard links increment inode reference count; data blocks are reclaimed only when link count hits 0.",
                },
                {
                    "stem": "Which mechanism transfers disk/NIC buffers directly into RAM bypassing per-byte CPU copying?",
                    "options": {"A": "TLB", "B": "DMA (Direct Memory Access)", "C": "PCB", "D": "Spinlock"},
                    "correct_option": "B",
                    "explanation": "DMA controllers transfer contiguous I/O blocks straight to memory and signal completion with one interrupt.",
                },
            ],
        ),
        _lesson(
            "cs_cn",
            "DNS, DHCP (DORA), NAT/PAT & ICMP Diagnostics",
            "CN",
            "Trace every protocol triggered when a fresh laptop plugs into Wi-Fi and opens a web URL for the first time.",
            [
                "DHCP DORA: Discover -> Offer -> Request -> Acknowledge leases IP, subnet mask, gateway, and DNS server.",
                "DNS Resolution: Host sends recursive query to local resolver -> resolver sends iterative queries to Root -> TLD -> Authoritative.",
                "NAT / PAT maps multiple private RFC 1918 LAN IPs behind shared public IPv4 via port rewriting.",
                "ICMP carries diagnostics: `ping` (Echo Request/Reply) and `traceroute` (incrementing IP TTL = 1, 2, 3... Time Exceeded).",
            ],
            "ARP only resolves IPs on the LOCAL broadcast LAN segment — for remote servers, ARP resolves your Default Gateway router's MAC!",
            {},
            [
                {
                    "stem": "What are the 4 sequential steps of a DHCP IP lease handshake?",
                    "options": {"A": "SYN, SYN-ACK, ACK, FIN", "B": "Discover, Offer, Request, Acknowledge (DORA)", "C": "Query, Bind, Lease, Release", "D": "ARP, NAT, DNS, TLS"},
                    "correct_option": "B",
                    "explanation": "Client broadcasts Discover, receives Offer, selects via Request, and locks lease on Acknowledge.",
                },
                {
                    "stem": "How does `traceroute` discover each router hop along a network path?",
                    "options": {
                        "A": "Sending BGP route tables",
                        "B": "Sending packets with TTL = 1, 2, 3... and collecting ICMP Time Exceeded replies",
                        "C": "Polling ARP globally",
                        "D": "Opening HTTP/3 streams",
                    },
                    "correct_option": "B",
                    "explanation": "Each router decrements TTL and drops TTL=0 packets, sending back ICMP Time Exceeded identifying itself.",
                },
            ],
        ),
        _lesson(
            "cs_cn",
            "Routing (OSPF vs BGP) & REST / HTTP Methods",
            "CN",
            "Distinguish intra-domain link-state routing from Internet BGP policy routing, plus REST idempotency and CORS preflights.",
            [
                "RIP = Distance Vector (Bellman-Ford, max 15 hops); OSPF = Link State (Dijkstra, intra-AS fast convergence); BGP = Inter-AS Path Vector.",
                "HTTP Safe & Idempotent: `GET`; Idempotent mutations: `PUT` (full replace), `DELETE`; Non-idempotent: `POST`, partial `PATCH`.",
                "CORS `OPTIONS` preflight fires automatically in browsers on cross-origin requests with custom headers or JSON mutations.",
                "HTTPS requires BOTH encryption AND valid CA/hostname verification — encryption alone still permits rogue MitM certificates.",
            ],
            "Repeating `POST /orders` creates duplicate orders, whereas repeating `PUT /users/42` leaves the exact same resource state (idempotent).",
            {},
            [
                {
                    "stem": "Which routing protocol connects independent Autonomous Systems (ISPs/clouds) across the global Internet?",
                    "options": {"A": "RIP", "B": "OSPF", "C": "BGP", "D": "ARP"},
                    "correct_option": "C",
                    "explanation": "BGP (Border Gateway Protocol) is the inter-AS path-vector routing protocol of the Internet.",
                },
                {
                    "stem": "Which HTTP method is defined as BOTH safe (read-only) and idempotent?",
                    "options": {"A": "POST", "B": "GET", "C": "PATCH", "D": "DELETE"},
                    "correct_option": "B",
                    "explanation": "GET requests retrieve state without modifying server data and can be repeated safely.",
                },
            ],
        ),
        _lesson(
            "cs_oop",
            "Memory Management: RAII, Copy Semantics & Smart Pointers",
            "OOP",
            "Eliminate memory leaks and dangling pointers cleanly in C++ (`RAII`, `unique_ptr`) and understand GC cycle handling.",
            [
                "RAII binds heap memory, file handles, and mutexes to stack object lifetimes so destructors clean up even on exceptions.",
                "Shallow copy shares pointer addresses (risking double-free); Deep copy duplicates owned heap allocations.",
                "C++ `unique_ptr` = exclusive ownership (zero ref-count overhead); `shared_ptr` = atomic ref count (`weak_ptr` breaks cycles).",
                "Pure Reference Counting leaks cyclic `A <-> B` objects; Tracing GC (mark-and-sweep) detects unreachable cycles cleanly.",
            ],
            "Returning or assigning polymorphic derived objects by value (`Base b = derived;`) triggers C++ Object Slicing — pass by pointer or reference!",
            {},
            [
                {
                    "stem": "Why do C++ guidelines prefer `std::unique_ptr` over `std::shared_ptr` by default?",
                    "options": {
                        "A": "shared_ptr cannot hold objects",
                        "B": "unique_ptr enforces clear single ownership with zero atomic reference-counting overhead",
                        "C": "unique_ptr enables cycles",
                        "D": "shared_ptr allocates on stack only",
                    },
                    "correct_option": "B",
                    "explanation": "Exclusive ownership avoids control-block allocations, atomic increments, and reference cycles.",
                },
                {
                    "stem": "Which garbage collection defect affects PURE reference counting without a cycle detector?",
                    "options": {"A": "Null pointer dereference", "B": "Circular self-referencing islands (A <-> B) stay at refcount >= 1 and leak", "C": "Stack overflow", "D": "Slicing"},
                    "correct_option": "B",
                    "explanation": "Mutually referencing unreachable objects keep non-zero counts unless a tracing collector intervenes.",
                },
            ],
        ),
        _lesson(
            "cs_oop",
            "OOP Language Internals: Contracts, MRO & Immutability",
            "OOP",
            "Handle `equals`/`hashCode`, diamond multiple inheritance (`C3 MRO` vs virtual inheritance), and thread-safe Value Objects.",
            [
                "Java `equals`/`hashCode` contract: equal objects MUST return identical `hashCode()`, and hash keys must stay immutable inside HashMaps.",
                "Python resolves multiple-inheritance diamonds deterministically via C3 Linearization (`Class.__mro__`).",
                "C++ resolves diamond ambiguity using virtual inheritance (`class B : virtual public A`) so one shared base exists.",
                "Immutable Value Objects (`record` in Java, `@dataclass(frozen=True)` in Python) guarantee thread-safety and hash stability.",
            ],
            "Mutating a field used inside `hashCode()` while an object sits in a `HashSet` orphans it inside the wrong hash bucket!",
            {
                "default_lang": "python",
                "stdin": "",
                "expected_output": "MRO: ['D', 'B', 'C', 'A', 'object']\nCall path: B -> C -> A",
                "python": (
                    "class A:\n"
                    "    def f(self): return ['A']\n"
                    "class B(A):\n"
                    "    def f(self): return ['B'] + super().f()\n"
                    "class C(A):\n"
                    "    def f(self): return ['C'] + super().f()\n"
                    "class D(B, C):\n"
                    "    pass\n"
                    "print('MRO:', [c.__name__ for c in D.__mro__])\n"
                    "print('Call path:', ' -> '.join(D().f()))\n"
                ),
            },
            [
                {
                    "stem": "What happens in Java if a class overrides `equals()` without overriding `hashCode()` and is placed into a `HashSet`?",
                    "options": {
                        "A": "Compile error",
                        "B": "Logically equal instances yield different hash buckets, causing missed lookups and duplicate set entries",
                        "C": "JVM disables equals()",
                        "D": "Private fields leak",
                    },
                    "correct_option": "B",
                    "explanation": "Hash collections inspect `hashCode()` first to pick buckets before checking `equals()`.",
                },
                {
                    "stem": "How does Python resolve diamond method lookup across `class D(B, C)` where both B and C inherit from A?",
                    "options": {"A": "Alphabetical order", "B": "C3 Linearization Method Resolution Order (MRO)", "C": "Random branch", "D": "Disallows multiple inheritance"},
                    "correct_option": "B",
                    "explanation": "C3 MRO guarantees monotonic precedence visiting D -> B -> C -> A without duplicating A.",
                },
            ],
        ),
    ]

    assert len(lessons) == 44, f"Expected 44 lessons (4 per node), got {len(lessons)}"
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(lessons, f, indent=2, ensure_ascii=False)
    print(f"Generated and verified {len(lessons)} Pack 1 Lesson Cards -> {OUT_PATH}")
    return lessons


if __name__ == "__main__":
    build_lessons()
