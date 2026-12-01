import io
import json
import sys
import uuid
from pathlib import Path

from coding_solutions_multi import build_multi_solutions

NAMESPACE = uuid.UUID("b2c3d4e5-f6a7-4890-bcde-2345678901bc")

def pid(slug: str, fixed_id: str | None = None) -> str:
    return fixed_id if fixed_id else str(uuid.uuid5(NAMESPACE, f"code-{slug}"))

def make_problem(
    slug: str,
    title: str,
    node_id: str,
    difficulty: str,
    description: str,
    constraints: str,
    py_starter: str,
    java_starter: str,
    cpp_starter: str,
    c_starter: str,
    py_solution: str,
    sample_tests: list[tuple[str, str]],
    hidden_tests: list[tuple[str, str]],
    fixed_id: str | None = None,
) -> dict:
    assert len(sample_tests) >= 2, f"{slug}: need >=2 sample tests"
    assert len(hidden_tests) >= 4, f"{slug}: need >=4 hidden tests"
    for lang_name, code in [("python", py_starter), ("java", java_starter), ("cpp", cpp_starter), ("c", c_starter)]:
        assert code.strip(), f"{slug}: empty {lang_name} starter"
        assert "// Read input" not in code, f"{slug}: placeholder in {lang_name}"

    all_tests = [("sample", inp, exp, idx + 1) for idx, (inp, exp) in enumerate(sample_tests)] + [
        ("hidden", inp, exp, len(sample_tests) + idx + 1) for idx, (inp, exp) in enumerate(hidden_tests)
    ]
    for kind, inp, exp, order in all_tests:
        old_stdin, old_stdout = sys.stdin, sys.stdout
        sys.stdin = io.StringIO(inp)
        buf = io.StringIO()
        sys.stdout = buf
        try:
            ns = {"__name__": "__main__"}
            exec(compile(py_solution, f"<{slug}>", "exec"), ns)
        finally:
            sys.stdin, sys.stdout = old_stdin, old_stdout
        actual = buf.getvalue().strip()
        if actual != exp.strip():
            raise AssertionError(
                f"[{slug}] {kind} test #{order} failed!\nInput:\n{inp}\nExpected:\n{exp!r}\nActual:\n{actual!r}"
            )

    starters = {
        "python": py_starter,
        "java": java_starter,
        "cpp": cpp_starter,
        "c": c_starter,
    }
    solutions = build_multi_solutions(slug, starters, py_solution)

    ex_inp, ex_out = sample_tests[0]
    statement = f"### {title}\n\n{description}\n\n#### Example:\n```\nInput:\n{ex_inp}\n\nOutput:\n{ex_out}\n```"
    return {
        "id": pid(slug, fixed_id),
        "node_id": node_id,
        "difficulty": difficulty,
        "statement": statement,
        "constraints": constraints,
        "time_limit_ms": 1000,
        "memory_limit_mb": 256,
        "starter_code": starters,
        "solution_code": solutions,
        "comparison_rule": "exact_match",
        "tests": [
            {"kind": kind, "input": inp, "expected_output": exp, "test_order": order}
            for kind, inp, exp, order in all_tests
        ],
    }

# ===========================================================================
# Java Boilerplate Templates (Java 17/21/25+)
# ===========================================================================
def java_arr_to_scalar(ret_type: str, fn_name: str = "solve") -> str:
    default_ret = "false" if ret_type == "boolean" else ('""' if ret_type == "String" else "0")
    return f"""import java.util.*;

public class Solution {{
    public static {ret_type} {fn_name}(int[] nums) {{
        // Write your logic here (any valid algorithm works)
        return {default_ret};
    }}

    public static void main(String[] args) {{
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        int[] nums = new int[n];
        for (int i = 0; i < n; i++) nums[i] = sc.nextInt();
        System.out.println({fn_name}(nums));
    }}
}}"""

def java_arr_k_to_scalar(ret_type: str, fn_name: str, param2: str = "k") -> str:
    default_ret = "false" if ret_type == "boolean" else ("new int[0]" if ret_type == "int[]" else "0")
    print_stmt = (
        f'int[] res = {fn_name}(nums, {param2}); StringBuilder sb = new StringBuilder(); for (int i=0;i<res.length;i++) sb.append(i>0?" ":"").append(res[i]); System.out.println(sb);'
        if ret_type == "int[]"
        else f"System.out.println({fn_name}(nums, {param2}));"
    )
    return f"""import java.util.*;

public class Solution {{
    public static {ret_type} {fn_name}(int[] nums, int {param2}) {{
        // Write your logic here
        return {default_ret};
    }}

    public static void main(String[] args) {{
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        int[] nums = new int[n];
        for (int i = 0; i < n; i++) nums[i] = sc.nextInt();
        int {param2} = sc.nextInt();
        {print_stmt}
    }}
}}"""

def java_str_to_scalar(ret_type: str, fn_name: str, two_lines: bool = False) -> str:
    default_ret = "false" if ret_type == "boolean" else ('""' if ret_type == "String" else "0")
    if two_lines:
        sig = f"public static {ret_type} {fn_name}(String s1, String s2)"
        main_body = f"String s1 = br.readLine();\n        String s2 = br.readLine();\n        System.out.println({fn_name}(s1, s2));"
    else:
        sig = f"public static {ret_type} {fn_name}(String s)"
        main_body = f'String s = br.readLine();\n        if (s == null) s = "";\n        System.out.println({fn_name}(s));'
    return f"""import java.io.*;

public class Solution {{
    {sig} {{
        // Write your logic here
        return {default_ret};
    }}

    public static void main(String[] args) throws Exception {{
        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
        {main_body}
    }}
}}"""

def java_int_to_scalar(ret_type: str, fn_name: str, two_ints: bool = False) -> str:
    default_ret = '""' if ret_type == "String" else "0"
    if two_ints:
        sig = f"public static {ret_type} {fn_name}(int a, int b)"
        main_body = f"int a = sc.nextInt();\n        int b = sc.nextInt();\n        System.out.println({fn_name}(a, b));"
    else:
        sig = f"public static {ret_type} {fn_name}(int n)"
        main_body = f"int n = sc.nextInt();\n        System.out.println({fn_name}(n));"
    return f"""import java.util.*;

public class Solution {{
    {sig} {{
        // Write your logic here
        return {default_ret};
    }}

    public static void main(String[] args) {{
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        {main_body}
    }}
}}"""

def java_tree_boilerplate(ret_type: str = "String") -> str:
    default_ret = "false" if ret_type == "boolean" else ('""' if ret_type == "String" else "0")
    return f"""import java.util.*;

class TreeNode {{
    int val;
    TreeNode left, right;
    TreeNode(int val) {{ this.val = val; }}
}}

public class Solution {{
    public static TreeNode buildTree(String[] tokens) {{
        if (tokens.length == 0 || tokens[0].equals("null")) return null;
        TreeNode root = new TreeNode(Integer.parseInt(tokens[0]));
        Queue<TreeNode> q = new LinkedList<>();
        q.add(root);
        int i = 1;
        while (!q.isEmpty() && i < tokens.length) {{
            TreeNode cur = q.poll();
            if (i < tokens.length && !tokens[i].equals("null")) {{
                cur.left = new TreeNode(Integer.parseInt(tokens[i]));
                q.add(cur.left);
            }}
            i++;
            if (i < tokens.length && !tokens[i].equals("null")) {{
                cur.right = new TreeNode(Integer.parseInt(tokens[i]));
                q.add(cur.right);
            }}
            i++;
        }}
        return root;
    }}

    public static {ret_type} solve(TreeNode root) {{
        // Write your tree traversal / recursion logic here
        return {default_ret};
    }}

    public static void main(String[] args) {{
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        String[] tokens = new String[n];
        for (int i = 0; i < n; i++) tokens[i] = sc.next();
        System.out.println(solve(buildTree(tokens)));
    }}
}}"""

def java_graph_boilerplate(has_src_dst: bool = False, ret_type: str = "int", fn_name: str = "solve") -> str:
    extra_read = "\n        int src = sc.nextInt();\n        int dst = sc.nextInt();" if has_src_dst else ""
    extra_sig = ", int src, int dst" if has_src_dst else ""
    extra_call = ", src, dst" if has_src_dst else ""
    default_ret = "false" if ret_type == "boolean" else "0"
    return f"""import java.util.*;

public class Solution {{
    public static {ret_type} {fn_name}(int v, int[][] edges{extra_sig}) {{
        // Write your graph traversal logic here
        return {default_ret};
    }}

    public static void main(String[] args) {{
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int v = sc.nextInt();
        int e = sc.nextInt();
        int[][] edges = new int[e][2];
        for (int i = 0; i < e; i++) {{
            edges[i][0] = sc.nextInt();
            edges[i][1] = sc.nextInt();
        }}{extra_read}
        System.out.println({fn_name}(v, edges{extra_call}));
    }}
}}"""

# ===========================================================================
# C++ Boilerplate Templates (Modern C++ STL)
# ===========================================================================
CPP_HEADERS = """#include <iostream>
#include <vector>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <algorithm>
#include <queue>
#include <stack>
#include <climits>
using namespace std;"""

def _cpp_type(ret_type: str) -> str:
    return {"boolean": "bool", "String": "string", "int[]": "vector<int>", "long": "long long"}.get(ret_type, ret_type)

def _cpp_default(ct: str) -> str:
    return {"bool": "false", "string": '""', "vector<int>": "{}", "long long": "0"}.get(ct, "0")

def cpp_arr_to_scalar(ret_type: str, fn_name: str = "solve") -> str:
    ct = _cpp_type(ret_type)
    print_expr = f'({fn_name}(nums) ? "true" : "false")' if ct == "bool" else f"{fn_name}(nums)"
    return f"""{CPP_HEADERS}

{ct} {fn_name}(vector<int>& nums) {{
    // Write your logic here
    return {_cpp_default(ct)};
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> nums(n);
    for (int i = 0; i < n; ++i) cin >> nums[i];
    cout << {print_expr} << "\\n";
    return 0;
}}"""

def cpp_arr_k_to_scalar(ret_type: str, fn_name: str, param2: str = "k") -> str:
    ct = _cpp_type(ret_type)
    if ct == "vector<int>":
        out_block = f"""auto res = {fn_name}(nums, {param2});
    for (size_t i = 0; i < res.size(); ++i) cout << (i ? " " : "") << res[i];
    cout << "\\n";"""
    elif ct == "bool":
        out_block = f'cout << ({fn_name}(nums, {param2}) ? "true" : "false") << "\\n";'
    else:
        out_block = f'cout << {fn_name}(nums, {param2}) << "\\n";'
    return f"""{CPP_HEADERS}

{ct} {fn_name}(vector<int>& nums, int {param2}) {{
    // Write your logic here
    return {_cpp_default(ct)};
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> nums(n);
    for (int i = 0; i < n; ++i) cin >> nums[i];
    int {param2};
    cin >> {param2};
    {out_block}
    return 0;
}}"""

def cpp_str_to_scalar(ret_type: str, fn_name: str, two_lines: bool = False) -> str:
    ct = _cpp_type(ret_type)
    if two_lines:
        sig = f"{ct} {fn_name}(const string& s1, const string& s2)"
        read_block = "string s1, s2;\n    getline(cin, s1);\n    getline(cin, s2);"
        call = f"{fn_name}(s1, s2)"
    else:
        sig = f"{ct} {fn_name}(const string& s)"
        read_block = "string s;\n    getline(cin, s);"
        call = f"{fn_name}(s)"
    out_expr = f'({call} ? "true" : "false")' if ct == "bool" else call
    return f"""{CPP_HEADERS}

{sig} {{
    // Write your logic here
    return {_cpp_default(ct)};
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    {read_block}
    cout << {out_expr} << "\\n";
    return 0;
}}"""

