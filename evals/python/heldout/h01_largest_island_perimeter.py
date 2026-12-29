CATEGORY = "algo"
ENTRY = "largest_island_perimeter"
PROMPT = """Implement `largest_island_perimeter(grid: list[list[int]]) -> int`.

`grid` is a rectangle of 0 (water) and 1 (land). An island is a group of land cells
connected horizontally or vertically. Find the island with the largest area (number of
cells); if several islands share the largest area, pick the one with the largest
perimeter. Return its perimeter: the number of cell edges that touch water or the grid
border (edges facing an enclosed lake count too). Return 0 if there is no land.
Grids can be up to 500x500, so avoid recursion depth problems.

Example: largest_island_perimeter([[1, 1], [1, 1]]) -> 8
"""
REFERENCE = r'''
def largest_island_perimeter(grid):
    rows, cols = len(grid), len(grid[0]) if grid else 0
    seen = [[False] * cols for _ in range(rows)]
    best = (0, 0)
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != 1 or seen[r][c]:
                continue
            seen[r][c] = True
            stack = [(r, c)]
            area = per = 0
            while stack:
                y, x = stack.pop()
                area += 1
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == 1:
                        if not seen[ny][nx]:
                            seen[ny][nx] = True
                            stack.append((ny, nx))
                    else:
                        per += 1
            best = max(best, (area, per))
    return best[1]
'''


def check(f):
    assert f([[1]]) == 4
    assert f([[0]]) == 0
    assert f([[1, 1], [1, 1]]) == 8
    assert f([[1, 0, 1], [0, 0, 0], [1, 1, 0]]) == 6
    assert f([[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]]) == 8
    assert f([[1, 1, 1, 1, 0, 1, 1], [0, 0, 0, 0, 0, 1, 1]]) == 10
    assert f([[1, 1, 1], [1, 0, 1], [1, 1, 1]]) == 16
    assert f([[1, 0], [0, 1]]) == 4
    n = 500
    snake = [[1 if (r % 2 == 0 or (r % 4 == 1 and c == n - 1) or (r % 4 == 3 and c == 0)) else 0
              for c in range(n)] for r in range(n)]
    cells = sum(map(sum, snake))
    assert f(snake) == 2 * cells + 2


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([[1, 1], [1, 1]],), 8)]
