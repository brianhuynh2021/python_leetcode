"""Longest Substring

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(min(n, Σ)); tối ưu O(n) trung bình / O(min(n, Σ)).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 11_longest_substring.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(s):
    """O(n²) thời gian, O(min(n, bảng ký tự)) bộ nhớ: thử từng điểm đầu."""
    best = 0
    for start in range(len(s)):
        seen = set()
        for end in range(start, len(s)):
            if s[end] in seen:
                break
            seen.add(s[end])
            best = max(best, end - start + 1)
    return best


# CÁCH 2: TỐI ƯU
# Thời gian: O(n) trung bình.
# Bộ nhớ: O(min(n, Σ)).
# Giải thích: n là độ dài chuỗi, Σ là số ký tự có thể có.

def length_of_longest_substring(s):
    # Lưu vị trí xuất hiện cuối cùng của mỗi ký tự.
    last = {}
    left = 0
    best = 0
    for right, char in enumerate(s):
        # Nếu ký tự lặp trong cửa sổ, đưa mép trái qua lần xuất hiện cũ.
        if char in last:
            left = max(left, last[char] + 1)
        last[char] = right
        # Cập nhật độ dài tốt nhất sau khi cửa sổ không còn lặp.
        window_length = right - left + 1
        best = max(best, window_length)
    return best


if __name__ == '__main__':
    args = ("abcabcbb",)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', length_of_longest_substring(*args))