def cpp_int_to_scalar(ret_type: str, fn_name: str, two_ints: bool = False) -> str:
    ct = _cpp_type(ret_type)
    if two_ints:
        sig = f"{ct} {fn_name}(long long a, long long b)"
        main_body = f'long long a, b;\n    if (!(cin >> a >> b)) return 0;\n    cout << {fn_name}(a, b) << "\\n";'
    else:
        sig = f"{ct} {fn_name}(int n)"
        main_body = f'int n;\n    if (!(cin >> n)) return 0;\n    cout << {fn_name}(n) << "\\n";'
    return f"""{CPP_HEADERS}

{sig} {{
    // Write your logic here
    return {_cpp_default(ct)};
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    {main_body}
    return 0;
}}"""

def cpp_tree_boilerplate(ret_type: str = "int") -> str:
    ct = _cpp_type(ret_type)
    out_expr = '(solve(root) ? "true" : "false")' if ct == "bool" else "solve(root)"
    return f"""{CPP_HEADERS}

struct TreeNode {{
    int val;
    TreeNode *left, *right;
    TreeNode(int v) : val(v), left(nullptr), right(nullptr) {{}}
}};

TreeNode* buildTree(const vector<string>& tokens) {{
    if (tokens.empty() || tokens[0] == "null") return nullptr;
    TreeNode* root = new TreeNode(stoi(tokens[0]));
    queue<TreeNode*> q;
    q.push(root);
    size_t i = 1;
    while (!q.empty() && i < tokens.size()) {{
        TreeNode* cur = q.front(); q.pop();
        if (i < tokens.size() && tokens[i] != "null") {{
            cur->left = new TreeNode(stoi(tokens[i]));
            q.push(cur->left);
        }}
        ++i;
        if (i < tokens.size() && tokens[i] != "null") {{
            cur->right = new TreeNode(stoi(tokens[i]));
            q.push(cur->right);
        }}
        ++i;
    }}
    return root;
}}

{ct} solve(TreeNode* root) {{
    // Write your tree traversal / recursion logic here
    return {_cpp_default(ct)};
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<string> tokens(n);
    for (int i = 0; i < n; ++i) cin >> tokens[i];
    TreeNode* root = buildTree(tokens);
    cout << {out_expr} << "\\n";
    return 0;
}}"""

def cpp_graph_boilerplate(has_src_dst: bool = False, ret_type: str = "int", fn_name: str = "solve") -> str:
    ct = _cpp_type(ret_type)
    extra_sig = ", int src, int dst" if has_src_dst else ""
    extra_read = "\n    int src, dst;\n    cin >> src >> dst;" if has_src_dst else ""
    extra_call = ", src, dst" if has_src_dst else ""
    out_expr = f'({fn_name}(v, edges{extra_call}) ? "true" : "false")' if ct == "bool" else f"{fn_name}(v, edges{extra_call})"
    return f"""{CPP_HEADERS}

{ct} {fn_name}(int v, const vector<pair<int, int>>& edges{extra_sig}) {{
    // Write your graph traversal logic here
    return {_cpp_default(ct)};
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int v, e;
    if (!(cin >> v >> e)) return 0;
    vector<pair<int, int>> edges(e);
    for (int i = 0; i < e; ++i) cin >> edges[i].first >> edges[i].second;{extra_read}
    cout << {out_expr} << "\\n";
    return 0;
}}"""

# ===========================================================================
# C Boilerplate Templates (C17 / Standard C Library)
# ===========================================================================
C_HEADERS = """#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <limits.h>"""

def _c_type(ret_type: str) -> str:
    return {"boolean": "bool", "String": "void", "int[]": "void", "long": "long long"}.get(ret_type, ret_type)

def c_arr_to_scalar(ret_type: str, fn_name: str = "solve") -> str:
    ct = _c_type(ret_type)
    if ct == "void":
        fn_def = f"void {fn_name}(int* nums, int n) {{\n    // Modify or print space-separated output here\n}}"
        call_stmt = f"{fn_name}(nums, n);\n    printf(\"\\n\");"
    elif ct == "bool":
        fn_def = f"bool {fn_name}(const int* nums, int n) {{\n    // Write your logic here\n    return false;\n}}"
        call_stmt = f'printf("%s\\n", {fn_name}(nums, n) ? "true" : "false");'
    else:
        fn_def = f"{ct} {fn_name}(const int* nums, int n) {{\n    // Write your logic here\n    return 0;\n}}"
        call_stmt = f'printf("%d\\n", {fn_name}(nums, n));'
    return f"""{C_HEADERS}

{fn_def}

int main(void) {{
    int n;
    if (scanf("%d", &n) != 1) return 0;
    int* nums = (int*)malloc((size_t)(n > 0 ? n : 1) * sizeof(int));
    for (int i = 0; i < n; ++i) scanf("%d", &nums[i]);
    {call_stmt}
    free(nums);
    return 0;
}}"""

def c_arr_k_to_scalar(ret_type: str, fn_name: str, param2: str = "k") -> str:
    ct = _c_type(ret_type)
    if ct == "void":
        fn_def = f"void {fn_name}(int* nums, int n, int {param2}) {{\n    // Print space-separated result here\n}}"
        call_stmt = f"{fn_name}(nums, n, {param2});\n    printf(\"\\n\");"
    elif ct == "bool":
        fn_def = f"bool {fn_name}(const int* nums, int n, int {param2}) {{\n    // Write your logic here\n    return false;\n}}"
        call_stmt = f'printf("%s\\n", {fn_name}(nums, n, {param2}) ? "true" : "false");'
    else:
        fn_def = f"{ct} {fn_name}(const int* nums, int n, int {param2}) {{\n    // Write your logic here\n    return 0;\n}}"
        call_stmt = f'printf("%d\\n", {fn_name}(nums, n, {param2}));'
    return f"""{C_HEADERS}

{fn_def}

int main(void) {{
    int n;
    if (scanf("%d", &n) != 1) return 0;
    int* nums = (int*)malloc((size_t)(n > 0 ? n : 1) * sizeof(int));
    for (int i = 0; i < n; ++i) scanf("%d", &nums[i]);
    int {param2};
    scanf("%d", &{param2});
    {call_stmt}
    free(nums);
    return 0;
}}"""

def c_str_to_scalar(ret_type: str, fn_name: str, two_lines: bool = False) -> str:
    ct = _c_type(ret_type)
    strip_fn = "static void strip_nl(char* s) { size_t l = strlen(s); while (l && (s[l-1] == '\\n' || s[l-1] == '\\r')) s[--l] = '\\0'; }"
    if two_lines:
        if ct == "bool":
            fn_def = f"bool {fn_name}(const char* s1, const char* s2) {{\n    // Write your logic here\n    return false;\n}}"
            call = f'printf("%s\\n", {fn_name}(s1, s2) ? "true" : "false");'
        else:
            fn_def = f"{ct} {fn_name}(const char* s1, const char* s2) {{\n    // Write your logic here\n    return 0;\n}}"
            call = f'printf("%d\\n", {fn_name}(s1, s2));'
        read_blk = "static char s1[200005], s2[200005];\n    if (!fgets(s1, sizeof(s1), stdin)) s1[0] = '\\0';\n    if (!fgets(s2, sizeof(s2), stdin)) s2[0] = '\\0';\n    strip_nl(s1); strip_nl(s2);"
    else:
        if ct == "void":
            fn_def = f"void {fn_name}(const char* s) {{\n    // Print result string here\n}}"
            call = f"{fn_name}(s);"
        elif ct == "bool":
            fn_def = f"bool {fn_name}(const char* s) {{\n    // Write your logic here\n    return false;\n}}"
            call = f'printf("%s\\n", {fn_name}(s) ? "true" : "false");'
        else:
            fn_def = f"{ct} {fn_name}(const char* s) {{\n    // Write your logic here\n    return 0;\n}}"
            call = f'printf("%d\\n", {fn_name}(s));'
        read_blk = "static char s[200005];\n    if (!fgets(s, sizeof(s), stdin)) s[0] = '\\0';\n    strip_nl(s);"
    return f"""{C_HEADERS}

{strip_fn}

{fn_def}

int main(void) {{
    {read_blk}
    {call}
    return 0;
}}"""

def c_int_to_scalar(ret_type: str, fn_name: str, two_ints: bool = False) -> str:
    ct = _c_type(ret_type)
    fmt = "%lld" if ct == "long long" else "%d"
    if two_ints:
        sig = f"{ct} {fn_name}(long long a, long long b)"
        main_body = f'long long a, b;\n    if (scanf("%lld %lld", &a, &b) != 2) return 0;\n    printf("{fmt}\\n", ({ct}){fn_name}(a, b));'
    else:
        sig = f"{ct} {fn_name}(int n)"
        main_body = f'int n;\n    if (scanf("%d", &n) != 1) return 0;\n    printf("{fmt}\\n", {fn_name}(n));'
    return f"""{C_HEADERS}

{sig} {{
    // Write your logic here
    return 0;
}}

int main(void) {{
    {main_body}
    return 0;
}}"""

def c_tree_boilerplate(ret_type: str = "int") -> str:
    ct = _c_type(ret_type)
    if ct == "void":
        fn_def = "void solve(struct TreeNode* root) {\n    // Print space-separated traversal here\n}"
        call = 'solve(root);\n    printf("\\n");'
    elif ct == "bool":
        fn_def = "bool solve(struct TreeNode* root) {\n    // Write your BST/tree logic here\n    return false;\n}"
        call = 'printf("%s\\n", solve(root) ? "true" : "false");'
    else:
        fn_def = "int solve(struct TreeNode* root) {\n    // Write your tree logic here\n    return 0;\n}"
        call = 'printf("%d\\n", solve(root));'
    return f"""{C_HEADERS}

struct TreeNode {{
    int val;
    struct TreeNode *left, *right;
}};

static struct TreeNode* new_node(int v) {{
    struct TreeNode* nd = (struct TreeNode*)malloc(sizeof(struct TreeNode));
    nd->val = v; nd->left = nd->right = NULL;
    return nd;
}}

struct TreeNode* build_tree(char tokens[][32], int n) {{
    if (n == 0 || strcmp(tokens[0], "null") == 0) return NULL;
    struct TreeNode* root = new_node(atoi(tokens[0]));
    struct TreeNode** q = (struct TreeNode**)malloc((size_t)n * sizeof(struct TreeNode*));
    int head = 0, tail = 0, i = 1;
    q[tail++] = root;
    while (head < tail && i < n) {{
        struct TreeNode* cur = q[head++];
        if (i < n && strcmp(tokens[i], "null") != 0) {{
            cur->left = new_node(atoi(tokens[i]));
            q[tail++] = cur->left;
        }}
        i++;
        if (i < n && strcmp(tokens[i], "null") != 0) {{
            cur->right = new_node(atoi(tokens[i]));
            q[tail++] = cur->right;
        }}
        i++;
    }}
    free(q);
    return root;
}}

{fn_def}

int main(void) {{
    int n;
    if (scanf("%d", &n) != 1) return 0;
    char (*tokens)[32] = malloc((size_t)(n > 0 ? n : 1) * 32);
    for (int i = 0; i < n; ++i) scanf("%31s", tokens[i]);
    struct TreeNode* root = build_tree(tokens, n);
    {call}
    free(tokens);
    return 0;
}}"""

