"""Valid Parentheses

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(n); tối ưu O(n) / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 13_valid_parentheses.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(s):
    """Liên tục xóa cặp kề nhau: O(n²) thời gian và O(n) bộ nhớ."""
    while True:
        # Xóa từng loại cặp ngoặc hợp lệ đang nằm cạnh nhau.
        shorter = s.replace('()', '')
        shorter = shorter.replace('[]', '')
        shorter = shorter.replace('{}', '')
        if shorter == s:
            return not s
        s = shorter


# CÁCH 2: TỐI ƯU
# Thời gian: O(n).
# Bộ nhớ: O(n).
# Giải thích: n là độ dài chuỗi; stack có thể chứa n ngoặc mở.

def is_valid_parentheses(s):
    # Mỗi ngoặc đóng phải khớp ngoặc mở gần nhất.
    pairs = {')': '(', ']': '[', '}': '{'}
    stack = []
    for char in s:
        if char in pairs:
            if not stack:
                return False
            last_opening = stack.pop()
            if last_opening != pairs[char]:
                return False
        else:
            stack.append(char)
    # Nếu còn ngoặc mở chưa đóng thì chuỗi không hợp lệ.
    return len(stack) == 0


if __name__ == '__main__':
    args = ("{[()]}",)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', is_valid_parentheses(*args))
