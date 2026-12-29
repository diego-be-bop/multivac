CATEGORY = "algo"
ENTRY = "count_paths"
PROMPT = """Implement `count_paths(grid: list[str]) -> int`.

`grid` is a non-empty rectangle of strings made of '.' (free) and '#' (wall).
Count the paths from the top-left cell to the bottom-right cell that move only right or
down and never enter a wall. Return the count modulo 1_000_000_007.
If the start or the end cell is a wall, return 0.

Example: count_paths(["..", ".."]) -> 2
"""
REFERENCE = r'''
def count_paths(grid):
    MOD = 1_000_000_007
    cols = len(grid[0])
    dp = [0] * cols
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "#":
                dp[c] = 0
            elif r == 0 and c == 0:
                dp[c] = 1
            elif c > 0:
                dp[c] = (dp[c] + dp[c - 1]) % MOD
    return dp[-1] % MOD
'''


def check(f):
    import math
    assert f(["..", ".."]) == 2
    assert f(["...", "...", "..."]) == 6
    assert f([".#", ".."]) == 1
    assert f(["#."]) == 0
    assert f([".#"]) == 0
    assert f(["."]) == 1
    assert f(["..#", ".#.", "..."]) == 1
    assert f(["." * 5]) == 1
    assert f(["." * 20] * 20) == math.comb(38, 19) % 1_000_000_007
    big = ["." * 300] * 300
    assert f(big) == math.comb(598, 299) % 1_000_000_007


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((["..", ".."],), 2)]
