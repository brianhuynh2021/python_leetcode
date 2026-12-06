"""Count Distinct Substrings

Độ phức tạp thời gian / bộ nhớ: brute force O(n³) / O(n³); tối ưu O(n²) trung bình / O(n²).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 17_count_distinct_substrings.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(s):
    """Tạo mọi substring rồi thêm vào set; O(n³) thời gian/bộ nhớ xấu nhất do sao chép chuỗi."""
    substrings = set()
    # Tạo từng đoạn liên tiếp và đưa vào set để loại trùng.
    for start in range(len(s)):
        for end in range(start + 1, len(s) + 1):
            substrings.add(s[start:end])
    return len(substrings)


# CÁCH 2: TỐI ƯU
# Thời gian: O(n²) trung bình.
# Bộ nhớ: O(n²).
# Giải thích: n là độ dài chuỗi; trie có tối đa O(n²) nút, tra cứu dict trung bình O(1).

def add_suffix_and_count_new_nodes(root, text, start):
    """Thêm suffix từ vị trí start vào trie; trả số nút mới."""
    node = root
    new_nodes = 0
    for index in range(start, len(text)):
        char = text[index]
        if char not in node:
            node[char] = {}
            new_nodes += 1
        node = node[char]
    return new_nodes


def count_distinct_substrings(s):
    root = {}
    total = 0
    # Mỗi substring là tiền tố của một suffix.
    for start in range(len(s)):
        new_substrings = add_suffix_and_count_new_nodes(root, s, start)
        total += new_substrings
    return total

if __name__ == '__main__':
    args = ("aba",)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', count_distinct_substrings(*args))
