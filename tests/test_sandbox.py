"""Live integration test for OnlineCompiler.io sandbox across Python, Java, C++, and C."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from services.sandbox_service import evaluate_problem, execute_code

TWO_SUM_ID = "22222222-0000-0000-0000-000000000001"

PY_TWO_SUM = """import sys
def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return seen[target - x], i
        seen[x] = i

lines = sys.stdin.read().split()
n = int(lines[0])
nums = list(map(int, lines[1:n+1]))
target = int(lines[n+1])
a, b = two_sum(nums, target)
print(a, b)
"""

JAVA_TWO_SUM = """import java.util.*;
public class Solution {
    public static int[] twoSum(int[] nums, int target) {
        Map<Integer, Integer> map = new HashMap<>();
        for (int i = 0; i < nums.length; i++) {
            int need = target - nums[i];
            if (map.containsKey(need)) return new int[]{map.get(need), i};
            map.put(nums[i], i);
        }
        return new int[0];
    }
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        int n = sc.nextInt();
        int[] nums = new int[n];
        for (int i = 0; i < n; i++) nums[i] = sc.nextInt();
        int target = sc.nextInt();
        int[] r = twoSum(nums, target);
        System.out.println(r[0] + " " + r[1]);
    }
}
"""

CPP_TWO_SUM = """#include <iostream>
#include <vector>
#include <unordered_map>
using namespace std;

int main() {
    int n; cin >> n;
    vector<int> nums(n);
    for (int i = 0; i < n; ++i) cin >> nums[i];
    int target; cin >> target;
    unordered_map<int, int> seen;
    for (int i = 0; i < n; ++i) {
        if (seen.count(target - nums[i])) {
            cout << seen[target - nums[i]] << " " << i << "\\n";
            return 0;
        }
        seen[nums[i]] = i;
    }
    return 0;
}
"""

C_TWO_SUM = """#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 0;
    int* nums = (int*)malloc((size_t)n * sizeof(int));
    for (int i = 0; i < n; ++i) scanf("%d", &nums[i]);
    int target; scanf("%d", &target);
    for (int i = 0; i < n; ++i) {
        for (int j = i + 1; j < n; ++j) {
            if (nums[i] + nums[j] == target) {
                printf("%d %d\\n", i, j);
                free(nums);
                return 0;
            }
        }
    }
    free(nums);
    return 0;
}
"""

def run_tests():
    # 1. Full 6-test submit evaluation (Python 3.14) against Neon coding_tests
    res_py = evaluate_problem(TWO_SUM_ID, "python", PY_TWO_SUM, run_type="submit")
    print("Python submit:", res_py["status"], f"{res_py['tests_passed']}/{res_py['tests_total']}", f"max_ms={res_py['max_runtime_ms']}")
    assert res_py["status"] == "Accepted" and res_py["tests_passed"] == 6
    hidden_items = [r for r in res_py["results"] if r["kind"] == "hidden"]
    assert len(hidden_items) == 4
    assert all("input" not in r and "expected_output" not in r for r in hidden_items), "Hidden test leaked!"

    # 2. Sample evaluation (Java 25) against Neon sample tests
    res_java = evaluate_problem(TWO_SUM_ID, "java", JAVA_TWO_SUM, run_type="sample")
    print("Java sample:", res_java["status"], f"{res_java['tests_passed']}/{res_java['tests_total']}", f"max_ms={res_java['max_runtime_ms']}")
    assert res_java["status"] == "Accepted" and res_java["tests_passed"] == 2

    # 3. Direct C++20 and C17 sandbox runs
    sample_in = "4\n2 7 11 15\n9"
    res_cpp = execute_code("cpp", CPP_TWO_SUM, sample_in)
    print("C++20 exec:", res_cpp["status"], repr(res_cpp["stdout"].strip()), f"ms={res_cpp['runtime_ms']}")
    assert res_cpp["status"] == "Executed" and res_cpp["stdout"].strip() == "0 1"

    res_c = execute_code("c", C_TWO_SUM, sample_in)
    print("C17 exec:", res_c["status"], repr(res_c["stdout"].strip()), f"ms={res_c['runtime_ms']}")
    assert res_c["status"] == "Executed" and res_c["stdout"].strip() == "0 1"

    print("ALL 4 SANDBOX LANGUAGES PASSED!")

if __name__ == "__main__":
    run_tests()
