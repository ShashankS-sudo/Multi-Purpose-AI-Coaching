"""
Reference solutions in Java, C++, and C for all 60 placement coding problems.
Each solution drops cleanly into its corresponding starter_code template so
learners can read, copy, and run the unlocked solution in any of the 4 languages.
"""
from __future__ import annotations


def _inject_before_main(starter: str, marker: str, replacement: str) -> str:
    if marker not in starter:
        raise ValueError(f"Marker not found in starter:\n{marker}\n---\n{starter[:200]}")
    return starter.replace(marker, replacement, 1)


def _replace_body(starter: str, start_sig: str, return_marker: str, new_fn: str) -> str:
    idx = starter.find(start_sig)
    if idx == -1:
        raise ValueError(f"Signature '{start_sig}' not found")
    end_idx = starter.find(return_marker, idx)
    if end_idx == -1:
        raise ValueError(f"End marker '{return_marker}' not found after '{start_sig}'")
    end_brace = starter.find("}", end_idx + len(return_marker))
    if end_brace == -1:
        raise ValueError("Closing brace not found")
    return starter[:idx] + new_fn + starter[end_brace + 1 :]


# Map: slug -> {"java": (start_sig, end_marker, fn_impl), "cpp": ..., "c": ...}
# Using starter template replacement ensures 100% consistent main() I/O and class/fn names.
SOLUTIONS: dict[str, dict[str, tuple[str, str, str]]] = {
    "two-sum": {
        "java": (
            "public static int[] twoSum",
            "return new int[0];",
            """public static int[] twoSum(int[] nums, int target) {
        Map<Integer, Integer> seen = new HashMap<>();
        for (int i = 0; i < nums.length; i++) {
            int need = target - nums[i];
            if (seen.containsKey(need)) return new int[]{seen.get(need), i};
            seen.put(nums[i], i);
        }
        return new int[0];
    }""",
        ),
        "cpp": (
            "vector<int> twoSum",
            "return {};",
            """vector<int> twoSum(vector<int>& nums, int target) {
    unordered_map<int, int> seen;
    for (int i = 0; i < (int)nums.size(); ++i) {
        auto it = seen.find(target - nums[i]);
        if (it != seen.end()) return {it->second, i};
        seen[nums[i]] = i;
    }
    return {};
}""",
        ),
        "c": (
            "void two_sum",
            "// Print space-separated result here",
            """void two_sum(int* nums, int n, int target) {
    for (int i = 0; i < n; ++i) {
        for (int j = i + 1; j < n; ++j) {
            if (nums[i] + nums[j] == target) {
                printf("%d %d", i, j);
                return;
            }
        }
    }
}""",
        ),
    },
    "valid-palindrome": {
        "java": (
            "public static boolean isPalindrome",
            "return false;",
            """public static boolean isPalindrome(String s) {
        int l = 0, r = s.length() - 1;
        while (l < r) {
            while (l < r && !Character.isLetterOrDigit(s.charAt(l))) l++;
            while (l < r && !Character.isLetterOrDigit(s.charAt(r))) r--;
            if (Character.toLowerCase(s.charAt(l)) != Character.toLowerCase(s.charAt(r))) return false;
            l++; r--;
        }
        return true;
    }""",
        ),
        "cpp": (
            "bool isPalindrome",
            "return false;",
            """bool isPalindrome(const string& s) {
    int l = 0, r = (int)s.size() - 1;
    while (l < r) {
        while (l < r && !isalnum((unsigned char)s[l])) l++;
        while (l < r && !isalnum((unsigned char)s[r])) r--;
        if (tolower((unsigned char)s[l]) != tolower((unsigned char)s[r])) return false;
        l++; r--;
    }
    return true;
}""",
        ),
        "c": (
            "bool is_palindrome",
            "return false;",
            """bool is_palindrome(const char* s) {
    int l = 0, r = (int)strlen(s) - 1;
    while (l < r) {
        while (l < r && !((s[l]>='a'&&s[l]<='z')||(s[l]>='A'&&s[l]<='Z')||(s[l]>='0'&&s[l]<='9'))) l++;
        while (l < r && !((s[r]>='a'&&s[r]<='z')||(s[r]>='A'&&s[r]<='Z')||(s[r]>='0'&&s[r]<='9'))) r--;
        char a = (s[l]>='A'&&s[l]<='Z') ? (char)(s[l]+32) : s[l];
        char b = (s[r]>='A'&&s[r]<='Z') ? (char)(s[r]+32) : s[r];
        if (a != b) return false;
        l++; r--;
    }
    return true;
}""",
        ),
    },
    "max-subarray": {
        "java": (
            "public static int maxSubArray",
            "return 0;",
            """public static int maxSubArray(int[] nums) {
        int cur = nums[0], best = nums[0];
        for (int i = 1; i < nums.length; i++) {
            cur = Math.max(nums[i], cur + nums[i]);
            best = Math.max(best, cur);
        }
        return best;
    }""",
        ),
        "cpp": (
            "int maxSubArray",
            "return 0;",
            """int maxSubArray(vector<int>& nums) {
    int cur = nums[0], best = nums[0];
    for (size_t i = 1; i < nums.size(); ++i) {
        cur = max(nums[i], cur + nums[i]);
        best = max(best, cur);
    }
    return best;
}""",
        ),
        "c": (
            "int max_sub_array",
            "return 0;",
            """int max_sub_array(const int* nums, int n) {
    int cur = nums[0], best = nums[0];
    for (int i = 1; i < n; ++i) {
        cur = nums[i] > cur + nums[i] ? nums[i] : cur + nums[i];
        if (cur > best) best = cur;
    }
    return best;
}""",
        ),
    },
    "best-time-stock": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int mn = Integer.MAX_VALUE, best = 0;
        for (int x : nums) {
            if (x < mn) mn = x;
            best = Math.max(best, x - mn);
        }
        return best;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int mn = INT_MAX, best = 0;
    for (int x : nums) {
        mn = min(mn, x);
        best = max(best, x - mn);
    }
    return best;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int mn = INT_MAX, best = 0;
    for (int i = 0; i < n; ++i) {
        if (nums[i] < mn) mn = nums[i];
        if (nums[i] - mn > best) best = nums[i] - mn;
    }
    return best;
}""",
        ),
    },
    "contains-duplicate": {
        "java": (
            "public static boolean solve",
            "return false;",
            """public static boolean solve(int[] nums) {
        Set<Integer> seen = new HashSet<>();
        for (int x : nums) if (!seen.add(x)) return true;
        return false;
    }""",
        ),
        "cpp": (
            "bool solve",
            "return false;",
            """bool solve(vector<int>& nums) {
    unordered_set<int> seen;
    for (int x : nums) if (!seen.insert(x).second) return true;
    return false;
}""",
        ),
        "c": (
            "bool solve",
            "return false;",
            """static int _cmp_i(const void* a, const void* b) {
    int x = *(const int*)a, y = *(const int*)b;
    return (x > y) - (x < y);
}
bool solve(const int* nums, int n) {
    int* cp = (int*)malloc((size_t)(n > 0 ? n : 1) * sizeof(int));
    memcpy(cp, nums, (size_t)n * sizeof(int));
    qsort(cp, (size_t)n, sizeof(int), _cmp_i);
    bool dup = false;
    for (int i = 1; i < n; ++i) if (cp[i] == cp[i - 1]) { dup = true; break; }
    free(cp);
    return dup;
}""",
        ),
    },
    "missing-number": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int n = nums.length, x = n;
        for (int i = 0; i < n; i++) x ^= i ^ nums[i];
        return x;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int n = (int)nums.size(), x = n;
    for (int i = 0; i < n; ++i) x ^= i ^ nums[i];
    return x;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int x = n;
    for (int i = 0; i < n; ++i) x ^= i ^ nums[i];
    return x;
}""",
        ),
    },
    "single-number": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int res = 0;
        for (int x : nums) res ^= x;
        return res;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int res = 0;
    for (int x : nums) res ^= x;
    return res;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int res = 0;
    for (int i = 0; i < n; ++i) res ^= nums[i];
    return res;
}""",
        ),
    },
    "majority-element": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int cand = 0, cnt = 0;
        for (int x : nums) {
            if (cnt == 0) cand = x;
            cnt += (x == cand) ? 1 : -1;
        }
        return cand;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int cand = 0, cnt = 0;
    for (int x : nums) {
        if (cnt == 0) cand = x;
        cnt += (x == cand) ? 1 : -1;
    }
    return cand;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int cand = 0, cnt = 0;
    for (int i = 0; i < n; ++i) {
        if (cnt == 0) cand = nums[i];
        cnt += (nums[i] == cand) ? 1 : -1;
    }
    return cand;
}""",
        ),
    },
    "move-zeroes": {
        "java": (
            "public static String solve",
            'return "";',
            """public static String solve(int[] nums) {
        int w = 0;
        for (int x : nums) if (x != 0) nums[w++] = x;
        while (w < nums.length) nums[w++] = 0;
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < nums.length; i++) sb.append(i > 0 ? " " : "").append(nums[i]);
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """string solve(vector<int>& nums) {
    int w = 0;
    for (int x : nums) if (x != 0) nums[w++] = x;
    while (w < (int)nums.size()) nums[w++] = 0;
    string out;
    for (size_t i = 0; i < nums.size(); ++i) { if (i) out += ' '; out += to_string(nums[i]); }
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Modify or print space-separated output here",
            """void solve(int* nums, int n) {
    int w = 0;
    for (int i = 0; i < n; ++i) if (nums[i] != 0) nums[w++] = nums[i];
    while (w < n) nums[w++] = 0;
    for (int i = 0; i < n; ++i) printf("%s%d", i ? " " : "", nums[i]);
}""",
        ),
    },
    "second-largest": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        long f = Long.MIN_VALUE, s = Long.MIN_VALUE;
        for (int x : nums) {
            if (x > f) { s = f; f = x; }
            else if (x < f && x > s) s = x;
        }
        return s == Long.MIN_VALUE ? -1 : (int) s;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    long long f = LLONG_MIN, s = LLONG_MIN;
    for (int x : nums) {
        if (x > f) { s = f; f = x; }
        else if (x < f && x > s) s = x;
    }
    return s == LLONG_MIN ? -1 : (int)s;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    long long f = LLONG_MIN, s = LLONG_MIN;
    for (int i = 0; i < n; ++i) {
        if (nums[i] > f) { s = f; f = nums[i]; }
        else if (nums[i] < f && nums[i] > s) s = nums[i];
    }
    return s == LLONG_MIN ? -1 : (int)s;
}""",
        ),
    },
    "product-except-self": {
        "java": (
            "public static String solve",
            'return "";',
            """public static String solve(int[] nums) {
        int n = nums.length;
        int[] res = new int[n];
        int pref = 1;
        for (int i = 0; i < n; i++) { res[i] = pref; pref *= nums[i]; }
        int suff = 1;
        for (int i = n - 1; i >= 0; i--) { res[i] *= suff; suff *= nums[i]; }
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < n; i++) sb.append(i > 0 ? " " : "").append(res[i]);
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """string solve(vector<int>& nums) {
    int n = (int)nums.size();
    vector<int> res(n, 1);
    int pref = 1;
    for (int i = 0; i < n; ++i) { res[i] = pref; pref *= nums[i]; }
    int suff = 1;
    for (int i = n - 1; i >= 0; --i) { res[i] *= suff; suff *= nums[i]; }
    string out;
    for (int i = 0; i < n; ++i) { if (i) out += ' '; out += to_string(res[i]); }
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Modify or print space-separated output here",
            """void solve(int* nums, int n) {
    int* res = (int*)malloc((size_t)n * sizeof(int));
    int pref = 1, suff = 1;
    for (int i = 0; i < n; ++i) { res[i] = pref; pref *= nums[i]; }
    for (int i = n - 1; i >= 0; --i) { res[i] *= suff; suff *= nums[i]; }
    for (int i = 0; i < n; ++i) printf("%s%d", i ? " " : "", res[i]);
    free(res);
}""",
        ),
    },
    "container-most-water": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int l = 0, r = nums.length - 1, best = 0;
        while (l < r) {
            best = Math.max(best, Math.min(nums[l], nums[r]) * (r - l));
            if (nums[l] < nums[r]) l++; else r--;
        }
        return best;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int l = 0, r = (int)nums.size() - 1, best = 0;
    while (l < r) {
        best = max(best, min(nums[l], nums[r]) * (r - l));
        if (nums[l] < nums[r]) l++; else r--;
    }
    return best;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int l = 0, r = n - 1, best = 0;
    while (l < r) {
        int h = nums[l] < nums[r] ? nums[l] : nums[r];
        if (h * (r - l) > best) best = h * (r - l);
        if (nums[l] < nums[r]) l++; else r--;
    }
    return best;
}""",
        ),
    },
    "trapping-rain-water": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int l = 0, r = nums.length - 1, lm = 0, rm = 0, ans = 0;
        while (l < r) {
            if (nums[l] < nums[r]) { lm = Math.max(lm, nums[l]); ans += lm - nums[l++]; }
            else { rm = Math.max(rm, nums[r]); ans += rm - nums[r--]; }
        }
        return ans;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int l = 0, r = (int)nums.size() - 1, lm = 0, rm = 0, ans = 0;
    while (l < r) {
        if (nums[l] < nums[r]) { lm = max(lm, nums[l]); ans += lm - nums[l++]; }
        else { rm = max(rm, nums[r]); ans += rm - nums[r--]; }
    }
    return ans;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int l = 0, r = n - 1, lm = 0, rm = 0, ans = 0;
    while (l < r) {
        if (nums[l] < nums[r]) { if (nums[l] > lm) lm = nums[l]; ans += lm - nums[l++]; }
        else { if (nums[r] > rm) rm = nums[r]; ans += rm - nums[r--]; }
    }
    return ans;
}""",
        ),
    },
    "longest-consecutive-seq": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        Set<Integer> s = new HashSet<>();
        for (int x : nums) s.add(x);
        int best = 0;
        for (int x : s) {
            if (!s.contains(x - 1)) {
                int y = x;
                while (s.contains(y)) y++;
                best = Math.max(best, y - x);
            }
        }
        return best;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    unordered_set<int> s(nums.begin(), nums.end());
    int best = 0;
    for (int x : s) {
        if (!s.count(x - 1)) {
            int y = x;
            while (s.count(y)) y++;
            best = max(best, y - x);
        }
    }
    return best;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """static int _cmp_i(const void* a, const void* b) {
    int x = *(const int*)a, y = *(const int*)b;
    return (x > y) - (x < y);
}
int solve(const int* nums, int n) {
    if (n == 0) return 0;
    int* a = (int*)malloc((size_t)n * sizeof(int));
    memcpy(a, nums, (size_t)n * sizeof(int));
    qsort(a, (size_t)n, sizeof(int), _cmp_i);
    int cur = 1, best = 1;
    for (int i = 1; i < n; ++i) {
        if (a[i] == a[i - 1]) continue;
        cur = (a[i] == a[i - 1] + 1) ? cur + 1 : 1;
        if (cur > best) best = cur;
    }
    free(a);
    return best;
}""",
        ),
    },
    "find-peak-element": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        for (int i = 0; i < nums.length; i++) {
            long l = i > 0 ? nums[i - 1] : Long.MIN_VALUE;
            long r = i + 1 < nums.length ? nums[i + 1] : Long.MIN_VALUE;
            if (nums[i] > l && nums[i] > r) return i;
        }
        return 0;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    for (int i = 0; i < (int)nums.size(); ++i) {
        long long l = i > 0 ? nums[i - 1] : LLONG_MIN;
        long long r = i + 1 < (int)nums.size() ? nums[i + 1] : LLONG_MIN;
        if (nums[i] > l && nums[i] > r) return i;
    }
    return 0;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    for (int i = 0; i < n; ++i) {
        long long l = i > 0 ? nums[i - 1] : LLONG_MIN;
        long long r = i + 1 < n ? nums[i + 1] : LLONG_MIN;
        if (nums[i] > l && nums[i] > r) return i;
    }
    return 0;
}""",
        ),
    },
    "sort-colors": {
        "java": (
            "public static String solve",
            'return "";',
            """public static String solve(int[] nums) {
        int l = 0, m = 0, r = nums.length - 1;
        while (m <= r) {
            if (nums[m] == 0) { int t = nums[l]; nums[l++] = nums[m]; nums[m++] = t; }
            else if (nums[m] == 1) m++;
            else { int t = nums[m]; nums[m] = nums[r]; nums[r--] = t; }
        }
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < nums.length; i++) sb.append(i > 0 ? " " : "").append(nums[i]);
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """string solve(vector<int>& nums) {
    int l = 0, m = 0, r = (int)nums.size() - 1;
    while (m <= r) {
        if (nums[m] == 0) swap(nums[l++], nums[m++]);
        else if (nums[m] == 1) m++;
        else swap(nums[m], nums[r--]);
    }
    string out;
    for (size_t i = 0; i < nums.size(); ++i) { if (i) out += ' '; out += to_string(nums[i]); }
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Modify or print space-separated output here",
            """void solve(int* nums, int n) {
    int l = 0, m = 0, r = n - 1;
    while (m <= r) {
        if (nums[m] == 0) { int t = nums[l]; nums[l++] = nums[m]; nums[m++] = t; }
        else if (nums[m] == 1) m++;
        else { int t = nums[m]; nums[m] = nums[r]; nums[r--] = t; }
    }
    for (int i = 0; i < n; ++i) printf("%s%d", i ? " " : "", nums[i]);
}""",
        ),
    },
    "equilibrium-index": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        long tot = 0, left = 0;
        for (int x : nums) tot += x;
        for (int i = 0; i < nums.length; i++) {
            if (left == tot - left - nums[i]) return i;
            left += nums[i];
        }
        return -1;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    long long tot = 0, left = 0;
    for (int x : nums) tot += x;
    for (int i = 0; i < (int)nums.size(); ++i) {
        if (left == tot - left - nums[i]) return i;
        left += nums[i];
    }
    return -1;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    long long tot = 0, left = 0;
    for (int i = 0; i < n; ++i) tot += nums[i];
    for (int i = 0; i < n; ++i) {
        if (left == tot - left - nums[i]) return i;
        left += nums[i];
    }
    return -1;
}""",
        ),
    },
    "max-product-subarray": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int mx = nums[0], mn = nums[0], ans = nums[0];
        for (int i = 1; i < nums.length; i++) {
            int x = nums[i], a = mx * x, b = mn * x;
            mx = Math.max(x, Math.max(a, b));
            mn = Math.min(x, Math.min(a, b));
            ans = Math.max(ans, mx);
        }
        return ans;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int mx = nums[0], mn = nums[0], ans = nums[0];
    for (size_t i = 1; i < nums.size(); ++i) {
        int x = nums[i], a = mx * x, b = mn * x;
        mx = max({x, a, b}); mn = min({x, a, b});
        ans = max(ans, mx);
    }
    return ans;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int mx = nums[0], mn = nums[0], ans = nums[0];
    for (int i = 1; i < n; ++i) {
        int x = nums[i], a = mx * x, b = mn * x;
        mx = x > (a > b ? a : b) ? x : (a > b ? a : b);
        mn = x < (a < b ? a : b) ? x : (a < b ? a : b);
        if (mx > ans) ans = mx;
    }
    return ans;
}""",
        ),
    },
    "leaders-in-array": {
        "java": (
            "public static String solve",
            'return "";',
            """public static String solve(int[] nums) {
        List<Integer> res = new ArrayList<>();
        int mx = Integer.MIN_VALUE;
        for (int i = nums.length - 1; i >= 0; i--) {
            if (nums[i] >= mx) { res.add(nums[i]); mx = nums[i]; }
        }
        Collections.reverse(res);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < res.size(); i++) sb.append(i > 0 ? " " : "").append(res.get(i));
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """string solve(vector<int>& nums) {
    vector<int> res; int mx = INT_MIN;
    for (int i = (int)nums.size() - 1; i >= 0; --i) {
        if (nums[i] >= mx) { res.push_back(nums[i]); mx = nums[i]; }
    }
    reverse(res.begin(), res.end());
    string out;
    for (size_t i = 0; i < res.size(); ++i) { if (i) out += ' '; out += to_string(res[i]); }
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Modify or print space-separated output here",
            """void solve(int* nums, int n) {
    int* res = (int*)malloc((size_t)n * sizeof(int));
    int cnt = 0, mx = INT_MIN;
    for (int i = n - 1; i >= 0; --i) {
        if (nums[i] >= mx) { res[cnt++] = nums[i]; mx = nums[i]; }
    }
    for (int i = cnt - 1; i >= 0; --i) printf("%s%d", i == cnt - 1 ? "" : " ", res[i]);
    free(res);
}""",
        ),
    },
    "min-in-rotated-sorted": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(int[] nums) {
        int l = 0, r = nums.length - 1;
        while (l < r) {
            int m = (l + r) / 2;
            if (nums[m] > nums[r]) l = m + 1; else r = m;
        }
        return nums[l];
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(vector<int>& nums) {
    int l = 0, r = (int)nums.size() - 1;
    while (l < r) {
        int m = (l + r) / 2;
        if (nums[m] > nums[r]) l = m + 1; else r = m;
    }
    return nums[l];
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const int* nums, int n) {
    int l = 0, r = n - 1;
    while (l < r) {
        int m = (l + r) / 2;
        if (nums[m] > nums[r]) l = m + 1; else r = m;
    }
    return nums[l];
}""",
        ),
    },
    "rotate-array-k": {
        "java": (
            "public static int[] rotate",
            "return new int[0];",
            """public static int[] rotate(int[] nums, int k) {
        int n = nums.length;
        if (n == 0) return nums;
        k %= n;
        int[] res = new int[n];
        for (int i = 0; i < n; i++) res[(i + k) % n] = nums[i];
        return res;
    }""",
        ),
        "cpp": (
            "vector<int> rotate",
            "return {};",
            """vector<int> rotate(vector<int>& nums, int k) {
    int n = (int)nums.size();
    if (n == 0) return nums;
    k %= n;
    vector<int> res(n);
    for (int i = 0; i < n; ++i) res[(i + k) % n] = nums[i];
    return res;
}""",
        ),
        "c": (
            "void rotate",
            "// Print space-separated result here",
            """void rotate(int* nums, int n, int k) {
    if (n == 0) return;
    k %= n;
    for (int i = 0; i < n; ++i) printf("%s%d", i ? " " : "", nums[(n - k + i) % n]);
}""",
        ),
    },
    "binary-search": {
        "java": (
            "public static int search",
            "return 0;",
            """public static int search(int[] nums, int target) {
        int l = 0, r = nums.length - 1;
        while (l <= r) {
            int m = l + (r - l) / 2;
            if (nums[m] == target) return m;
            if (nums[m] < target) l = m + 1; else r = m - 1;
        }
        return -1;
    }""",
        ),
        "cpp": (
            "int search",
            "return 0;",
            """int search(vector<int>& nums, int target) {
    int l = 0, r = (int)nums.size() - 1;
    while (l <= r) {
        int m = l + (r - l) / 2;
        if (nums[m] == target) return m;
        if (nums[m] < target) l = m + 1; else r = m - 1;
    }
    return -1;
}""",
        ),
        "c": (
            "int search",
            "return 0;",
            """int search(const int* nums, int n, int target) {
    int l = 0, r = n - 1;
    while (l <= r) {
        int m = l + (r - l) / 2;
        if (nums[m] == target) return m;
        if (nums[m] < target) l = m + 1; else r = m - 1;
    }
    return -1;
}""",
        ),
    },
    "subarray-sum-k": {
        "java": (
            "public static int subarraySum",
            "return 0;",
            """public static int subarraySum(int[] nums, int k) {
        Map<Integer, Integer> cnt = new HashMap<>();
        cnt.put(0, 1);
        int s = 0, ans = 0;
        for (int x : nums) {
            s += x;
            ans += cnt.getOrDefault(s - k, 0);
            cnt.put(s, cnt.getOrDefault(s, 0) + 1);
        }
        return ans;
    }""",
        ),
        "cpp": (
            "int subarraySum",
            "return 0;",
            """int subarraySum(vector<int>& nums, int k) {
    unordered_map<int, int> cnt;
    cnt[0] = 1;
    int s = 0, ans = 0;
    for (int x : nums) {
        s += x;
        ans += cnt[s - k];
        cnt[s]++;
    }
    return ans;
}""",
        ),
        "c": (
            "int subarray_sum",
            "return 0;",
            """int subarray_sum(const int* nums, int n, int k) {
    int ans = 0;
    for (int i = 0; i < n; ++i) {
        int s = 0;
        for (int j = i; j < n; ++j) {
            s += nums[j];
            if (s == k) ans++;
        }
    }
    return ans;
}""",
        ),
    },
    "kth-largest-element": {
        "java": (
            "public static int findKthLargest",
            "return 0;",
            """public static int findKthLargest(int[] nums, int k) {
        PriorityQueue<Integer> pq = new PriorityQueue<>();
        for (int x : nums) {
            pq.offer(x);
            if (pq.size() > k) pq.poll();
        }
        return pq.peek();
    }""",
        ),
        "cpp": (
            "int findKthLargest",
            "return 0;",
            """int findKthLargest(vector<int>& nums, int k) {
    nth_element(nums.begin(), nums.begin() + (nums.size() - k), nums.end());
    return nums[nums.size() - k];
}""",
        ),
        "c": (
            "int find_kth_largest",
            "return 0;",
            """static int _cmp_d(const void* a, const void* b) {
    int x = *(const int*)a, y = *(const int*)b;
    return (y > x) - (y < x);
}
int find_kth_largest(const int* nums, int n, int k) {
    int* cp = (int*)malloc((size_t)n * sizeof(int));
    memcpy(cp, nums, (size_t)n * sizeof(int));
    qsort(cp, (size_t)n, sizeof(int), _cmp_d);
    int ans = cp[k - 1];
    free(cp);
    return ans;
}""",
        ),
    },
    "max-sum-window-k": {
        "java": (
            "public static int maxWindow",
            "return 0;",
            """public static int maxWindow(int[] nums, int k) {
        int cur = 0;
        for (int i = 0; i < k; i++) cur += nums[i];
        int best = cur;
        for (int i = k; i < nums.length; i++) {
            cur += nums[i] - nums[i - k];
            best = Math.max(best, cur);
        }
        return best;
    }""",
        ),
        "cpp": (
            "int maxWindow",
            "return 0;",
            """int maxWindow(vector<int>& nums, int k) {
    int cur = 0;
    for (int i = 0; i < k; ++i) cur += nums[i];
    int best = cur;
    for (int i = k; i < (int)nums.size(); ++i) {
        cur += nums[i] - nums[i - k];
        best = max(best, cur);
    }
    return best;
}""",
        ),
        "c": (
            "int max_window",
            "return 0;",
            """int max_window(const int* nums, int n, int k) {
    int cur = 0;
    for (int i = 0; i < k; ++i) cur += nums[i];
    int best = cur;
    for (int i = k; i < n; ++i) {
        cur += nums[i] - nums[i - k];
        if (cur > best) best = cur;
    }
    return best;
}""",
        ),
    },
    "merge-intervals": {
        "java": (
            "public static int[][] merge",
            "return new int[0][0];",
            """public static int[][] merge(int[][] intervals) {
        Arrays.sort(intervals, (a, b) -> a[0] != b[0] ? Integer.compare(a[0], b[0]) : Integer.compare(a[1], b[1]));
        List<int[]> res = new ArrayList<>();
        for (int[] iv : intervals) {
            if (res.isEmpty() || res.get(res.size() - 1)[1] < iv[0]) res.add(new int[]{iv[0], iv[1]});
            else res.get(res.size() - 1)[1] = Math.max(res.get(res.size() - 1)[1], iv[1]);
        }
        return res.toArray(new int[0][]);
    }""",
        ),
        "cpp": (
            "vector<vector<int>> mergeIntervals",
            "return {};",
            """vector<vector<int>> mergeIntervals(vector<vector<int>>& intervals) {
    sort(intervals.begin(), intervals.end());
    vector<vector<int>> res;
    for (const auto& iv : intervals) {
        if (res.empty() || res.back()[1] < iv[0]) res.push_back(iv);
        else res.back()[1] = max(res.back()[1], iv[1]);
    }
    return res;
}""",
        ),
        "c": (
            "void merge_intervals",
            "// Sort and print merged intervals:",
            """static int _cmp_iv(const void* a, const void* b) {
    const Interval *x = (const Interval*)a, *y = (const Interval*)b;
    return x->start != y->start ? (x->start > y->start ? 1 : -1) : (x->end > y->end ? 1 : (x->end < y->end ? -1 : 0));
}
void merge_intervals(Interval* ivs, int n) {
    if (n <= 0) return;
    qsort(ivs, (size_t)n, sizeof(Interval), _cmp_iv);
    int cs = ivs[0].start, ce = ivs[0].end;
    for (int i = 1; i < n; ++i) {
        if (ivs[i].start <= ce) { if (ivs[i].end > ce) ce = ivs[i].end; }
        else { printf("%d %d\\n", cs, ce); cs = ivs[i].start; ce = ivs[i].end; }
    }
    printf("%d %d\\n", cs, ce);
}""",
        ),
    },
    # --- Strings (13 problems) ---
    "valid-anagram": {
        "java": (
            "public static boolean solve",
            "return false;",
            """public static boolean solve(String s1, String s2) {
        if (s1.length() != s2.length()) return false;
        int[] c = new int[256];
        for (int i = 0; i < s1.length(); i++) { c[s1.charAt(i)]++; c[s2.charAt(i)]--; }
        for (int x : c) if (x != 0) return false;
        return true;
    }""",
        ),
        "cpp": (
            "bool solve",
            "return false;",
            """bool solve(const string& s1, const string& s2) {
    if (s1.size() != s2.size()) return false;
    int c[256] = {};
    for (size_t i = 0; i < s1.size(); ++i) { c[(unsigned char)s1[i]]++; c[(unsigned char)s2[i]]--; }
    for (int x : c) if (x != 0) return false;
    return true;
}""",
        ),
        "c": (
            "bool solve",
            "return false;",
            """bool solve(const char* s1, const char* s2) {
    if (strlen(s1) != strlen(s2)) return false;
    int c[256] = {0};
    for (int i = 0; s1[i]; ++i) { c[(unsigned char)s1[i]]++; c[(unsigned char)s2[i]]--; }
    for (int i = 0; i < 256; ++i) if (c[i] != 0) return false;
    return true;
}""",
        ),
    },
    "reverse-words": {
        "java": (
            "public static String solve",
            'return "";',
            """public static String solve(String s) {
        String[] parts = s.trim().split("\\\\s+");
        StringBuilder sb = new StringBuilder();
        for (int i = parts.length - 1; i >= 0; i--) {
            if (sb.length() > 0) sb.append(' ');
            sb.append(parts[i]);
        }
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """string solve(const string& s) {
    vector<string> words;
    size_t i = 0, n = s.size();
    while (i < n) {
        while (i < n && isspace((unsigned char)s[i])) i++;
        size_t j = i;
        while (j < n && !isspace((unsigned char)s[j])) j++;
        if (j > i) words.push_back(s.substr(i, j - i));
        i = j;
    }
    string out;
    for (int k = (int)words.size() - 1; k >= 0; --k) {
        if (!out.empty()) out += ' ';
        out += words[k];
    }
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Print result string here",
            """void solve(const char* s) {
    int n = (int)strlen(s);
    char* cp = (char*)malloc((size_t)n + 1);
    memcpy(cp, s, (size_t)n + 1);
    const char* words[10005];
    int cnt = 0, i = 0;
    while (i < n) {
        while (i < n && (cp[i] == ' ' || cp[i] == '\\t')) cp[i++] = '\\0';
        if (i < n) { words[cnt++] = &cp[i]; while (i < n && cp[i] != ' ' && cp[i] != '\\t') i++; }
    }
    for (int k = cnt - 1; k >= 0; --k) printf("%s%s", k == cnt - 1 ? "" : " ", words[k]);
    printf("\\n");
    free(cp);
}""",
        ),
    },
    "longest-substr-no-repeat": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(String s) {
        int[] last = new int[256];
        for (int i = 0; i < 256; i++) last[i] = -1;
        int l = 0, best = 0;
        for (int r = 0; r < s.length(); r++) {
            char ch = s.charAt(r);
            if (last[ch] >= l) l = last[ch] + 1;
            last[ch] = r;
            best = Math.max(best, r - l + 1);
        }
        return best;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(const string& s) {
    vector<int> last(256, -1);
    int l = 0, best = 0;
    for (int r = 0; r < (int)s.size(); ++r) {
        unsigned char ch = (unsigned char)s[r];
        if (last[ch] >= l) l = last[ch] + 1;
        last[ch] = r;
        best = max(best, r - l + 1);
    }
    return best;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const char* s) {
    int last[256];
    for (int i = 0; i < 256; ++i) last[i] = -1;
    int l = 0, best = 0;
    for (int r = 0; s[r]; ++r) {
        unsigned char ch = (unsigned char)s[r];
        if (last[ch] >= l) l = last[ch] + 1;
        last[ch] = r;
        if (r - l + 1 > best) best = r - l + 1;
    }
    return best;
}""",
        ),
    },
    "valid-parentheses": {
        "java": (
            "public static boolean solve",
            "return false;",
            """public static boolean solve(String s) {
        char[] st = new char[s.length()];
        int top = 0;
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (ch == '(') st[top++] = ')';
            else if (ch == '[') st[top++] = ']';
            else if (ch == '{') st[top++] = '}';
            else if (top == 0 || st[--top] != ch) return false;
        }
        return top == 0;
    }""",
        ),
        "cpp": (
            "bool solve",
            "return false;",
            """bool solve(const string& s) {
    stack<char> st;
    for (char ch : s) {
        if (ch == '(') st.push(')');
        else if (ch == '[') st.push(']');
        else if (ch == '{') st.push('}');
        else {
            if (st.empty() || st.top() != ch) return false;
            st.pop();
        }
    }
    return st.empty();
}""",
        ),
        "c": (
            "bool solve",
            "return false;",
            """bool solve(const char* s) {
    int n = (int)strlen(s), top = 0;
    char* st = (char*)malloc((size_t)n + 1);
    bool ok = true;
    for (int i = 0; i < n; ++i) {
        char ch = s[i];
        if (ch == '(') st[top++] = ')';
        else if (ch == '[') st[top++] = ']';
        else if (ch == '{') st[top++] = '}';
        else if (top == 0 || st[--top] != ch) { ok = false; break; }
    }
    free(st);
    return ok && top == 0;
}""",
        ),
    },
    "first-unique-char": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(String s) {
        int[] cnt = new int[256];
        for (int i = 0; i < s.length(); i++) cnt[s.charAt(i)]++;
        for (int i = 0; i < s.length(); i++) if (cnt[s.charAt(i)] == 1) return i;
        return -1;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(const string& s) {
    int cnt[256] = {};
    for (unsigned char ch : s) cnt[ch]++;
    for (int i = 0; i < (int)s.size(); ++i) if (cnt[(unsigned char)s[i]] == 1) return i;
    return -1;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const char* s) {
    int cnt[256] = {0};
    for (int i = 0; s[i]; ++i) cnt[(unsigned char)s[i]]++;
    for (int i = 0; s[i]; ++i) if (cnt[(unsigned char)s[i]] == 1) return i;
    return -1;
}""",
        ),
    },
    "longest-common-prefix": {
        "java": (
            "public static String longestCommonPrefix",
            'return "NONE";',
            """public static String longestCommonPrefix(String[] strs) {
        if (strs.length == 0) return "NONE";
        String pref = strs[0];
        for (int i = 1; i < strs.length; i++) {
            while (!strs[i].startsWith(pref)) {
                pref = pref.substring(0, pref.length() - 1);
                if (pref.isEmpty()) return "NONE";
            }
        }
        return pref.isEmpty() ? "NONE" : pref;
    }""",
        ),
        "cpp": (
            "string longestCommonPrefix",
            'return "NONE";',
            """string longestCommonPrefix(const vector<string>& strs) {
    if (strs.empty()) return "NONE";
    string pref = strs[0];
    for (size_t i = 1; i < strs.size(); ++i) {
        while (strs[i].rfind(pref, 0) != 0) {
            pref.pop_back();
            if (pref.empty()) return "NONE";
        }
    }
    return pref.empty() ? "NONE" : pref;
}""",
        ),
        "c": (
            "void longest_common_prefix",
            '// Print longest common prefix or "NONE"',
            """void longest_common_prefix(char** strs, int n) {
    if (n <= 0) { printf("NONE\\n"); return; }
    int len = (int)strlen(strs[0]);
    for (int i = 1; i < n; ++i) {
        int j = 0;
        while (j < len && strs[i][j] == strs[0][j]) j++;
        len = j;
    }
    if (len == 0) printf("NONE\\n");
    else printf("%.*s\\n", len, strs[0]);
}""",
        ),
    },
    "string-compression": {
        "java": (
            "public static String solve",
            'return "";',
            """public static String solve(String s) {
        StringBuilder sb = new StringBuilder();
        int i = 0, n = s.length();
        while (i < n) {
            int j = i;
            while (j < n && s.charAt(j) == s.charAt(i)) j++;
            sb.append(s.charAt(i));
            if (j - i > 1) sb.append(j - i);
            i = j;
        }
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """string solve(const string& s) {
    string out;
    size_t i = 0, n = s.size();
    while (i < n) {
        size_t j = i;
        while (j < n && s[j] == s[i]) j++;
        out += s[i];
        if (j - i > 1) out += to_string(j - i);
        i = j;
    }
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Print result string here",
            """void solve(const char* s) {
    int i = 0, n = (int)strlen(s);
    while (i < n) {
        int j = i;
        while (j < n && s[j] == s[i]) j++;
        putchar(s[i]);
        if (j - i > 1) printf("%d", j - i);
        i = j;
    }
    printf("\\n");
}""",
        ),
    },
    "is-subsequence": {
        "java": (
            "public static boolean solve",
            "return false;",
            """public static boolean solve(String s1, String s2) {
        int i = 0;
        for (int j = 0; j < s2.length() && i < s1.length(); j++) {
            if (s1.charAt(i) == s2.charAt(j)) i++;
        }
        return i == s1.length();
    }""",
        ),
        "cpp": (
            "bool solve",
            "return false;",
            """bool solve(const string& s1, const string& s2) {
    size_t i = 0;
    for (size_t j = 0; j < s2.size() && i < s1.size(); ++j) if (s1[i] == s2[j]) i++;
    return i == s1.size();
}""",
        ),
        "c": (
            "bool solve",
            "return false;",
            """bool solve(const char* s1, const char* s2) {
    int i = 0;
    for (int j = 0; s2[j] && s1[i]; ++j) if (s1[i] == s2[j]) i++;
    return s1[i] == '\\0';
}""",
        ),
    },
    "longest-palindromic-substr": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(String s) {
        int n = s.length(), best = 1;
        for (int i = 0; i < n; i++) {
            for (int d = 0; d < 2; d++) {
                int l = i, r = i + d;
                while (l >= 0 && r < n && s.charAt(l) == s.charAt(r)) {
                    best = Math.max(best, r - l + 1);
                    l--; r++;
                }
            }
        }
        return best;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(const string& s) {
    int n = (int)s.size(), best = 1;
    for (int i = 0; i < n; ++i) {
        for (int d = 0; d < 2; ++d) {
            int l = i, r = i + d;
            while (l >= 0 && r < n && s[l] == s[r]) { best = max(best, r - l + 1); l--; r++; }
        }
    }
    return best;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const char* s) {
    int n = (int)strlen(s), best = 1;
    for (int i = 0; i < n; ++i) {
        for (int d = 0; d < 2; ++d) {
            int l = i, r = i + d;
            while (l >= 0 && r < n && s[l] == s[r]) {
                if (r - l + 1 > best) best = r - l + 1;
                l--; r++;
            }
        }
    }
    return best;
}""",
        ),
    },
    "roman-to-integer": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(String s) {
        int[] val = new int[128];
        val['I']=1; val['V']=5; val['X']=10; val['L']=50; val['C']=100; val['D']=500; val['M']=1000;
        int tot = 0;
        for (int i = 0; i < s.length(); i++) {
            int cur = val[s.charAt(i)];
            if (i + 1 < s.length() && cur < val[s.charAt(i + 1)]) tot -= cur;
            else tot += cur;
        }
        return tot;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(const string& s) {
    int val[128] = {};
    val['I']=1; val['V']=5; val['X']=10; val['L']=50; val['C']=100; val['D']=500; val['M']=1000;
    int tot = 0;
    for (size_t i = 0; i < s.size(); ++i) {
        int cur = val[(unsigned char)s[i]];
        if (i + 1 < s.size() && cur < val[(unsigned char)s[i + 1]]) tot -= cur;
        else tot += cur;
    }
    return tot;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const char* s) {
    int val[128] = {0};
    val['I']=1; val['V']=5; val['X']=10; val['L']=50; val['C']=100; val['D']=500; val['M']=1000;
    int tot = 0;
    for (int i = 0; s[i]; ++i) {
        int cur = val[(unsigned char)s[i]];
        if (s[i + 1] && cur < val[(unsigned char)s[i + 1]]) tot -= cur;
        else tot += cur;
    }
    return tot;
}""",
        ),
    },
    "min-window-anagram-count": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(String s1, String s2) {
        int n = s1.length(), k = s2.length();
        if (k > n) return 0;
        int[] pc = new int[256], wc = new int[256];
        for (int i = 0; i < k; i++) { pc[s2.charAt(i)]++; wc[s1.charAt(i)]++; }
        int ans = java.util.Arrays.equals(pc, wc) ? 1 : 0;
        for (int i = k; i < n; i++) {
            wc[s1.charAt(i)]++; wc[s1.charAt(i - k)]--;
            if (java.util.Arrays.equals(pc, wc)) ans++;
        }
        return ans;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(const string& s1, const string& s2) {
    size_t n = s1.size(), k = s2.size();
    if (k > n) return 0;
    vector<int> pc(256, 0), wc(256, 0);
    for (size_t i = 0; i < k; ++i) { pc[(unsigned char)s2[i]]++; wc[(unsigned char)s1[i]]++; }
    int ans = (pc == wc) ? 1 : 0;
    for (size_t i = k; i < n; ++i) {
        wc[(unsigned char)s1[i]]++; wc[(unsigned char)s1[i - k]]--;
        if (pc == wc) ans++;
    }
    return ans;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(const char* s1, const char* s2) {
    int n = (int)strlen(s1), k = (int)strlen(s2);
    if (k > n) return 0;
    int pc[256] = {0}, wc[256] = {0};
    for (int i = 0; i < k; ++i) { pc[(unsigned char)s2[i]]++; wc[(unsigned char)s1[i]]++; }
    int ans = (memcmp(pc, wc, sizeof(pc)) == 0) ? 1 : 0;
    for (int i = k; i < n; ++i) {
        wc[(unsigned char)s1[i]]++; wc[(unsigned char)s1[i - k]]--;
        if (memcmp(pc, wc, sizeof(pc)) == 0) ans++;
    }
    return ans;
}""",
        ),
    },
    "isomorphic-strings": {
        "java": (
            "public static boolean solve",
            "return false;",
            """public static boolean solve(String s1, String s2) {
        if (s1.length() != s2.length()) return false;
        int[] m1 = new int[256], m2 = new int[256];
        for (int i = 0; i < s1.length(); i++) {
            char a = s1.charAt(i), b = s2.charAt(i);
            if (m1[a] != m2[b]) return false;
            m1[a] = m2[b] = i + 1;
        }
        return true;
    }""",
        ),
        "cpp": (
            "bool solve",
            "return false;",
            """bool solve(const string& s1, const string& s2) {
    if (s1.size() != s2.size()) return false;
    int m1[256] = {}, m2[256] = {};
    for (size_t i = 0; i < s1.size(); ++i) {
        unsigned char a = s1[i], b = s2[i];
        if (m1[a] != m2[b]) return false;
        m1[a] = m2[b] = (int)i + 1;
    }
    return true;
}""",
        ),
        "c": (
            "bool solve",
            "return false;",
            """bool solve(const char* s1, const char* s2) {
    int n = (int)strlen(s1);
    if (n != (int)strlen(s2)) return false;
    int m1[256] = {0}, m2[256] = {0};
    for (int i = 0; i < n; ++i) {
        unsigned char a = (unsigned char)s1[i], b = (unsigned char)s2[i];
        if (m1[a] != m2[b]) return false;
        m1[a] = m2[b] = i + 1;
    }
    return true;
}""",
        ),
    },
    "check-rotation": {
        "java": (
            "public static boolean solve",
            "return false;",
            """public static boolean solve(String s1, String s2) {
        return s1.length() == s2.length() && (s1 + s1).contains(s2);
    }""",
        ),
        "cpp": (
            "bool solve",
            "return false;",
            """bool solve(const string& s1, const string& s2) {
    return s1.size() == s2.size() && (s1 + s1).find(s2) != string::npos;
}""",
        ),
        "c": (
            "bool solve",
            "return false;",
            """bool solve(const char* s1, const char* s2) {
    size_t n = strlen(s1);
    if (n != strlen(s2)) return false;
    char* dbl = (char*)malloc(2 * n + 1);
    memcpy(dbl, s1, n); memcpy(dbl + n, s1, n); dbl[2 * n] = '\\0';
    bool found = strstr(dbl, s2) != NULL;
    free(dbl);
    return found;
}""",
        ),
    },
    # --- Recursion & DP (12 problems) ---
    "climbing-stairs": {
        "java": (
            "public static int climbStairs",
            "return 0;",
            """public static int climbStairs(int n) {
        int a = 1, b = 1;
        for (int i = 1; i < n; i++) { int t = a + b; a = b; b = t; }
        return b;
    }""",
        ),
        "cpp": (
            "int climbStairs",
            "return 0;",
            """int climbStairs(int n) {
    int a = 1, b = 1;
    for (int i = 1; i < n; ++i) { int t = a + b; a = b; b = t; }
    return b;
}""",
        ),
        "c": (
            "int climb_stairs",
            "return 0;",
            """int climb_stairs(int n) {
    int a = 1, b = 1;
    for (int i = 1; i < n; ++i) { int t = a + b; a = b; b = t; }
    return b;
}""",
        ),
    },
    "fibonacci-n": {
        "java": (
            "public static int fib",
            "return 0;",
            """public static int fib(int n) {
        int a = 0, b = 1;
        for (int i = 0; i < n; i++) { int t = a + b; a = b; b = t; }
        return a;
    }""",
        ),
        "cpp": (
            "int fib",
            "return 0;",
            """int fib(int n) {
    int a = 0, b = 1;
    for (int i = 0; i < n; ++i) { int t = a + b; a = b; b = t; }
    return a;
}""",
        ),
        "c": (
            "int fib",
            "return 0;",
            """int fib(int n) {
    int a = 0, b = 1;
    for (int i = 0; i < n; ++i) { int t = a + b; a = b; b = t; }
    return a;
}""",
        ),
    },
    "house-robber": {
        "java": (
            "public static int rob",
            "return 0;",
            """public static int rob(int[] nums) {
        int p2 = 0, p1 = 0;
        for (int x : nums) { int t = Math.max(p1, p2 + x); p2 = p1; p1 = t; }
        return p1;
    }""",
        ),
        "cpp": (
            "int rob",
            "return 0;",
            """int rob(vector<int>& nums) {
    int p2 = 0, p1 = 0;
    for (int x : nums) { int t = max(p1, p2 + x); p2 = p1; p1 = t; }
    return p1;
}""",
        ),
        "c": (
            "int rob",
            "return 0;",
            """int rob(const int* nums, int n) {
    int p2 = 0, p1 = 0;
    for (int i = 0; i < n; ++i) {
        int t = (p2 + nums[i] > p1) ? p2 + nums[i] : p1;
        p2 = p1; p1 = t;
    }
    return p1;
}""",
        ),
    },
    "coin-change-min": {
        "java": (
            "public static int coinChange",
            "return 0;",
            """public static int coinChange(int[] nums, int amount) {
        int[] dp = new int[amount + 1];
        Arrays.fill(dp, amount + 1);
        dp[0] = 0;
        for (int a = 1; a <= amount; a++)
            for (int c : nums)
                if (c <= a) dp[a] = Math.min(dp[a], dp[a - c] + 1);
        return dp[amount] <= amount ? dp[amount] : -1;
    }""",
        ),
        "cpp": (
            "int coinChange",
            "return 0;",
            """int coinChange(vector<int>& nums, int amount) {
    vector<int> dp(amount + 1, amount + 1);
    dp[0] = 0;
    for (int a = 1; a <= amount; ++a)
        for (int c : nums)
            if (c <= a) dp[a] = min(dp[a], dp[a - c] + 1);
    return dp[amount] <= amount ? dp[amount] : -1;
}""",
        ),
        "c": (
            "int coin_change",
            "return 0;",
            """int coin_change(const int* nums, int n, int amount) {
    int* dp = (int*)malloc((size_t)(amount + 1) * sizeof(int));
    for (int i = 0; i <= amount; ++i) dp[i] = amount + 1;
    dp[0] = 0;
    for (int a = 1; a <= amount; ++a)
        for (int i = 0; i < n; ++i)
            if (nums[i] <= a && dp[a - nums[i]] + 1 < dp[a]) dp[a] = dp[a - nums[i]] + 1;
    int ans = dp[amount] <= amount ? dp[amount] : -1;
    free(dp);
    return ans;
}""",
        ),
    },
    "generate-parentheses-count": {
        "java": (
            "public static List<String> generateParenthesis",
            "return new ArrayList<>();",
            """private static void _bt(int n, int o, int c, String cur, List<String> res) {
        if (cur.length() == 2 * n) { res.add(cur); return; }
        if (o < n) _bt(n, o + 1, c, cur + "(", res);
        if (c < o) _bt(n, o, c + 1, cur + ")", res);
    }
    public static List<String> generateParenthesis(int n) {
        List<String> res = new ArrayList<>();
        _bt(n, 0, 0, "", res);
        return res;
    }""",
        ),
        "cpp": (
            "vector<string> generateParenthesis",
            "return {};",
            """void _bt(int n, int o, int c, string& cur, vector<string>& res) {
    if ((int)cur.size() == 2 * n) { res.push_back(cur); return; }
    if (o < n) { cur.push_back('('); _bt(n, o + 1, c, cur, res); cur.pop_back(); }
    if (c < o) { cur.push_back(')'); _bt(n, o, c + 1, cur, res); cur.pop_back(); }
}
vector<string> generateParenthesis(int n) {
    vector<string> res; string cur;
    _bt(n, 0, 0, cur, res);
    return res;
}""",
        ),
        "c": (
            "void generate_parenthesis",
            "// Backtrack and print each valid combination on a new line",
            """static void _bt(int n, int o, int c, char* buf, int pos) {
    if (pos == 2 * n) { buf[pos] = '\\0'; printf("%s\\n", buf); return; }
    if (o < n) { buf[pos] = '('; _bt(n, o + 1, c, buf, pos + 1); }
    if (c < o) { buf[pos] = ')'; _bt(n, o, c + 1, buf, pos + 1); }
}
void generate_parenthesis(int n) {
    char buf[32];
    _bt(n, 0, 0, buf, 0);
}""",
        ),
    },
    "subset-sum-exists": {
        "java": (
            "public static boolean subsetSum",
            "return false;",
            """public static boolean subsetSum(int[] nums, int target) {
        boolean[] dp = new boolean[target + 1];
        dp[0] = true;
        for (int x : nums)
            for (int s = target; s >= x; s--)
                if (dp[s - x]) dp[s] = true;
        return dp[target];
    }""",
        ),
        "cpp": (
            "bool subsetSum",
            "return false;",
            """bool subsetSum(vector<int>& nums, int target) {
    vector<char> dp(target + 1, 0);
    dp[0] = 1;
    for (int x : nums)
        for (int s = target; s >= x; --s)
            if (dp[s - x]) dp[s] = 1;
    return dp[target] != 0;
}""",
        ),
        "c": (
            "bool subset_sum",
            "return false;",
            """bool subset_sum(const int* nums, int n, int target) {
    bool* dp = (bool*)calloc((size_t)(target + 1), sizeof(bool));
    dp[0] = true;
    for (int i = 0; i < n; ++i)
        for (int s = target; s >= nums[i]; --s)
            if (dp[s - nums[i]]) dp[s] = true;
    bool ans = dp[target];
    free(dp);
    return ans;
}""",
        ),
    },
    "unique-paths-grid": {
        "java": (
            "public static int uniquePaths",
            "return 0;",
            """public static int uniquePaths(int a, int b) {
        int[] dp = new int[b];
        Arrays.fill(dp, 1);
        for (int i = 1; i < a; i++)
            for (int j = 1; j < b; j++) dp[j] += dp[j - 1];
        return dp[b - 1];
    }""",
        ),
        "cpp": (
            "long long uniquePaths",
            "return 0;",
            """long long uniquePaths(long long a, long long b) {
    vector<long long> dp((size_t)b, 1);
    for (long long i = 1; i < a; ++i)
        for (long long j = 1; j < b; ++j) dp[j] += dp[j - 1];
    return dp[b - 1];
}""",
        ),
        "c": (
            "long long unique_paths",
            "return 0;",
            """long long unique_paths(long long a, long long b) {
    long long* dp = (long long*)malloc((size_t)b * sizeof(long long));
    for (long long j = 0; j < b; ++j) dp[j] = 1;
    for (long long i = 1; i < a; ++i)
        for (long long j = 1; j < b; ++j) dp[j] += dp[j - 1];
    long long ans = dp[b - 1];
    free(dp);
    return ans;
}""",
        ),
    },
    "power-x-n": {
        "java": (
            "public static long modPow",
            "return 0;",
            """public static long modPow(int a, int b) {
        long base = a % 1000000007L, exp = b, res = 1;
        while (exp > 0) {
            if ((exp & 1) == 1) res = (res * base) % 1000000007L;
            base = (base * base) % 1000000007L;
            exp >>= 1;
        }
        return res;
    }""",
        ),
        "cpp": (
            "long long modPow",
            "return 0;",
            """long long modPow(long long a, long long b) {
    long long MOD = 1000000007LL, res = 1;
    a %= MOD;
    while (b > 0) {
        if (b & 1LL) res = (res * a) % MOD;
        a = (a * a) % MOD;
        b >>= 1;
    }
    return res;
}""",
        ),
        "c": (
            "long long mod_pow",
            "return 0;",
            """long long mod_pow(long long a, long long b) {
    long long MOD = 1000000007LL, res = 1;
    a %= MOD;
    while (b > 0) {
        if (b & 1LL) res = (res * a) % MOD;
        a = (a * a) % MOD;
        b >>= 1;
    }
    return res;
}""",
        ),
    },
    "longest-increasing-subseq": {
        "java": (
            "public static int lengthOfLIS",
            "return 0;",
            """public static int lengthOfLIS(int[] nums) {
        int[] tails = new int[nums.length];
        int sz = 0;
        for (int x : nums) {
            int i = Arrays.binarySearch(tails, 0, sz, x);
            if (i < 0) i = -(i + 1);
            tails[i] = x;
            if (i == sz) sz++;
        }
        return sz;
    }""",
        ),
        "cpp": (
            "int lengthOfLIS",
            "return 0;",
            """int lengthOfLIS(vector<int>& nums) {
    vector<int> tails;
    for (int x : nums) {
        auto it = lower_bound(tails.begin(), tails.end(), x);
        if (it == tails.end()) tails.push_back(x);
        else *it = x;
    }
    return (int)tails.size();
}""",
        ),
        "c": (
            "int length_of_lis",
            "return 0;",
            """int length_of_lis(const int* nums, int n) {
    int* tails = (int*)malloc((size_t)(n > 0 ? n : 1) * sizeof(int));
    int sz = 0;
    for (int k = 0; k < n; ++k) {
        int l = 0, r = sz;
        while (l < r) {
            int m = (l + r) / 2;
            if (tails[m] < nums[k]) l = m + 1; else r = m;
        }
        tails[l] = nums[k];
        if (l == sz) sz++;
    }
    free(tails);
    return sz;
}""",
        ),
    },
    "knapsack-01": {
        "java": (
            "public static int knapsack",
            "return 0;",
            """public static int knapsack(int W, int[] wt, int[] val) {
        int[] dp = new int[W + 1];
        for (int i = 0; i < wt.length; i++)
            for (int c = W; c >= wt[i]; c--)
                dp[c] = Math.max(dp[c], dp[c - wt[i]] + val[i]);
        return dp[W];
    }""",
        ),
        "cpp": (
            "int knapsack",
            "return 0;",
            """int knapsack(int W, const vector<int>& wt, const vector<int>& val) {
    vector<int> dp(W + 1, 0);
    for (size_t i = 0; i < wt.size(); ++i)
        for (int c = W; c >= wt[i]; --c)
            dp[c] = max(dp[c], dp[c - wt[i]] + val[i]);
    return dp[W];
}""",
        ),
        "c": (
            "int knapsack",
            "return 0;",
            """int knapsack(int W, int n, const int* wt, const int* val) {
    int* dp = (int*)calloc((size_t)(W + 1), sizeof(int));
    for (int i = 0; i < n; ++i)
        for (int c = W; c >= wt[i]; --c)
            if (dp[c - wt[i]] + val[i] > dp[c]) dp[c] = dp[c - wt[i]] + val[i];
    int ans = dp[W];
    free(dp);
    return ans;
}""",
        ),
    },
    "tower-of-hanoi-moves": {
        "java": (
            "public static long hanoiMoves",
            "return 0;",
            """public static long hanoiMoves(int n) {
        return (1L << n) - 1L;
    }""",
        ),
        "cpp": (
            "long long hanoiMoves",
            "return 0;",
            """long long hanoiMoves(int n) {
    return (1LL << n) - 1LL;
}""",
        ),
        "c": (
            "long long hanoi_moves",
            "return 0;",
            """long long hanoi_moves(int n) {
    return (1LL << n) - 1LL;
}""",
        ),
    },
    "edit-distance": {
        "java": (
            "public static int minDistance",
            "return 0;",
            """public static int minDistance(String s1, String s2) {
        int m = s1.length(), n = s2.length();
        int[] dp = new int[n + 1];
        for (int j = 0; j <= n; j++) dp[j] = j;
        for (int i = 1; i <= m; i++) {
            int[] ndp = new int[n + 1]; ndp[0] = i;
            for (int j = 1; j <= n; j++) {
                if (s1.charAt(i - 1) == s2.charAt(j - 1)) ndp[j] = dp[j - 1];
                else ndp[j] = 1 + Math.min(dp[j], Math.min(ndp[j - 1], dp[j - 1]));
            }
            dp = ndp;
        }
        return dp[n];
    }""",
        ),
        "cpp": (
            "int minDistance",
            "return 0;",
            """int minDistance(const string& s1, const string& s2) {
    size_t m = s1.size(), n = s2.size();
    vector<int> dp(n + 1);
    for (size_t j = 0; j <= n; ++j) dp[j] = (int)j;
    for (size_t i = 1; i <= m; ++i) {
        vector<int> ndp(n + 1); ndp[0] = (int)i;
        for (size_t j = 1; j <= n; ++j) {
            if (s1[i - 1] == s2[j - 1]) ndp[j] = dp[j - 1];
            else ndp[j] = 1 + min({dp[j], ndp[j - 1], dp[j - 1]});
        }
        dp.swap(ndp);
    }
    return dp[n];
}""",
        ),
        "c": (
            "int min_distance",
            "return 0;",
            """int min_distance(const char* s1, const char* s2) {
    int m = (int)strlen(s1), n = (int)strlen(s2);
    int* dp = (int*)malloc((size_t)(n + 1) * sizeof(int));
    int* ndp = (int*)malloc((size_t)(n + 1) * sizeof(int));
    for (int j = 0; j <= n; ++j) dp[j] = j;
    for (int i = 1; i <= m; ++i) {
        ndp[0] = i;
        for (int j = 1; j <= n; ++j) {
            if (s1[i - 1] == s2[j - 1]) ndp[j] = dp[j - 1];
            else {
                int mn = dp[j] < ndp[j - 1] ? dp[j] : ndp[j - 1];
                if (dp[j - 1] < mn) mn = dp[j - 1];
                ndp[j] = 1 + mn;
            }
        }
        memcpy(dp, ndp, (size_t)(n + 1) * sizeof(int));
    }
    int ans = dp[n];
    free(dp); free(ndp);
    return ans;
}""",
        ),
    },
    # --- Trees & Graphs (9 problems) ---
    "tree-max-depth": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(TreeNode root) {
        if (root == null) return 0;
        return 1 + Math.max(solve(root.left), solve(root.right));
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(TreeNode* root) {
    if (!root) return 0;
    return 1 + max(solve(root->left), solve(root->right));
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(struct TreeNode* root) {
    if (!root) return 0;
    int l = solve(root->left), r = solve(root->right);
    return 1 + (l > r ? l : r);
}""",
        ),
    },
    "tree-inorder": {
        "java": (
            "public static String solve",
            'return "";',
            """private static void _dfs(TreeNode u, StringBuilder sb) {
        if (u == null) return;
        _dfs(u.left, sb);
        if (sb.length() > 0) sb.append(' ');
        sb.append(u.val);
        _dfs(u.right, sb);
    }
    public static String solve(TreeNode root) {
        StringBuilder sb = new StringBuilder();
        _dfs(root, sb);
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """void _dfs(TreeNode* u, string& out) {
    if (!u) return;
    _dfs(u->left, out);
    if (!out.empty()) out += ' ';
    out += to_string(u->val);
    _dfs(u->right, out);
}
string solve(TreeNode* root) {
    string out;
    _dfs(root, out);
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Print space-separated traversal here",
            """static void _dfs(struct TreeNode* u, int* first) {
    if (!u) return;
    _dfs(u->left, first);
    printf("%s%d", (*first ? "" : " "), u->val);
    *first = 0;
    _dfs(u->right, first);
}
void solve(struct TreeNode* root) {
    int first = 1;
    _dfs(root, &first);
}""",
        ),
    },
    "tree-level-order-sum": {
        "java": (
            "public static int solve",
            "return 0;",
            """public static int solve(TreeNode root) {
        Queue<TreeNode> q = new LinkedList<>();
        q.add(root);
        int lvl = 1, bestLvl = 1;
        long best = Long.MIN_VALUE;
        while (!q.isEmpty()) {
            long s = 0;
            for (int k = q.size(); k > 0; k--) {
                TreeNode u = q.poll();
                s += u.val;
                if (u.left != null) q.add(u.left);
                if (u.right != null) q.add(u.right);
            }
            if (s > best) { best = s; bestLvl = lvl; }
            lvl++;
        }
        return bestLvl;
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int solve(TreeNode* root) {
    queue<TreeNode*> q;
    q.push(root);
    int lvl = 1, bestLvl = 1;
    long long best = LLONG_MIN;
    while (!q.empty()) {
        long long s = 0;
        for (int k = (int)q.size(); k > 0; --k) {
            TreeNode* u = q.front(); q.pop();
            s += u->val;
            if (u->left) q.push(u->left);
            if (u->right) q.push(u->right);
        }
        if (s > best) { best = s; bestLvl = lvl; }
        lvl++;
    }
    return bestLvl;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """int solve(struct TreeNode* root) {
    struct TreeNode* q[20005];
    int head = 0, tail = 0, lvl = 1, best_lvl = 1;
    long long best = LLONG_MIN;
    q[tail++] = root;
    while (head < tail) {
        int end = tail; long long s = 0;
        while (head < end) {
            struct TreeNode* u = q[head++];
            s += u->val;
            if (u->left) q[tail++] = u->left;
            if (u->right) q[tail++] = u->right;
        }
        if (s > best) { best = s; best_lvl = lvl; }
        lvl++;
    }
    return best_lvl;
}""",
        ),
    },
    "tree-validate-bst": {
        "java": (
            "public static boolean solve",
            "return false;",
            """private static boolean _ok(TreeNode u, long lo, long hi) {
        if (u == null) return true;
        if (u.val <= lo || u.val >= hi) return false;
        return _ok(u.left, lo, u.val) && _ok(u.right, u.val, hi);
    }
    public static boolean solve(TreeNode root) {
        return _ok(root, Long.MIN_VALUE, Long.MAX_VALUE);
    }""",
        ),
        "cpp": (
            "bool solve",
            "return false;",
            """bool _ok(TreeNode* u, long long lo, long long hi) {
    if (!u) return true;
    if (u->val <= lo || u->val >= hi) return false;
    return _ok(u->left, lo, u->val) && _ok(u->right, u->val, hi);
}
bool solve(TreeNode* root) {
    return _ok(root, LLONG_MIN, LLONG_MAX);
}""",
        ),
        "c": (
            "bool solve",
            "return false;",
            """static bool _ok(struct TreeNode* u, long long lo, long long hi) {
    if (!u) return true;
    if (u->val <= lo || u->val >= hi) return false;
    return _ok(u->left, lo, u->val) && _ok(u->right, u->val, hi);
}
bool solve(struct TreeNode* root) {
    return _ok(root, LLONG_MIN, LLONG_MAX);
}""",
        ),
    },
    "tree-invert": {
        "java": (
            "public static String solve",
            'return "";',
            """private static void _inv(TreeNode u, StringBuilder sb) {
        if (u == null) return;
        TreeNode t = u.left; u.left = u.right; u.right = t;
        if (sb.length() > 0) sb.append(' ');
        sb.append(u.val);
        _inv(u.left, sb); _inv(u.right, sb);
    }
    public static String solve(TreeNode root) {
        StringBuilder sb = new StringBuilder();
        _inv(root, sb);
        return sb.toString();
    }""",
        ),
        "cpp": (
            "string solve",
            'return "";',
            """void _inv(TreeNode* u, string& out) {
    if (!u) return;
    swap(u->left, u->right);
    if (!out.empty()) out += ' ';
    out += to_string(u->val);
    _inv(u->left, out); _inv(u->right, out);
}
string solve(TreeNode* root) {
    string out;
    _inv(root, out);
    return out;
}""",
        ),
        "c": (
            "void solve",
            "// Print space-separated traversal here",
            """static void _inv(struct TreeNode* u, int* first) {
    if (!u) return;
    struct TreeNode* t = u->left; u->left = u->right; u->right = t;
    printf("%s%d", (*first ? "" : " "), u->val);
    *first = 0;
    _inv(u->left, first); _inv(u->right, first);
}
void solve(struct TreeNode* root) {
    int first = 1;
    _inv(root, &first);
}""",
        ),
    },
    "tree-diameter": {
        "java": (
            "public static int solve",
            "return 0;",
            """private static int _h(TreeNode u, int[] ans) {
        if (u == null) return 0;
        int l = _h(u.left, ans), r = _h(u.right, ans);
        ans[0] = Math.max(ans[0], l + r);
        return 1 + Math.max(l, r);
    }
    public static int solve(TreeNode root) {
        int[] ans = new int[1];
        _h(root, ans);
        return ans[0];
    }""",
        ),
        "cpp": (
            "int solve",
            "return 0;",
            """int _h(TreeNode* u, int& ans) {
    if (!u) return 0;
    int l = _h(u->left, ans), r = _h(u->right, ans);
    ans = max(ans, l + r);
    return 1 + max(l, r);
}
int solve(TreeNode* root) {
    int ans = 0;
    _h(root, ans);
    return ans;
}""",
        ),
        "c": (
            "int solve",
            "return 0;",
            """static int _h(struct TreeNode* u, int* ans) {
    if (!u) return 0;
    int l = _h(u->left, ans), r = _h(u->right, ans);
    if (l + r > *ans) *ans = l + r;
    return 1 + (l > r ? l : r);
}
int solve(struct TreeNode* root) {
    int ans = 0;
    _h(root, &ans);
    return ans;
}""",
        ),
    },
    "graph-connected-components": {
        "java": (
            "public static int countComponents",
            "return 0;",
            """private static int _find(int[] p, int x) {
        while (p[x] != x) { p[x] = p[p[x]]; x = p[x]; }
        return x;
    }
    public static int countComponents(int v, int[][] edges) {
        int[] p = new int[v];
        for (int i = 0; i < v; i++) p[i] = i;
        int comps = v;
        for (int[] e : edges) {
            int a = _find(p, e[0]), b = _find(p, e[1]);
            if (a != b) { p[b] = a; comps--; }
        }
        return comps;
    }""",
        ),
        "cpp": (
            "int countComponents",
            "return 0;",
            """int countComponents(int v, const vector<pair<int, int>>& edges) {
    vector<int> p(v);
    for (int i = 0; i < v; ++i) p[i] = i;
    auto find_p = [&](int x) { while (p[x] != x) { p[x] = p[p[x]]; x = p[x]; } return x; };
    int comps = v;
    for (const auto& ed : edges) {
        int a = find_p(ed.first), b = find_p(ed.second);
        if (a != b) { p[b] = a; comps--; }
    }
    return comps;
}""",
        ),
        "c": (
            "int count_components",
            "return 0;",
            """static int _find(int* p, int x) {
    while (p[x] != x) { p[x] = p[p[x]]; x = p[x]; }
    return x;
}
int count_components(int v, int e, int edges[][2]) {
    int* p = (int*)malloc((size_t)v * sizeof(int));
    for (int i = 0; i < v; ++i) p[i] = i;
    int comps = v;
    for (int i = 0; i < e; ++i) {
        int a = _find(p, edges[i][0]), b = _find(p, edges[i][1]);
        if (a != b) { p[b] = a; comps--; }
    }
    free(p);
    return comps;
}""",
        ),
    },
    "graph-bfs-shortest-path": {
        "java": (
            "public static int shortestPath",
            "return 0;",
            """public static int shortestPath(int v, int[][] edges, int src, int dst) {
        List<List<Integer>> adj = new ArrayList<>();
        for (int i = 0; i < v; i++) adj.add(new ArrayList<>());
        for (int[] e : edges) { adj.get(e[0]).add(e[1]); adj.get(e[1]).add(e[0]); }
        int[] dist = new int[v]; Arrays.fill(dist, -1); dist[src] = 0;
        Queue<Integer> q = new LinkedList<>(); q.add(src);
        while (!q.isEmpty()) {
            int u = q.poll();
            for (int w : adj.get(u)) if (dist[w] == -1) { dist[w] = dist[u] + 1; q.add(w); }
        }
        return dist[dst];
    }""",
        ),
        "cpp": (
            "int shortestPath",
            "return 0;",
            """int shortestPath(int v, const vector<pair<int, int>>& edges, int src, int dst) {
    vector<vector<int>> adj(v);
    for (const auto& ed : edges) { adj[ed.first].push_back(ed.second); adj[ed.second].push_back(ed.first); }
    vector<int> dist(v, -1); dist[src] = 0;
    queue<int> q; q.push(src);
    while (!q.empty()) {
        int u = q.front(); q.pop();
        for (int w : adj[u]) if (dist[w] == -1) { dist[w] = dist[u] + 1; q.push(w); }
    }
    return dist[dst];
}""",
        ),
        "c": (
            "int shortest_path",
            "return 0;",
            """int shortest_path(int v, int e, int edges[][2], int src, int dst) {
    int* dist = (int*)malloc((size_t)v * sizeof(int));
    int* q = (int*)malloc((size_t)v * sizeof(int));
    for (int i = 0; i < v; ++i) dist[i] = -1;
    dist[src] = 0;
    int head = 0, tail = 0; q[tail++] = src;
    while (head < tail) {
        int u = q[head++];
        for (int i = 0; i < e; ++i) {
            int w = edges[i][0] == u ? edges[i][1] : (edges[i][1] == u ? edges[i][0] : -1);
            if (w != -1 && dist[w] == -1) { dist[w] = dist[u] + 1; q[tail++] = w; }
        }
    }
    int ans = dist[dst];
    free(dist); free(q);
    return ans;
}""",
        ),
    },
    "graph-cycle-directed": {
        "java": (
            "public static boolean hasCycle",
            "return false;",
            """public static boolean hasCycle(int v, int[][] edges) {
        List<List<Integer>> adj = new ArrayList<>();
        for (int i = 0; i < v; i++) adj.add(new ArrayList<>());
        int[] ind = new int[v];
        for (int[] e : edges) { adj.get(e[0]).add(e[1]); ind[e[1]]++; }
        Queue<Integer> q = new LinkedList<>();
        for (int i = 0; i < v; i++) if (ind[i] == 0) q.add(i);
        int seen = 0;
        while (!q.isEmpty()) {
            int u = q.poll(); seen++;
            for (int w : adj.get(u)) if (--ind[w] == 0) q.add(w);
        }
        return seen != v;
    }""",
        ),
        "cpp": (
            "bool hasCycle",
            "return false;",
            """bool hasCycle(int v, const vector<pair<int, int>>& edges) {
    vector<vector<int>> adj(v); vector<int> ind(v, 0);
    for (const auto& ed : edges) { adj[ed.first].push_back(ed.second); ind[ed.second]++; }
    queue<int> q;
    for (int i = 0; i < v; ++i) if (ind[i] == 0) q.push(i);
    int seen = 0;
    while (!q.empty()) {
        int u = q.front(); q.pop(); seen++;
        for (int w : adj[u]) if (--ind[w] == 0) q.push(w);
    }
    return seen != v;
}""",
        ),
        "c": (
            "bool has_cycle",
            "return false;",
            """bool has_cycle(int v, int e, int edges[][2]) {
    int* ind = (int*)calloc((size_t)v, sizeof(int));
    int* q = (int*)malloc((size_t)v * sizeof(int));
    for (int i = 0; i < e; ++i) ind[edges[i][1]]++;
    int head = 0, tail = 0, seen = 0;
    for (int i = 0; i < v; ++i) if (ind[i] == 0) q[tail++] = i;
    while (head < tail) {
        int u = q[head++]; seen++;
        for (int i = 0; i < e; ++i) {
            if (edges[i][0] == u && --ind[edges[i][1]] == 0) q[tail++] = edges[i][1];
        }
    }
    free(ind); free(q);
    return seen != v;
}""",
        ),
    },
}


def build_multi_solutions(slug: str, starters: dict[str, str], py_solution: str) -> dict[str, str]:
    if slug not in SOLUTIONS:
        raise KeyError(f"Missing multi-language solution entry for '{slug}'")
    spec = SOLUTIONS[slug]
    out = {"python": py_solution}
    for lang in ("java", "cpp", "c"):
        start_sig, end_marker, impl = spec[lang]
        out[lang] = _replace_body(starters[lang], start_sig, end_marker, impl)
    return out
