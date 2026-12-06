"""Number Of Islands

Độ phức tạp thời gian / bộ nhớ: brute force O((mn)²) / O(mn); tối ưu O(mn) / O(mn).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 16_number_of_islands.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(grid):
    """Gán nhãn rồi nhiều lần lan truyền nhãn nhỏ nhất giữa các ô đất kề nhau."""
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    # Ban đầu mỗi ô đất có một nhãn riêng, ô nước là -1.
    labels = []
    for r in range(rows):
        row_labels = []
        for c in range(cols):
            if grid[r][c] == '1':
                row_labels.append(r * cols + c)
            else:
                row_labels.append(-1)
        labels.append(row_labels)
    # Lặp đến khi các ô đất kề nhau có cùng nhãn.
    changed = True
    while changed:
        changed = False
        for r in range(rows):
            for c in range(cols):
                if labels[r][c] == -1:
                    continue
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols and labels[nr][nc] != -1:
                        smallest = min(labels[r][c], labels[nr][nc])
                        if labels[r][c] != smallest or labels[nr][nc] != smallest:
                            labels[r][c] = labels[nr][nc] = smallest
                            changed = True
    # Mỗi nhãn đất khác nhau còn lại tương ứng với một đảo.
    unique_labels = set()
    for row in labels:
        for label in row:
            if label != -1:
                unique_labels.add(label)
    return len(unique_labels)


# CÁCH 2: TỐI ƯU
# Thời gian: O(m × n).
# Bộ nhớ: O(m × n).
# Giải thích: m là số hàng, n là số cột; visited và stack có thể chứa mọi ô.

def visit_island(grid, start_row, start_col, visited):
    """Duyệt và đánh dấu tất cả ô đất thuộc cùng một đảo."""
    rows = len(grid)
    cols = len(grid[0])
    stack = [(start_row, start_col)]
    visited.add((start_row, start_col))
    directions = ((1, 0), (-1, 0), (0, 1), (0, -1))

    while stack:
        row, col = stack.pop()
        for row_change, col_change in directions:
            next_row = row + row_change
            next_col = col + col_change

            # Bỏ qua ô nằm ngoài lưới, ô nước và ô đã thăm.
            if not (0 <= next_row < rows and 0 <= next_col < cols):
                continue
            if grid[next_row][next_col] != '1':
                continue
            if (next_row, next_col) in visited:
                continue

            visited.add((next_row, next_col))
            stack.append((next_row, next_col))


def num_islands(grid):
    if not grid or not grid[0]:
        return 0

    rows = len(grid)
    cols = len(grid[0])
    visited = set()
    island_count = 0

    # Duyệt từng ô; mỗi ô đất chưa thăm mở đầu một đảo mới.
    for row in range(rows):
        for col in range(cols):
            if grid[row][col] == '1' and (row, col) not in visited:
                island_count += 1
                visit_island(grid, row, col, visited)
    return island_count

if __name__ == '__main__':
    args = ([["1","1","0"],["0","1","0"],["0","0","1"]],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', num_islands(*args))
