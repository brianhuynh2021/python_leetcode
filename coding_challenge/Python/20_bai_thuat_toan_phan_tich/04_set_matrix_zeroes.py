"""Set Matrix Zeroes

Độ phức tạp thời gian / bộ nhớ: brute force O(mn(m+n)) / O(mn); tối ưu O(mn) / O(1).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 04_set_matrix_zeroes.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(matrix):
    """O(mn(m+n)) thời gian, O(mn) bộ nhớ: dùng bản sao để giữ dữ liệu gốc."""
    # Sao chép để số 0 mới tạo không làm ảnh hưởng lần quét sau.
    original = []
    for row in matrix:
        original.append(row[:])
    for r in range(len(original)):
        for c in range(len(original[r])):
            if original[r][c] == 0:
                for j in range(len(matrix[r])):
                    matrix[r][j] = 0
                for i in range(len(matrix)):
                    matrix[i][c] = 0


# CÁCH 2: TỐI ƯU
# Thời gian: O(m × n).
# Bộ nhớ: O(1) phụ.
# Giải thích: m là số hàng, n là số cột; sửa trực tiếp ma trận.

def set_zeroes(matrix):
    if not matrix or not matrix[0]:
        return
    rows, cols = len(matrix), len(matrix[0])
    # Bước 1: Nhớ hàng đầu và cột đầu ban đầu có số 0 không.
    first_row_zero = False
    for c in range(cols):
        if matrix[0][c] == 0:
            first_row_zero = True

    first_col_zero = False
    for r in range(rows):
        if matrix[r][0] == 0:
            first_col_zero = True

    # Bước 2: Dùng hàng đầu và cột đầu để đánh dấu.
    for r in range(1, rows):
        for c in range(1, cols):
            if matrix[r][c] == 0:
                matrix[r][0] = 0
                matrix[0][c] = 0

    # Bước 3: Dựa vào dấu để cập nhật phần bên trong.
    for r in range(1, rows):
        for c in range(1, cols):
            if matrix[r][0] == 0 or matrix[0][c] == 0:
                matrix[r][c] = 0

    # Bước 4: Cuối cùng mới cập nhật hàng đầu và cột đầu.
    if first_row_zero:
        for c in range(cols):
            matrix[0][c] = 0
    if first_col_zero:
        for r in range(rows):
            matrix[r][0] = 0


if __name__ == '__main__':
    a = [[1,1,1],[1,0,1],[1,1,1]]
    b = [row[:] for row in a]
    brute_force(a)
    set_zeroes(b)
    print('Brute force:', a)
    print('Tối ưu:', b)