def c_graph_boilerplate(has_src_dst: bool = False, ret_type: str = "int", fn_name: str = "solve") -> str:
    ct = _c_type(ret_type)
    extra_sig = ", int src, int dst" if has_src_dst else ""
    extra_read = "\n    int src, dst;\n    scanf(\"%d %d\", &src, &dst);" if has_src_dst else ""
    extra_call = ", src, dst" if has_src_dst else ""
    out_fmt = '"%s\\n"' if ct == "bool" else '"%d\\n"'
    out_arg = f'{fn_name}(v, e, edges{extra_call}) ? "true" : "false"' if ct == "bool" else f"{fn_name}(v, e, edges{extra_call})"
    default_ret = "false" if ct == "bool" else "0"
    return f"""{C_HEADERS}

{ct} {fn_name}(int v, int e, int edges[][2]{extra_sig}) {{
    // Write your graph traversal logic here
    return {default_ret};
}}

int main(void) {{
    int v, e;
    if (scanf("%d %d", &v, &e) != 2) return 0;
    int (*edges)[2] = malloc((size_t)(e > 0 ? e : 1) * sizeof(*edges));
    for (int i = 0; i < e; ++i) scanf("%d %d", &edges[i][0], &edges[i][1]);{extra_read}
    printf({out_fmt}, {out_arg});
    free(edges);
    return 0;
}}"""

# ===========================================================================
# 60 Placement Coding Problems Builder
# ===========================================================================
def build_all_60() -> list[dict]:
    p = []

    # 1. Two Sum
    p.append(make_problem(
        "two-sum", "Two Sum", "coding_arrays", "easy",
        "Given `n`, an integer array `nums` of length `n`, and an integer `target`, print the 0-based indices of the two numbers adding up to `target` separated by a space.",
        "2 <= n <= 10^4, -10^9 <= nums[i] <= 10^9",
        "import sys\n\ndef two_sum(nums: list[int], target: int) -> list[int]:\n    # Write your solution here (hash map or two pointers after sorting indices)\n    pass\n\nif __name__ == '__main__':\n    lines = sys.stdin.read().split()\n    n = int(lines[0])\n    nums = list(map(int, lines[1:n+1]))\n    target = int(lines[n+1])\n    a, b = two_sum(nums, target)\n    print(a, b)",
        java_arr_k_to_scalar("int[]", "twoSum", "target"),
        cpp_arr_k_to_scalar("int[]", "twoSum", "target"),
        c_arr_k_to_scalar("int[]", "two_sum", "target"),
        "import sys\ndef two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return seen[target - x], i\n        seen[x] = i\nif __name__ == '__main__':\n    lines = sys.stdin.read().split()\n    n = int(lines[0])\n    nums = list(map(int, lines[1:n+1]))\n    target = int(lines[n+1])\n    a, b = two_sum(nums, target)\n    print(f'{a} {b}')",
        [("4\n2 7 11 15\n9", "0 1"), ("3\n3 2 4\n6", "1 2")],
        [("2\n3 3\n6", "0 1"), ("5\n-1 -2 -3 -4 -5\n-8", "2 4"), ("4\n0 4 3 0\n0", "0 3"), ("5\n10 20 30 40 50\n90", "3 4")],
        fixed_id="22222222-0000-0000-0000-000000000001"
    ))

    # 2. Valid Palindrome
    p.append(make_problem(
        "valid-palindrome", "Valid Palindrome", "coding_strings", "easy",
        "Given a string `s`, convert uppercase letters to lowercase and ignore non-alphanumeric characters. Print `true` if it is a palindrome, else `false`.",
        "1 <= s.length <= 2 * 10^5",
        "import sys\n\ndef is_palindrome(s: str) -> bool:\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    s = sys.stdin.readline().rstrip('\\n')\n    print(str(is_palindrome(s)).lower())",
        java_str_to_scalar("boolean", "isPalindrome"),
        cpp_str_to_scalar("boolean", "isPalindrome"),
        c_str_to_scalar("boolean", "is_palindrome"),
        "import sys\ndef is_palindrome(s):\n    c = [ch.lower() for ch in s if ch.isalnum()]\n    return c == c[::-1]\nif __name__ == '__main__':\n    s = sys.stdin.readline().rstrip('\\n')\n    print(str(is_palindrome(s)).lower())",
        [("A man, a plan, a canal: Panama", "true"), ("race a car", "false")],
        [(" ", "true"), ("0P", "false"), ("ab_a", "true"), ("12321", "true")],
        fixed_id="22222222-0000-0000-0000-000000000002"
    ))

    # 3. Maximum Subarray
    p.append(make_problem(
        "max-subarray", "Maximum Subarray (Kadane's Algorithm)", "coding_arrays", "medium",
        "Given `n` and an integer array `nums`, find the contiguous subarray with the largest sum and print its sum.",
        "1 <= n <= 10^5, -10^4 <= nums[i] <= 10^4",
        "import sys\n\ndef max_sub_array(nums: list[int]) -> int:\n    # Write your solution here (Kadane's or Divide & Conquer)\n    pass\n\nif __name__ == '__main__':\n    lines = sys.stdin.read().split()\n    n = int(lines[0])\n    nums = list(map(int, lines[1:n+1]))\n    print(max_sub_array(nums))",
        java_arr_to_scalar("int", "maxSubArray"),
        cpp_arr_to_scalar("int", "maxSubArray"),
        c_arr_to_scalar("int", "max_sub_array"),
        "import sys\ndef max_sub_array(nums):\n    cur = best = nums[0]\n    for x in nums[1:]:\n        cur = max(x, cur + x)\n        best = max(best, cur)\n    return best\nif __name__ == '__main__':\n    lines = sys.stdin.read().split()\n    n = int(lines[0])\n    nums = list(map(int, lines[1:n+1]))\n    print(max_sub_array(nums))",
        [("9\n-2 1 -3 4 -1 2 1 -5 4", "6"), ("1\n1", "1")],
        [("5\n5 4 -1 7 8", "23"), ("4\n-5 -2 -8 -1", "-1"), ("3\n-2 -1 -3", "-1"), ("6\n0 0 0 0 0 0", "0")],
        fixed_id="22222222-0000-0000-0000-000000000003"
    ))

    def add_arr_prob(slug, title, diff, desc, const, sol_body, samples, hiddens, ret_type="int", node="coding_arrays"):
        py_start = "import sys\n\ndef solve(nums: list[int]):\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(solve(d[1:n+1]))"
        py_sol = f"import sys\n{sol_body}\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(solve(d[1:n+1]))"
        p.append(make_problem(
            slug, title, node, diff, desc, const,
            py_start,
            java_arr_to_scalar(ret_type, "solve"),
            cpp_arr_to_scalar(ret_type, "solve"),
            c_arr_to_scalar(ret_type, "solve"),
            py_sol, samples, hiddens
        ))

    # 4..20: Arrays & Hashing
    add_arr_prob("best-time-stock", "Best Time to Buy and Sell Stock", "easy",
        "Given daily stock prices, print the maximum profit from one buy and one later sell (0 if no profit possible).",
        "1 <= n <= 10^5, 0 <= prices[i] <= 10^4",
        "def solve(prices):\n    mn = float('inf'); best = 0\n    for x in prices:\n        mn = min(mn, x); best = max(best, x - mn)\n    return best",
        [("6\n7 1 5 3 6 4", "5"), ("5\n7 6 4 3 1", "0")],
        [("4\n1 2 3 4", "3"), ("3\n2 4 1", "2"), ("1\n10", "0"), ("5\n3 3 3 3 3", "0")])

    add_arr_prob("contains-duplicate", "Contains Duplicate", "easy",
        "Given an integer array, print `true` if any value appears at least twice, else `false`.",
        "1 <= n <= 10^5",
        "def solve(nums):\n    return str(len(nums) != len(set(nums))).lower()",
        [("4\n1 2 3 1", "true"), ("4\n1 2 3 4", "false")],
        [("1\n5", "false"), ("5\n1 1 1 3 3", "true"), ("2\n-1 -1", "true"), ("4\n-1 0 1 2", "false")],
        ret_type="boolean")

    add_arr_prob("missing-number", "Missing Number", "easy",
        "Given `n` distinct numbers in range `[0, n]`, print the single missing number.",
        "1 <= n <= 10^4",
        "def solve(nums):\n    n = len(nums)\n    return n * (n + 1) // 2 - sum(nums)",
        [("3\n3 0 1", "2"), ("2\n0 1", "2")],
        [("9\n9 6 4 2 3 5 7 0 1", "8"), ("1\n0", "1"), ("1\n1", "0"), ("4\n4 3 1 0", "2")])

    add_arr_prob("single-number", "Single Number", "easy",
        "Every element appears twice except one. Find and print that single element in O(N) time and O(1) space.",
        "1 <= n <= 3 * 10^4",
        "def solve(nums):\n    res = 0\n    for x in nums: res ^= x\n    return res",
        [("3\n2 2 1", "1"), ("5\n4 1 2 1 2", "4")],
        [("1\n99", "99"), ("7\n-1 3 5 3 -1 5 7", "7"), ("3\n0 5 0", "5"), ("5\n-10 -20 -10 -30 -20", "-30")])

    add_arr_prob("majority-element", "Majority Element", "easy",
        "Find the element that appears strictly more than `floor(n / 2)` times.",
        "1 <= n <= 5 * 10^4",
        "def solve(nums):\n    cand, cnt = 0, 0\n    for x in nums:\n        if cnt == 0: cand = x\n        cnt += 1 if x == cand else -1\n    return cand",
        [("3\n3 2 3", "3"), ("7\n2 2 1 1 1 2 2", "2")],
        [("1\n9", "9"), ("5\n6 5 5 6 6", "6"), ("5\n-1 -1 2 -1 3", "-1"), ("4\n8 8 8 1", "8")])

    add_arr_prob("move-zeroes", "Move Zeroes", "easy",
        "Move all `0`s to the end of the array while maintaining the relative order of non-zero elements. Print space-separated result.",
        "1 <= n <= 10^4",
        "def solve(nums):\n    nz = [x for x in nums if x != 0]\n    res = nz + [0] * (len(nums) - len(nz))\n    return ' '.join(map(str, res))",
        [("5\n0 1 0 3 12", "1 3 12 0 0"), ("1\n0", "0")],
        [("4\n0 0 0 1", "1 0 0 0"), ("3\n4 5 6", "4 5 6"), ("3\n0 0 0", "0 0 0"), ("4\n-1 0 -2 0", "-1 -2 0 0")],
        ret_type="String")

    add_arr_prob("second-largest", "Second Largest Distinct Element", "easy",
        "Print the second largest distinct integer in the array, or `-1` if it does not exist.",
        "1 <= n <= 10^5",
        "def solve(nums):\n    u = sorted(set(nums), reverse=True)\n    return u[1] if len(u) >= 2 else -1",
        [("6\n12 35 1 10 34 1", "34"), ("3\n10 10 10", "-1")],
        [("2\n5 10", "5"), ("4\n-5 -2 -9 -2", "-5"), ("1\n42", "-1"), ("5\n100 100 99 99 98", "99")])

    add_arr_prob("product-except-self", "Product of Array Except Self", "medium",
        "Print an array where `ans[i]` equals the product of all elements except `nums[i]` without using division.",
        "2 <= n <= 10^5",
        "def solve(nums):\n    n = len(nums); res = [1] * n; pref = 1\n    for i in range(n): res[i] = pref; pref *= nums[i]\n    suff = 1\n    for i in range(n - 1, -1, -1): res[i] *= suff; suff *= nums[i]\n    return ' '.join(map(str, res))",
        [("4\n1 2 3 4", "24 12 8 6"), ("5\n-1 1 0 -3 3", "0 0 9 0 0")],
        [("2\n3 5", "5 3"), ("3\n0 0 2", "0 0 0"), ("3\n-2 -3 -4", "12 8 6"), ("4\n1 1 1 1", "1 1 1 1")],
        ret_type="String")

    add_arr_prob("container-most-water", "Container With Most Water", "medium",
        "Given `n` vertical line heights, find two lines that together with the x-axis form a container holding the most water.",
        "2 <= n <= 10^5",
        "def solve(h):\n    l, r, best = 0, len(h) - 1, 0\n    while l < r:\n        best = max(best, min(h[l], h[r]) * (r - l))\n        if h[l] < h[r]: l += 1\n        else: r -= 1\n    return best",
        [("9\n1 8 6 2 5 4 8 3 7", "49"), ("2\n1 1", "1")],
        [("5\n4 3 2 1 4", "16"), ("3\n1 2 1", "2"), ("2\n0 5", "0"), ("4\n10 9 8 7", "21")])

    add_arr_prob("trapping-rain-water", "Trapping Rain Water", "hard",
        "Given `n` non-negative integers representing an elevation map where width of each bar is 1, compute how much water it can trap after raining.",
        "1 <= n <= 2 * 10^4",
        "def solve(h):\n    l, r = 0, len(h) - 1; lm = rm = ans = 0\n    while l < r:\n        if h[l] < h[r]: lm = max(lm, h[l]); ans += lm - h[l]; l += 1\n        else: rm = max(rm, h[r]); ans += rm - h[r]; r -= 1\n    return ans",
        [("12\n0 1 0 2 1 0 1 3 2 1 2 1", "6"), ("6\n4 2 0 3 2 5", "9")],
        [("3\n1 0 1", "1"), ("4\n1 2 3 4", "0"), ("1\n5", "0"), ("5\n5 0 0 0 5", "15")])

    add_arr_prob("longest-consecutive-seq", "Longest Consecutive Sequence", "medium",
        "Given an unsorted array of integers, print the length of the longest consecutive elements sequence in O(N) time.",
        "0 <= n <= 10^5",
        "def solve(nums):\n    s = set(nums); best = 0\n    for x in s:\n        if x - 1 not in s:\n            y = x\n            while y in s: y += 1\n            best = max(best, y - x)\n    return best",
        [("6\n100 4 200 1 3 2", "4"), ("10\n0 3 7 2 5 8 4 6 0 1", "9")],
        [("1\n5", "1"), ("4\n10 20 30 40", "1"), ("5\n-2 -1 0 1 2", "5"), ("4\n1 2 2 3", "3")])

    add_arr_prob("find-peak-element", "Find Peak Element Index", "medium",
        "A peak element is strictly greater than its neighbors (assuming out-of-bounds are -infinity). Print the 0-based index of the first peak element.",
        "1 <= n <= 10^4",
        "def solve(nums):\n    for i, x in enumerate(nums):\n        left = nums[i-1] if i > 0 else float('-inf')\n        right = nums[i+1] if i + 1 < len(nums) else float('-inf')\n        if x > left and x > right: return i\n    return 0",
        [("4\n1 2 3 1", "2"), ("7\n1 2 1 3 5 6 4", "1")],
        [("1\n10", "0"), ("3\n5 4 3", "0"), ("3\n1 2 3", "2"), ("4\n1 5 2 6", "1")])

    add_arr_prob("sort-colors", "Sort 0s, 1s, and 2s (Dutch National Flag)", "medium",
        "Given an array containing only 0, 1, and 2, sort it in-place in a single pass and print the sorted elements.",
        "1 <= n <= 10^5",
        "def solve(nums):\n    l, m, r = 0, 0, len(nums) - 1\n    while m <= r:\n        if nums[m] == 0: nums[l], nums[m] = nums[m], nums[l]; l += 1; m += 1\n        elif nums[m] == 1: m += 1\n        else: nums[m], nums[r] = nums[r], nums[m]; r -= 1\n    return ' '.join(map(str, nums))",
        [("6\n2 0 2 1 1 0", "0 0 1 1 2 2"), ("3\n2 0 1", "0 1 2")],
        [("4\n1 1 0 0", "0 0 1 1"), ("1\n2", "2"), ("3\n2 2 2", "2 2 2"), ("5\n0 1 2 0 1", "0 0 1 1 2")],
        ret_type="String")

    add_arr_prob("equilibrium-index", "Pivot / Equilibrium Index", "easy",
        "Find the leftmost 0-based index where the sum of elements strictly to the left equals the sum strictly to the right. Print `-1` if none exists.",
        "1 <= n <= 10^4",
        "def solve(nums):\n    tot = sum(nums); left = 0\n    for i, x in enumerate(nums):\n        if left == tot - left - x: return i\n        left += x\n    return -1",
        [("6\n1 7 3 6 5 6", "3"), ("3\n1 2 3", "-1")],
        [("3\n2 1 -1", "0"), ("1\n5", "0"), ("4\n0 0 0 0", "0"), ("3\n1 -1 5", "2")])

    add_arr_prob("max-product-subarray", "Maximum Product Subarray", "medium",
        "Find the contiguous subarray within an array that has the largest product and print the product.",
        "1 <= n <= 2 * 10^4",
        "def solve(nums):\n    mx = mn = ans = nums[0]\n    for x in nums[1:]:\n        cands = (x, mx * x, mn * x)\n        mx, mn = max(cands), min(cands)\n        ans = max(ans, mx)\n    return ans",
        [("4\n2 3 -2 4", "6"), ("3\n-2 0 -1", "0")],
        [("3\n-2 3 -4", "24"), ("2\n-3 -4", "12"), ("1\n-5", "-5"), ("4\n0 2 3 0", "6")])

    add_arr_prob("leaders-in-array", "Leaders in an Array", "easy",
        "An element is a leader if it is greater than or equal to all elements to its right. Print all leaders in left-to-right order.",
        "1 <= n <= 10^5",
        "def solve(nums):\n    res, mx = [], float('-inf')\n    for x in reversed(nums):\n        if x >= mx: res.append(x); mx = x\n    return ' '.join(map(str, reversed(res)))",
        [("6\n16 17 4 3 5 2", "17 5 2"), ("5\n10 4 2 4 1", "10 4 4 1")],
        [("3\n1 2 3", "3"), ("3\n3 2 1", "3 2 1"), ("1\n7", "7"), ("4\n5 5 5 5", "5 5 5 5")],
        ret_type="String")

    add_arr_prob("min-in-rotated-sorted", "Find Minimum in Rotated Sorted Array", "medium",
        "Given a rotated sorted array of unique elements, find the minimum element in O(log N) time.",
        "1 <= n <= 5000",
        "def solve(nums):\n    l, r = 0, len(nums) - 1\n    while l < r:\n        m = (l + r) // 2\n        if nums[m] > nums[r]: l = m + 1\n        else: r = m\n    return nums[l]",
        [("5\n3 4 5 1 2", "1"), ("7\n4 5 6 7 0 1 2", "0")],
        [("4\n11 13 15 17", "11"), ("2\n2 1", "1"), ("1\n4", "4"), ("6\n2 3 4 5 6 1", "1")])

    # 21..26: Multi-arg Arrays / Binary Search / Intervals
    def add_raw_prob(slug, title, node, diff, desc, const, py_start, java_start, cpp_start, c_start, py_sol, samples, hiddens):
        p.append(make_problem(slug, title, node, diff, desc, const, py_start, java_start, cpp_start, c_start, py_sol, samples, hiddens))

    add_raw_prob("rotate-array-k", "Rotate Array Right by K Steps", "coding_arrays", "medium",
        "Given `n`, `n` integers, and `k`, rotate the array to the right by `k` steps and print it.",
        "1 <= n <= 10^5, 0 <= k <= 10^5",
        "import sys\n\ndef rotate(nums: list[int], k: int) -> list[int]:\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; nums = d[1:n+1]; k = d[n+1]\n    print(' '.join(map(str, rotate(nums, k))))",
        java_arr_k_to_scalar("int[]", "rotate", "k"),
        cpp_arr_k_to_scalar("int[]", "rotate", "k"),
        c_arr_k_to_scalar("int[]", "rotate", "k"),
        "import sys\ndef rotate(nums, k):\n    k %= len(nums)\n    return nums[-k:] + nums[:-k] if k else nums\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; nums = d[1:n+1]; k = d[n+1]\n    print(' '.join(map(str, rotate(nums, k))))",
        [("7\n1 2 3 4 5 6 7\n3", "5 6 7 1 2 3 4"), ("4\n-1 -100 3 99\n2", "3 99 -1 -100")],
        [("3\n1 2 3\n3", "1 2 3"), ("5\n10 20 30 40 50\n7", "40 50 10 20 30"), ("4\n1 2 3 4\n0", "1 2 3 4"), ("1\n5\n10", "5")])

    add_raw_prob("binary-search", "Binary Search", "coding_arrays", "easy",
        "Given `n`, a sorted array of `n` integers, and `target`, print the 0-based index of `target`, or `-1` if not found. Iterative, recursive, or standard library approaches are all valid.",
        "1 <= n <= 10^4",
        "import sys\n\ndef search(nums: list[int], target: int) -> int:\n    # Implement binary search (iterative or recursive)\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(search(d[1:n+1], d[n+1]))",
        java_arr_k_to_scalar("int", "search", "target"),
        cpp_arr_k_to_scalar("int", "search", "target"),
        c_arr_k_to_scalar("int", "search", "target"),
        "import sys\ndef search(nums, target):\n    l, r = 0, len(nums) - 1\n    while l <= r:\n        m = (l + r) // 2\n        if nums[m] == target: return m\n        elif nums[m] < target: l = m + 1\n        else: r = m - 1\n    return -1\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(search(d[1:n+1], d[n+1]))",
        [("6\n-1 0 3 5 9 12\n9", "4"), ("6\n-1 0 3 5 9 12\n2", "-1")],
        [("1\n5\n5", "0"), ("4\n1 3 5 7\n7", "3"), ("1\n5\n-5", "-1"), ("5\n-10 -5 0 5 10\n-10", "0")])

    add_raw_prob("subarray-sum-k", "Subarray Sum Equals K", "coding_arrays", "medium",
        "Given `n`, an array of integers, and `k`, print the total number of contiguous subarrays whose sum equals `k`.",
        "1 <= n <= 2 * 10^4",
        "import sys\n\ndef subarray_sum(nums: list[int], k: int) -> int:\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(subarray_sum(d[1:n+1], d[n+1]))",
        java_arr_k_to_scalar("int", "subarraySum", "k"),
        cpp_arr_k_to_scalar("int", "subarraySum", "k"),
        c_arr_k_to_scalar("int", "subarray_sum", "k"),
        "import sys\nfrom collections import defaultdict\ndef subarray_sum(nums, k):\n    cnt = defaultdict(int); cnt[0] = 1; s = ans = 0\n    for x in nums:\n        s += x; ans += cnt[s - k]; cnt[s] += 1\n    return ans\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(subarray_sum(d[1:n+1], d[n+1]))",
        [("3\n1 1 1\n2", "2"), ("3\n1 2 3\n3", "2")],
        [("5\n1 -1 1 -1 1\n0", "6"), ("2\n3 4\n7", "1"), ("1\n5\n5", "1"), ("3\n1 2 3\n10", "0")])

    add_raw_prob("kth-largest-element", "Kth Largest Element in an Array", "coding_arrays", "medium",
        "Given `n`, an integer array `nums`, and `k`, print the `k`-th largest element in the array.",
        "1 <= k <= n <= 10^5",
        "import sys\n\ndef find_kth_largest(nums: list[int], k: int) -> int:\n    # Write your solution here (Heap or QuickSelect)\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(find_kth_largest(d[1:n+1], d[n+1]))",
        java_arr_k_to_scalar("int", "findKthLargest", "k"),
        cpp_arr_k_to_scalar("int", "findKthLargest", "k"),
        c_arr_k_to_scalar("int", "find_kth_largest", "k"),
        "import sys, heapq\ndef find_kth_largest(nums, k):\n    return heapq.nlargest(k, nums)[-1]\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(find_kth_largest(d[1:n+1], d[n+1]))",
        [("6\n3 2 1 5 6 4\n2", "5"), ("9\n3 2 3 1 2 4 5 5 6\n4", "4")],
        [("1\n10\n1", "10"), ("4\n-1 -2 -3 -4\n2", "-2"), ("4\n5 5 5 5\n3", "5"), ("5\n1 2 3 4 5\n5", "1")])

    add_raw_prob("max-sum-window-k", "Maximum Sum Subarray of Size K", "coding_arrays", "easy",
        "Given `n`, an integer array, and window size `k`, print the maximum sum of any contiguous subarray of size `k`.",
        "1 <= k <= n <= 10^5",
        "import sys\n\ndef max_window(nums: list[int], k: int) -> int:\n    # Write your sliding window logic here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(max_window(d[1:n+1], d[n+1]))",
        java_arr_k_to_scalar("int", "maxWindow", "k"),
        cpp_arr_k_to_scalar("int", "maxWindow", "k"),
        c_arr_k_to_scalar("int", "max_window", "k"),
        "import sys\ndef max_window(nums, k):\n    cur = best = sum(nums[:k])\n    for i in range(k, len(nums)):\n        cur += nums[i] - nums[i-k]\n        best = max(best, cur)\n    return best\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]\n    print(max_window(d[1:n+1], d[n+1]))",
        [("4\n100 200 300 400\n2", "700"), ("9\n1 4 2 10 23 3 1 0 20\n4", "39")],
        [("3\n2 3 4\n3", "9"), ("5\n-5 -1 -8 -2 -3\n2", "-5"), ("4\n5 1 5 1\n1", "5"), ("3\n0 0 0\n2", "0")])

    JAVA_MERGE_IVS = """import java.util.*;

public class Solution {
    public static int[][] merge(int[][] intervals) {
        // Write your interval merging logic here
        return new int[0][0];
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        int[][] ivs = new int[n][2];
        for (int i = 0; i < n; i++) { ivs[i][0] = sc.nextInt(); ivs[i][1] = sc.nextInt(); }
        for (int[] iv : merge(ivs)) System.out.println(iv[0] + " " + iv[1]);
    }
}"""
    CPP_MERGE_IVS = f"""{CPP_HEADERS}

vector<vector<int>> mergeIntervals(vector<vector<int>>& intervals) {{
    // Write your interval merging logic here
    return {{}};
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<vector<int>> ivs(n, vector<int>(2));
    for (int i = 0; i < n; ++i) cin >> ivs[i][0] >> ivs[i][1];
    for (const auto& iv : mergeIntervals(ivs)) cout << iv[0] << " " << iv[1] << "\\n";
    return 0;
}}"""
    C_MERGE_IVS = f"""{C_HEADERS}

typedef struct {{ int start, end; }} Interval;

void merge_intervals(Interval* ivs, int n) {{
    // Sort and print merged intervals: printf("%d %d\\n", start, end);
}}

int main(void) {{
    int n;
    if (scanf("%d", &n) != 1) return 0;
    Interval* ivs = (Interval*)malloc((size_t)(n > 0 ? n : 1) * sizeof(Interval));
    for (int i = 0; i < n; ++i) scanf("%d %d", &ivs[i].start, &ivs[i].end);
    merge_intervals(ivs, n);
    free(ivs);
    return 0;
}}"""
    add_raw_prob("merge-intervals", "Merge Overlapping Intervals", "coding_arrays", "medium",
        "Given `n` followed by `n` pairs `start end`, merge all overlapping intervals and print each merged interval `start end` on its own line.",
        "1 <= n <= 10^4",
        "import sys\n\ndef merge(intervals: list[list[int]]) -> list[list[int]]:\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; ivs = [[d[1+2*i], d[2+2*i]] for i in range(n)]\n    for a, b in merge(ivs): print(a, b)",
        JAVA_MERGE_IVS, CPP_MERGE_IVS, C_MERGE_IVS,
        "import sys\ndef merge(ivs):\n    ivs.sort()\n    res = [ivs[0]]\n    for s, e in ivs[1:]:\n        if s <= res[-1][1]: res[-1][1] = max(res[-1][1], e)\n        else: res.append([s, e])\n    return res\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; ivs = [[d[1+2*i], d[2+2*i]] for i in range(n)]\n    print('\\n'.join(f'{a} {b}' for a, b in merge(ivs)))",
        [("4\n1 3 2 6 8 10 15 18", "1 6\n8 10\n15 18"), ("2\n1 4 4 5", "1 5")],
        [("3\n1 10 2 3 4 5", "1 10"), ("2\n6 8 1 3", "1 3\n6 8"), ("1\n5 9", "5 9"), ("3\n1 2 2 3 3 4", "1 4")])

    # --- 27..39: Strings & Two Pointers ---
    def add_str_prob(slug, title, diff, desc, const, sol_body, samples, hiddens, ret_type="String", two_lines=False):
        py_start = "import sys\n\ndef solve(lines: list[str]):\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    lines = sys.stdin.read().splitlines()\n    print(solve(lines))"
        py_sol = f"import sys\n{sol_body}\nif __name__ == '__main__':\n    lines = sys.stdin.read().splitlines()\n    print(solve(lines))"
        p.append(make_problem(
            slug, title, "coding_strings", diff, desc, const,
            py_start,
            java_str_to_scalar(ret_type, "solve", two_lines=two_lines),
            cpp_str_to_scalar(ret_type, "solve", two_lines=two_lines),
            c_str_to_scalar(ret_type, "solve", two_lines=two_lines),
            py_sol, samples, hiddens
        ))

    add_str_prob("valid-anagram", "Valid Anagram", "easy",
        "Given two strings on separate lines, print `true` if the second is an anagram of the first, else `false`.",
        "1 <= s.length, t.length <= 5 * 10^4",
        "from collections import Counter\ndef solve(lines):\n    return str(Counter(lines[0]) == Counter(lines[1])).lower()",
        [("anagram\nnagaram", "true"), ("rat\ncar", "false")],
        [("listen\nsilent", "true"), ("a\nab", "false"), ("aa\naa", "true"), ("ab\nba", "true")],
        ret_type="boolean", two_lines=True)

    add_str_prob("reverse-words", "Reverse Words in a String", "medium",
        "Given a string, reverse the order of words separated by whitespace and join with a single space.",
        "1 <= s.length <= 10^4",
        "def solve(lines):\n    return ' '.join(reversed(lines[0].split()))",
        [("the sky is blue", "blue is sky the"), ("  hello world  ", "world hello")],
        [("a good   example", "example good a"), ("single", "single"), ("one two", "two one"), ("  a  b  c  ", "c b a")])

    add_str_prob("longest-substr-no-repeat", "Longest Substring Without Repeating Characters", "medium",
        "Given a string `s`, print the length of the longest substring without repeating characters.",
        "0 <= s.length <= 5 * 10^4",
        "def solve(lines):\n    s = lines[0] if lines else ''\n    last = {}; l = best = 0\n    for r, ch in enumerate(s):\n        if ch in last and last[ch] >= l: l = last[ch] + 1\n        last[ch] = r; best = max(best, r - l + 1)\n    return best",
        [("abcabcbb", "3"), ("bbbbb", "1")],
        [("pwwkew", "3"), ("abcdef", "6"), ("dvdf", "3"), ("a", "1")],
        ret_type="int")

    add_str_prob("valid-parentheses", "Valid Parentheses", "easy",
        "Given a string containing `()[]{}`, determine if the brackets are closed in the correct order (`true` or `false`).",
        "1 <= s.length <= 10^4",
        "def solve(lines):\n    s = lines[0]; st = []; mp = {')':'(', ']':'[', '}':'{'}\n    for ch in s:\n        if ch in mp:\n            if not st or st.pop() != mp[ch]: return 'false'\n        else: st.append(ch)\n    return str(not st).lower()",
        [("()[]{}", "true"), ("(]", "false")],
        [("([{}])", "true"), ("(((", "false"), ("}", "false"), ("({[]})()", "true")],
        ret_type="boolean")

    add_str_prob("first-unique-char", "First Unique Character in a String", "easy",
        "Given a string `s`, print the 0-based index of the first non-repeating character, or `-1` if none exists.",
        "1 <= s.length <= 10^5",
        "from collections import Counter\ndef solve(lines):\n    s = lines[0]; c = Counter(s)\n    for i, ch in enumerate(s):\n        if c[ch] == 1: return i\n    return -1",
        [("leetcode", "0"), ("loveleetcode", "2")],
        [("aabb", "-1"), ("z", "0"), ("aabbc", "4"), ("abcabc", "-1")],
        ret_type="int")

    JAVA_LCP = """import java.io.*;

public class Solution {
    public static String longestCommonPrefix(String[] strs) {
        // Return "NONE" if there is no common prefix
        return "NONE";
    }

    public static void main(String[] args) throws Exception {
        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
        int n = Integer.parseInt(br.readLine().trim());
        String[] strs = new String[n];
        for (int i = 0; i < n; i++) strs[i] = br.readLine();
        System.out.println(longestCommonPrefix(strs));
    }
}"""
    CPP_LCP = f"""{CPP_HEADERS}

string longestCommonPrefix(const vector<string>& strs) {{
    // Return "NONE" if there is no common prefix
    return "NONE";
}}

int main() {{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    string dummy; getline(cin, dummy);
    vector<string> strs(n);
    for (int i = 0; i < n; ++i) getline(cin, strs[i]);
    cout << longestCommonPrefix(strs) << "\\n";
    return 0;
}}"""
    C_LCP = f"""{C_HEADERS}

void longest_common_prefix(char** strs, int n) {{
    // Print longest common prefix or "NONE"
}}

int main(void) {{
    int n;
    if (scanf("%d\\n", &n) != 1) return 0;
    char** strs = (char**)malloc((size_t)(n > 0 ? n : 1) * sizeof(char*));
    for (int i = 0; i < n; ++i) {{
        strs[i] = (char*)malloc(1024);
        if (!fgets(strs[i], 1024, stdin)) strs[i][0] = '\\0';
        size_t l = strlen(strs[i]);
        while (l && (strs[i][l-1] == '\\n' || strs[i][l-1] == '\\r')) strs[i][--l] = '\\0';
    }}
    longest_common_prefix(strs, n);
    for (int i = 0; i < n; ++i) free(strs[i]);
    free(strs);
    return 0;
}}"""
    p.append(make_problem("longest-common-prefix", "Longest Common Prefix", "coding_strings", "easy",
        "Line 1 has `n`, followed by `n` strings. Print their longest common prefix, or `NONE` if empty.",
        "1 <= n <= 200",
        "import sys\n\ndef longest_common_prefix(strs: list[str]) -> str:\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    lines = sys.stdin.read().splitlines()\n    n = int(lines[0])\n    print(longest_common_prefix(lines[1:1+n]))",
        JAVA_LCP, CPP_LCP, C_LCP,
        "import sys\ndef solve(lines):\n    strs = lines[1:1+int(lines[0])]\n    pref = strs[0]\n    for s in strs[1:]:\n        while not s.startswith(pref): pref = pref[:-1]\n    return pref if pref else 'NONE'\nif __name__ == '__main__':\n    print(solve(sys.stdin.read().splitlines()))",
        [("3\nflower\nflow\nflight", "fl"), ("3\ndog\nracecar\ncar", "NONE")],
        [("2\ninterview\ninternet", "inter"), ("1\nalone", "alone"), ("3\nabc\nabc\nabc", "abc"), ("2\na\nb", "NONE")]
    ))

    add_str_prob("string-compression", "Run-Length String Compression", "medium",
        "Compress consecutive identical characters as `<char><count>` (omit count if 1). Example: `aabcccccaaa` -> `a2bc5a3`.",
        "1 <= s.length <= 10^4",
        "def solve(lines):\n    s = lines[0]; res = []; i = 0\n    while i < len(s):\n        j = i\n        while j < len(s) and s[j] == s[i]: j += 1\n        res.append(s[i] + (str(j-i) if j-i > 1 else ''))\n        i = j\n    return ''.join(res)",
        [("aabcccccaaa", "a2bc5a3"), ("abc", "abc")],
        [("zzzzz", "z5"), ("aaabbb", "a3b3"), ("x", "x"), ("aabbcca", "a2b2c2a")])

    add_str_prob("is-subsequence", "Is Subsequence", "easy",
        "Given strings `s` and `t` on two lines, print `true` if `s` is a subsequence of `t`, else `false`.",
        "0 <= s.length <= 100, 0 <= t.length <= 10^4",
        "def solve(lines):\n    s, t = lines[0], lines[1]; i = 0\n    for ch in t:\n        if i < len(s) and s[i] == ch: i += 1\n    return str(i == len(s)).lower()",
        [("abc\nahbgdc", "true"), ("axc\nahbgdc", "false")],
        [("ace\nabcdef", "true"), ("aec\nabcdef", "false"), ("a\na", "true"), ("xyz\nxy", "false")],
        ret_type="boolean", two_lines=True)

    add_str_prob("longest-palindromic-substr", "Longest Palindromic Substring Length", "medium",
        "Given a string `s`, print the length of the longest palindromic substring in `s`.",
        "1 <= s.length <= 1000",
        "def solve(lines):\n    s = lines[0]; best = 1\n    for i in range(len(s)):\n        for a, b in ((i, i), (i, i+1)):\n            while a >= 0 and b < len(s) and s[a] == s[b]:\n                best = max(best, b - a + 1); a -= 1; b += 1\n    return best",
        [("babad", "3"), ("cbbd", "2")],
        [("racecar", "7"), ("a", "1"), ("abacaba", "7"), ("abcd", "1")],
        ret_type="int")

    add_str_prob("roman-to-integer", "Roman Numeral to Integer", "easy",
        "Given a valid Roman numeral string `s`, convert it to an integer.",
        "1 <= s.length <= 15",
        "def solve(lines):\n    val = {'I':1,'V':5,'X':10,'L':50,'C':100,'D':500,'M':1000}\n    s = lines[0]; tot = 0\n    for i, ch in enumerate(s):\n        if i + 1 < len(s) and val[ch] < val[s[i+1]]: tot -= val[ch]\n        else: tot += val[ch]\n    return tot",
        [("MCMXCIV", "1994"), ("LVIII", "58")],
        [("IX", "9"), ("XLII", "42"), ("III", "3"), ("CDXLIV", "444")],
        ret_type="int")

    add_str_prob("min-window-anagram-count", "Count Anagram Occurrences", "medium",
        "Given text `txt` and pattern `pat` on two lines, count how many substrings of `txt` are anagrams of `pat`.",
        "1 <= pat.length <= txt.length <= 10^5",
        "from collections import Counter\ndef solve(lines):\n    txt, pat = lines[0], lines[1]; k = len(pat)\n    if k > len(txt): return 0\n    pc = Counter(pat); wc = Counter(txt[:k]); ans = 1 if wc == pc else 0\n    for i in range(k, len(txt)):\n        wc[txt[i]] += 1; wc[txt[i-k]] -= 1\n        if wc[txt[i-k]] == 0: del wc[txt[i-k]]\n        if wc == pc: ans += 1\n    return ans",
        [("forxxorfxdofr\nfor", "3"), ("aabaabaa\naaba", "4")],
        [("cbaebabacd\nabc", "2"), ("abcdef\nghi", "0"), ("ab\nabc", "0"), ("aaaa\naa", "3")],
        ret_type="int", two_lines=True)

    add_str_prob("isomorphic-strings", "Isomorphic Strings", "easy",
        "Given two strings `s` and `t`, print `true` if characters in `s` can be mapped one-to-one to `t`.",
        "1 <= s.length <= 5 * 10^4",
        "def solve(lines):\n    s, t = lines[0], lines[1]\n    return str(len(s) == len(t) and len(set(zip(s, t))) == len(set(s)) == len(set(t))).lower()",
        [("egg\nadd", "true"), ("foo\nbar", "false")],
        [("paper\ntitle", "true"), ("badc\nbaba", "false"), ("a\nb", "true"), ("ab\naa", "false")],
        ret_type="boolean", two_lines=True)

    add_str_prob("check-rotation", "Check String Rotation", "easy",
        "Given two strings `s1` and `s2`, print `true` if `s2` is a rotation of `s1`, else `false`.",
        "1 <= s1.length <= 10^4",
        "def solve(lines):\n    a, b = lines[0], lines[1]\n    return str(len(a) == len(b) and b in (a + a)).lower()",
        [("waterbottle\nerbottlewat", "true"), ("hello\nlohelx", "false")],
        [("abcde\ncdeab", "true"), ("ab\nba", "true"), ("abc\nab", "false"), ("a\na", "true")],
        ret_type="boolean", two_lines=True)

    # --- 40..51: Recursion, Backtracking & DP ---
    def add_rec_prob(slug, title, diff, desc, const, py_start, java_start, cpp_start, c_start, py_sol, samples, hiddens):
        p.append(make_problem(slug, title, "coding_recursion", diff, desc, const, py_start, java_start, cpp_start, c_start, py_sol, samples, hiddens))

    add_rec_prob("climbing-stairs", "Climbing Stairs", "easy",
        "You are climbing a staircase with `n` steps. Each time you can climb 1 or 2 steps. Print the number of distinct ways to reach the top.",
        "1 <= n <= 45",
        "import sys\n\ndef climb_stairs(n: int) -> int:\n    # Recursive + memoization or bottom-up DP\n    pass\n\nif __name__ == '__main__':\n    print(climb_stairs(int(sys.stdin.read().strip())))",
        java_int_to_scalar("int", "climbStairs"),
        cpp_int_to_scalar("int", "climbStairs"),
        c_int_to_scalar("int", "climb_stairs"),
        "import sys\ndef climb(n):\n    a, b = 1, 1\n    for _ in range(n - 1): a, b = b, a + b\n    return b\nif __name__ == '__main__':\n    print(climb(int(sys.stdin.read().strip())))",
        [("2", "2"), ("3", "3")], [("5", "8"), ("10", "89"), ("1", "1"), ("6", "13")])

    add_rec_prob("fibonacci-n", "Nth Fibonacci Number", "easy",
        "Print the `n`-th Fibonacci number where F(0)=0, F(1)=1, F(n)=F(n-1)+F(n-2).",
        "0 <= n <= 45",
        "import sys\n\ndef fib(n: int) -> int:\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    print(fib(int(sys.stdin.read().strip())))",
        java_int_to_scalar("int", "fib"),
        cpp_int_to_scalar("int", "fib"),
        c_int_to_scalar("int", "fib"),
        "import sys\ndef fib(n):\n    a, b = 0, 1\n    for _ in range(n): a, b = b, a + b\n    return a\nif __name__ == '__main__':\n    print(fib(int(sys.stdin.read().strip())))",
        [("4", "3"), ("0", "0")], [("7", "13"), ("12", "144"), ("1", "1"), ("15", "610")])

    add_rec_prob("house-robber", "House Robber", "medium",
        "Given `n` and non-negative money values in adjacent houses, print the maximum amount you can rob without robbing two adjacent houses.",
        "1 <= n <= 100",
        "import sys\n\ndef rob(nums: list[int]) -> int:\n    # Write your DP solution here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    print(rob(d[1:1+d[0]]))",
        java_arr_to_scalar("int", "rob"),
        cpp_arr_to_scalar("int", "rob"),
        c_arr_to_scalar("int", "rob"),
        "import sys\ndef rob(nums):\n    p2 = p1 = 0\n    for x in nums: p2, p1 = p1, max(p1, p2 + x)\n    return p1\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    print(rob(d[1:1+d[0]]))",
        [("4\n1 2 3 1", "4"), ("5\n2 7 9 3 1", "12")], [("4\n2 1 1 2", "4"), ("1\n5", "5"), ("2\n10 20", "20"), ("5\n0 0 0 0 0", "0")])

    add_rec_prob("coin-change-min", "Coin Change (Minimum Coins)", "medium",
        "Given `n` coin denominations and an `amount`, print the fewest coins needed to make up `amount`, or `-1` if impossible.",
        "1 <= n <= 12, 0 <= amount <= 10^4",
        "import sys\n\ndef coin_change(coins: list[int], amount: int) -> int:\n    # Write your DP / BFS solution here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; print(coin_change(d[1:n+1], d[n+1]))",
        java_arr_k_to_scalar("int", "coinChange", "amount"),
        cpp_arr_k_to_scalar("int", "coinChange", "amount"),
        c_arr_k_to_scalar("int", "coin_change", "amount"),
        "import sys\ndef coin_change(coins, amount):\n    dp = [amount + 1] * (amount + 1); dp[0] = 0\n    for a in range(1, amount + 1):\n        for c in coins:\n            if c <= a: dp[a] = min(dp[a], dp[a - c] + 1)\n    return dp[amount] if dp[amount] <= amount else -1\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; print(coin_change(d[1:n+1], d[n+1]))",
        [("3\n1 2 5\n11", "3"), ("1\n2\n3", "-1")], [("1\n1\n0", "0"), ("3\n1 3 4\n6", "2"), ("2\n5 10\n3", "-1"), ("3\n2 5 10\n27", "4")])

    JAVA_GEN_PARENS = """import java.util.*;

public class Solution {
    public static List<String> generateParenthesis(int n) {
        // Backtrack to build all valid combinations in lexicographical order
        return new ArrayList<>();
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        for (String s : generateParenthesis(sc.nextInt())) System.out.println(s);
    }
}"""
    CPP_GEN_PARENS = f"""{CPP_HEADERS}

vector<string> generateParenthesis(int n) {{
    // Backtrack to build all valid combinations in lexicographical order
    return {{}};
}}

int main() {{
    int n;
    if (!(cin >> n)) return 0;
    for (const auto& s : generateParenthesis(n)) cout << s << "\\n";
    return 0;
}}"""
    C_GEN_PARENS = f"""{C_HEADERS}

void generate_parenthesis(int n) {{
    // Backtrack and print each valid combination on a new line
}}

int main(void) {{
    int n;
    if (scanf("%d", &n) != 1) return 0;
    generate_parenthesis(n);
    return 0;
}}"""
    add_rec_prob("generate-parentheses-count", "Generate Well-Formed Parentheses", "medium",
        "Given `n` pairs of parentheses, print all valid combinations in lexicographical order, one per line.",
        "1 <= n <= 4",
        "import sys\n\ndef gen_parens(n: int) -> list[str]:\n    # Write backtracking logic here\n    pass\n\nif __name__ == '__main__':\n    for s in gen_parens(int(sys.stdin.read().strip())): print(s)",
        JAVA_GEN_PARENS, CPP_GEN_PARENS, C_GEN_PARENS,
        "import sys\ndef gen_parens(n):\n    res = []\n    def bt(s, o, c):\n        if len(s) == 2 * n: res.append(s); return\n        if o < n: bt(s + '(', o + 1, c)\n        if c < o: bt(s + ')', o, c + 1)\n    bt('', 0, 0)\n    return res\nif __name__ == '__main__':\n    print('\\n'.join(gen_parens(int(sys.stdin.read().strip()))))",
        [("2", "(())\n()()"), ("1", "()")],
        [("3", "((()))\n(()())\n(())()\n()(())\n()()()"), ("1", "()"), ("2", "(())\n()()"), ("4", "(((())))\n((()()))\n((())())\n((()))()\n(()(()))\n(()()())\n(()())()\n(())(())\n(())()()\n()((()))\n()(()())\n()(())()\n()()(())\n()()()()")])

    add_rec_prob("subset-sum-exists", "Subset Sum Exists", "medium",
        "Given `n` positive integers and `target`, print `true` if a subset sums to `target`, else `false`.",
        "1 <= n <= 100, 1 <= target <= 10^4",
        "import sys\n\ndef subset_sum(nums: list[int], target: int) -> bool:\n    # Write your solution here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; print(str(subset_sum(d[1:n+1], d[n+1])).lower())",
        java_arr_k_to_scalar("boolean", "subsetSum", "target"),
        cpp_arr_k_to_scalar("boolean", "subsetSum", "target"),
        c_arr_k_to_scalar("boolean", "subset_sum", "target"),
        "import sys\ndef subset_sum(nums, target):\n    dp = {0}\n    for x in nums: dp |= {s + x for s in dp if s + x <= target}\n    return target in dp\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    n = d[0]; print(str(subset_sum(d[1:n+1], d[n+1])).lower())",
        [("6\n3 34 4 12 5 2\n9", "true"), ("6\n3 34 4 12 5 2\n30", "false")],
        [("4\n1 5 11 5\n11", "true"), ("3\n2 4 6\n5", "false"), ("1\n7\n7", "true"), ("3\n1 2 3\n7", "false")])

    add_rec_prob("unique-paths-grid", "Unique Paths in M x N Grid", "medium",
        "A robot starts at top-left of an `m x n` grid and can only move down or right. Print the number of unique paths to bottom-right.",
        "1 <= m, n <= 20",
        "import sys\n\ndef unique_paths(m: int, n: int) -> int:\n    # Write DP or combinatorial solution here\n    pass\n\nif __name__ == '__main__':\n    m, n = map(int, sys.stdin.read().split())\n    print(unique_paths(m, n))",
        java_int_to_scalar("int", "uniquePaths", two_ints=True),
        cpp_int_to_scalar("long", "uniquePaths", two_ints=True),
        c_int_to_scalar("long", "unique_paths", two_ints=True),
        "import sys, math\nif __name__ == '__main__':\n    m, n = map(int, sys.stdin.read().split())\n    print(math.comb(m + n - 2, m - 1))",
        [("3 7", "28"), ("3 2", "3")], [("1 5", "1"), ("4 4", "20"), ("1 1", "1"), ("5 5", "70")])

    add_rec_prob("power-x-n", "Fast Exponentiation (x^n mod 10^9+7)", "medium",
        "Given integers `x` and `n`, compute `(x^n) mod 1000000007` in O(log n) time.",
        "0 <= x <= 10^9, 0 <= n <= 10^9",
        "import sys\n\ndef mod_pow(x: int, n: int) -> int:\n    # Implement binary exponentiation\n    pass\n\nif __name__ == '__main__':\n    x, n = map(int, sys.stdin.read().split())\n    print(mod_pow(x, n))",
        java_int_to_scalar("long", "modPow", two_ints=True),
        cpp_int_to_scalar("long", "modPow", two_ints=True),
        c_int_to_scalar("long", "mod_pow", two_ints=True),
        "import sys\nif __name__ == '__main__':\n    x, n = map(int, sys.stdin.read().split())\n    print(pow(x, n, 1000000007))",
        [("2 10", "1024"), ("3 0", "1")], [("2 30", "73741817"), ("5 3", "125"), ("0 5", "0"), ("1 1000000000", "1")])

    add_rec_prob("longest-increasing-subseq", "Longest Increasing Subsequence Length", "medium",
        "Given `n` and an integer array, print the length of the longest strictly increasing subsequence.",
        "1 <= n <= 2500",
        "import sys\n\ndef length_of_lis(nums: list[int]) -> int:\n    # Write O(N^2) DP or O(N log N) patience sorting\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    print(length_of_lis(d[1:1+d[0]]))",
        java_arr_to_scalar("int", "lengthOfLIS"),
        cpp_arr_to_scalar("int", "lengthOfLIS"),
        c_arr_to_scalar("int", "length_of_lis"),
        "import sys, bisect\ndef lis(nums):\n    tails = []\n    for x in nums:\n        i = bisect.bisect_left(tails, x)\n        if i == len(tails): tails.append(x)\n        else: tails[i] = x\n    return len(tails)\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    print(lis(d[1:1+d[0]]))",
        [("8\n10 9 2 5 3 7 101 18", "4"), ("6\n0 1 0 3 2 3", "4")], [("5\n7 7 7 7 7", "1"), ("4\n1 2 3 4", "4"), ("4\n4 3 2 1", "1"), ("1\n9", "1")])

    JAVA_KNAP = """import java.util.*;

public class Solution {
    public static int knapsack(int W, int[] wt, int[] val) {
        // Write 0/1 knapsack DP here
        return 0;
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int W = sc.nextInt(), n = sc.nextInt();
        int[] wt = new int[n], val = new int[n];
        for (int i = 0; i < n; i++) wt[i] = sc.nextInt();
        for (int i = 0; i < n; i++) val[i] = sc.nextInt();
        System.out.println(knapsack(W, wt, val));
    }
}"""
    CPP_KNAP = f"""{CPP_HEADERS}

int knapsack(int W, const vector<int>& wt, const vector<int>& val) {{
    // Write 0/1 knapsack DP here
    return 0;
}}

int main() {{
    int W, n;
    if (!(cin >> W >> n)) return 0;
    vector<int> wt(n), val(n);
    for (int i = 0; i < n; ++i) cin >> wt[i];
    for (int i = 0; i < n; ++i) cin >> val[i];
    cout << knapsack(W, wt, val) << "\\n";
    return 0;
}}"""
    C_KNAP = f"""{C_HEADERS}

int knapsack(int W, int n, const int* wt, const int* val) {{
    // Write 0/1 knapsack DP here
    return 0;
}}

int main(void) {{
    int W, n;
    if (scanf("%d %d", &W, &n) != 2) return 0;
    int* wt = (int*)malloc((size_t)n * sizeof(int));
    int* val = (int*)malloc((size_t)n * sizeof(int));
    for (int i = 0; i < n; ++i) scanf("%d", &wt[i]);
    for (int i = 0; i < n; ++i) scanf("%d", &val[i]);
    printf("%d\\n", knapsack(W, n, wt, val));
    free(wt); free(val);
    return 0;
}}"""
    add_rec_prob("knapsack-01", "0/1 Knapsack Maximum Value", "medium",
        "Given capacity `W`, `n` items, `n` weights, and `n` values, print the maximum total value fitting within `W`.",
        "1 <= n <= 100, 1 <= W <= 1000",
        "import sys\n\ndef knapsack(W: int, wt: list[int], val: list[int]) -> int:\n    # Write your DP logic here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    W, n = d[0], d[1]; print(knapsack(W, d[2:2+n], d[2+n:2+2*n]))",
        JAVA_KNAP, CPP_KNAP, C_KNAP,
        "import sys\ndef knap(W, wt, val):\n    dp = [0] * (W + 1)\n    for w, v in zip(wt, val):\n        for c in range(W, w - 1, -1): dp[c] = max(dp[c], dp[c - w] + v)\n    return dp[W]\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    W, n = d[0], d[1]; print(knap(W, d[2:2+n], d[2+n:2+2*n]))",
        [("50 3\n10 20 30\n60 100 120", "220"), ("4 3\n4 5 1\n1 2 3", "3")], [("7 4\n1 3 4 5\n1 4 5 7", "9"), ("10 2\n5 6\n10 20", "20"), ("2 2\n5 6\n10 20", "0"), ("5 1\n5\n42", "42")])

    add_rec_prob("tower-of-hanoi-moves", "Tower of Hanoi Minimum Moves", "easy",
        "Print the minimum number of moves required to solve Tower of Hanoi with `n` disks.",
        "1 <= n <= 30",
        "import sys\n\ndef hanoi_moves(n: int) -> int:\n    # Recursive formula: T(n) = 2*T(n-1) + 1\n    pass\n\nif __name__ == '__main__':\n    print(hanoi_moves(int(sys.stdin.read().strip())))",
        java_int_to_scalar("long", "hanoiMoves"),
        cpp_int_to_scalar("long", "hanoiMoves"),
        c_int_to_scalar("long", "hanoi_moves"),
        "import sys\nif __name__ == '__main__':\n    n = int(sys.stdin.read().strip())\n    print((1 << n) - 1)",
        [("3", "7"), ("1", "1")], [("4", "15"), ("5", "31"), ("2", "3"), ("10", "1023")])

    add_rec_prob("edit-distance", "Edit Distance (Levenshtein)", "hard",
        "Given two words on separate lines, print the minimum number of operations (insert, delete, replace) to convert word1 to word2.",
        "0 <= len(word1), len(word2) <= 500",
        "import sys\n\ndef min_distance(a: str, b: str) -> int:\n    # Write your DP solution here\n    pass\n\nif __name__ == '__main__':\n    lines = sys.stdin.read().splitlines()\n    print(min_distance(lines[0], lines[1]))",
        java_str_to_scalar("int", "minDistance", two_lines=True),
        cpp_str_to_scalar("int", "minDistance", two_lines=True),
        c_str_to_scalar("int", "min_distance", two_lines=True),
        "import sys\ndef min_dist(a, b):\n    m, n = len(a), len(b)\n    dp = list(range(n + 1))\n    for i in range(1, m + 1):\n        ndp = [i] + [0] * n\n        for j in range(1, n + 1):\n            if a[i-1] == b[j-1]: ndp[j] = dp[j-1]\n            else: ndp[j] = 1 + min(dp[j], ndp[j-1], dp[j-1])\n        dp = ndp\n    return dp[n]\nif __name__ == '__main__':\n    lines = sys.stdin.read().splitlines()\n    print(min_dist(lines[0], lines[1]))",
        [("horse\nros", "3"), ("intention\nexecution", "5")], [("abc\nabc", "0"), ("kitten\nsitting", "3"), ("a\nb", "1"), ("ab\nba", "2")])

    # --- 52..60: Trees & Graphs ---
    TREE_PARSER = """class TreeNode:
    def __init__(self, v): self.val = v; self.left = None; self.right = None

def build_tree(tokens):
    if not tokens or tokens[0] == 'null': return None
    root = TreeNode(int(tokens[0]))
    q = [root]; i = 1
    while q and i < len(tokens):
        cur = q.pop(0)
        if i < len(tokens) and tokens[i] != 'null':
            cur.left = TreeNode(int(tokens[i])); q.append(cur.left)
        i += 1
        if i < len(tokens) and tokens[i] != 'null':
            cur.right = TreeNode(int(tokens[i])); q.append(cur.right)
        i += 1
    return root
"""
    def add_tree_prob(slug, title, diff, desc, const, fn_code, samples, hiddens, ret_type="int"):
        py_start = f"import sys\n{TREE_PARSER}\ndef solve(root: TreeNode | None):\n    # Write your tree algorithm here\n    pass\n\nif __name__ == '__main__':\n    toks = sys.stdin.read().split()[1:]\n    print(solve(build_tree(toks)))"
        py_sol = f"import sys\n{TREE_PARSER}\n{fn_code}\nif __name__ == '__main__':\n    toks = sys.stdin.read().split()[1:]\n    print(solve(build_tree(toks)))"
        p.append(make_problem(
            slug, title, "coding_trees", diff, desc, const,
            py_start,
            java_tree_boilerplate(ret_type),
            cpp_tree_boilerplate(ret_type),
            c_tree_boilerplate(ret_type),
            py_sol, samples, hiddens
        ))

    add_tree_prob("tree-max-depth", "Maximum Depth of Binary Tree", "easy",
        "Given `n` followed by `n` level-order tokens (`null` for missing nodes), print the maximum depth of the binary tree.",
        "0 <= n <= 10^4",
        "def solve(root):\n    if not root: return 0\n    return 1 + max(solve(root.left), solve(root.right))",
        [("7\n3 9 20 null null 15 7", "3"), ("3\n1 null 2", "2")],
        [("1\n10", "1"), ("0\n", "0"), ("7\n1 2 3 4 5 6 7", "3"), ("4\n1 2 null 3", "3")])

    add_tree_prob("tree-inorder", "Binary Tree Inorder Traversal", "easy",
        "Given `n` level-order tree tokens, print the inorder traversal (left, root, right) space-separated.",
        "1 <= n <= 100",
        "def solve(root):\n    res = []\n    def dfs(u):\n        if u: dfs(u.left); res.append(str(u.val)); dfs(u.right)\n    dfs(root)\n    return ' '.join(res)",
        [("4\n1 null 2 3", "1 3 2"), ("7\n4 2 6 1 3 5 7", "1 2 3 4 5 6 7")],
        [("1\n1", "1"), ("3\n2 1 3", "1 2 3"), ("3\n1 2 null", "2 1"), ("3\n1 null 2", "1 2")],
        ret_type="String")

    add_tree_prob("tree-level-order-sum", "Level Order Maximum Level Sum", "medium",
        "Print the 1-based level number that has the maximum sum of node values (smallest level on ties).",
        "1 <= n <= 10^4",
        "from collections import deque\ndef solve(root):\n    q = deque([root]); lvl = best_lvl = 1; best = float('-inf')\n    while q:\n        s = 0\n        for _ in range(len(q)):\n            u = q.popleft(); s += u.val\n            if u.left: q.append(u.left)\n            if u.right: q.append(u.right)\n        if s > best: best, best_lvl = s, lvl\n        lvl += 1\n    return best_lvl",
        [("5\n1 7 0 7 -8", "2"), ("3\n10 2 3", "1")],
        [("7\n1 2 3 4 5 6 7", "3"), ("1\n-5", "1"), ("3\n5 2 3", "1"), ("3\n-10 -2 -3", "2")])

    add_tree_prob("tree-validate-bst", "Validate Binary Search Tree", "medium",
        "Given level-order tree tokens, print `true` if it is a valid Binary Search Tree (BST), else `false`.",
        "1 <= n <= 10^4",
        "def solve(root):\n    def ok(u, lo, hi):\n        if not u: return True\n        if not (lo < u.val < hi): return False\n        return ok(u.left, lo, u.val) and ok(u.right, u.val, hi)\n    return str(ok(root, float('-inf'), float('inf'))).lower()",
        [("3\n2 1 3", "true"), ("7\n5 1 4 null null 3 6", "false")],
        [("1\n1", "true"), ("3\n2 2 2", "false"), ("7\n4 2 6 1 3 5 7", "true"), ("5\n10 5 15 null null", "true")],
        ret_type="boolean")

    add_tree_prob("tree-invert", "Invert Binary Tree (Preorder Output)", "easy",
        "Invert a binary tree (mirror left and right children) and print its preorder traversal.",
        "1 <= n <= 100",
        "def solve(root):\n    res = []\n    def inv(u):\n        if not u: return\n        u.left, u.right = u.right, u.left\n        res.append(str(u.val)); inv(u.left); inv(u.right)\n    inv(root)\n    return ' '.join(res)",
        [("7\n4 2 7 1 3 6 9", "4 7 9 6 2 3 1"), ("3\n2 1 3", "2 3 1")],
        [("1\n5", "5"), ("3\n1 2 null", "1 2"), ("3\n1 null 2", "1 2"), ("5\n1 2 3 4 5", "1 3 2 5 4")],
        ret_type="String")

    add_tree_prob("tree-diameter", "Diameter of Binary Tree", "medium",
        "Print the length (number of edges) of the longest path between any two nodes in the tree.",
        "1 <= n <= 10^4",
        "def solve(root):\n    ans = [0]\n    def h(u):\n        if not u: return 0\n        l, r = h(u.left), h(u.right)\n        ans[0] = max(ans[0], l + r)\n        return 1 + max(l, r)\n    h(root)\n    return ans[0]",
        [("5\n1 2 3 4 5", "3"), ("2\n1 2", "1")],
        [("1\n1", "0"), ("7\n1 2 3 4 null null 5", "4"), ("3\n1 2 3", "2"), ("4\n1 2 null 3", "2")])

    add_raw_prob("graph-connected-components", "Number of Connected Components in Graph", "coding_trees", "medium",
        "Given `V` vertices (0 to V-1), `E` edges, and `E` pairs `u v`, print the number of connected components.",
        "1 <= V <= 10^4, 0 <= E <= 10^4",
        "import sys\n\ndef count_components(v: int, edges: list[tuple[int, int]]) -> int:\n    # Write DFS / BFS / Union-Find logic here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    v, e = d[0], d[1]; edges = [(d[2+2*i], d[3+2*i]) for i in range(e)]\n    print(count_components(v, edges))",
        java_graph_boilerplate(False, "int", "countComponents"),
        cpp_graph_boilerplate(False, "int", "countComponents"),
        c_graph_boilerplate(False, "int", "count_components"),
        "import sys\ndef count_comp(v, edges):\n    adj = [[] for _ in range(v)]\n    for a, b in edges: adj[a].append(b); adj[b].append(a)\n    vis = [False] * v; cnt = 0\n    for i in range(v):\n        if not vis[i]:\n            cnt += 1; st = [i]; vis[i] = True\n            while st:\n                u = st.pop()\n                for w in adj[u]:\n                    if not vis[w]: vis[w] = True; st.append(w)\n    return cnt\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    v, e = d[0], d[1]; edges = [(d[2+2*i], d[3+2*i]) for i in range(e)]\n    print(count_comp(v, edges))",
        [("5 3\n0 1\n1 2\n3 4", "2"), ("4 0", "4")],
        [("4 3\n0 1\n1 2\n2 3", "1"), ("3 2\n0 1\n0 2", "1"), ("1 0", "1"), ("6 2\n0 1\n2 3", "4")])

    add_raw_prob("graph-bfs-shortest-path", "Shortest Path in Unweighted Graph", "coding_trees", "medium",
        "Given `V` vertices, `E` edges, `E` undirected edge pairs, `src`, and `dst`, print the shortest edge distance from `src` to `dst`, or `-1` if unreachable.",
        "1 <= V <= 10^4",
        "import sys\n\ndef shortest_path(v: int, edges: list[tuple[int, int]], src: int, dst: int) -> int:\n    # Write BFS shortest path logic here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    v, e = d[0], d[1]; edges = [(d[2+2*i], d[3+2*i]) for i in range(e)]\n    print(shortest_path(v, edges, d[2+2*e], d[3+2*e]))",
        java_graph_boilerplate(True, "int", "shortestPath"),
        cpp_graph_boilerplate(True, "int", "shortestPath"),
        c_graph_boilerplate(True, "int", "shortest_path"),
        "import sys\nfrom collections import deque\ndef shortest(v, edges, src, dst):\n    adj = [[] for _ in range(v)]\n    for a, b in edges: adj[a].append(b); adj[b].append(a)\n    dist = [-1] * v; dist[src] = 0; q = deque([src])\n    while q:\n        u = q.popleft()\n        for w in adj[u]:\n            if dist[w] == -1: dist[w] = dist[u] + 1; q.append(w)\n    return dist[dst]\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    v, e = d[0], d[1]; edges = [(d[2+2*i], d[3+2*i]) for i in range(e)]\n    print(shortest(v, edges, d[2+2*e], d[3+2*e]))",
        [("4 4\n0 1\n0 2\n1 3\n2 3\n0 3", "2"), ("4 2\n0 1\n2 3\n0 3", "-1")],
        [("3 2\n0 1\n1 2\n0 0", "0"), ("5 4\n0 1\n1 2\n2 3\n3 4\n0 4", "4"), ("2 1\n0 1\n0 1", "1"), ("3 0\n0 2", "-1")])

    add_raw_prob("graph-cycle-directed", "Detect Cycle in Directed Graph", "coding_trees", "medium",
        "Given `V` vertices, `E` directed edges, and `E` pairs `u v` (u -> v), print `true` if a cycle exists, else `false`.",
        "1 <= V <= 10^4",
        "import sys\n\ndef has_cycle(v: int, edges: list[tuple[int, int]]) -> bool:\n    # Write Kahn's BFS topological sort or 3-color DFS here\n    pass\n\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    v, e = d[0], d[1]; edges = [(d[2+2*i], d[3+2*i]) for i in range(e)]\n    print(str(has_cycle(v, edges)).lower())",
        java_graph_boilerplate(False, "boolean", "hasCycle"),
        cpp_graph_boilerplate(False, "boolean", "hasCycle"),
        c_graph_boilerplate(False, "boolean", "has_cycle"),
        "import sys\nfrom collections import deque\ndef has_cycle(v, edges):\n    adj = [[] for _ in range(v)]; ind = [0] * v\n    for a, b in edges: adj[a].append(b); ind[b] += 1\n    q = deque([i for i in range(v) if ind[i] == 0]); seen = 0\n    while q:\n        u = q.popleft(); seen += 1\n        for w in adj[u]:\n            ind[w] -= 1\n            if ind[w] == 0: q.append(w)\n    return seen != v\nif __name__ == '__main__':\n    d = list(map(int, sys.stdin.read().split()))\n    v, e = d[0], d[1]; edges = [(d[2+2*i], d[3+2*i]) for i in range(e)]\n    print(str(has_cycle(v, edges)).lower())",
        [("3 3\n0 1\n1 2\n2 0", "true"), ("3 2\n0 1\n1 2", "false")],
        [("2 2\n0 1\n1 0", "true"), ("4 3\n0 1\n0 2\n1 3", "false"), ("1 1\n0 0", "true"), ("3 0", "false")])

    assert len(p) == 60, f"Expected 60 coding problems, got {len(p)}"
    return p


def main():
    out_dir = Path(__file__).resolve().parent.parent / "seed_data"
    out_dir.mkdir(parents=True, exist_ok=True)
    probs = build_all_60()
    out_path = out_dir / "coding_60.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(probs, f, indent=2, ensure_ascii=False)
    print(f"Verified & generated {len(probs)} coding problems (Python, Java, C++, C) and {sum(len(x['tests']) for x in probs)} tests -> {out_path}")

if __name__ == "__main__":
    main()
