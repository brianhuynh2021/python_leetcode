"""Group Anagrams

Độ phức tạp thời gian / bộ nhớ: brute force O(n² × k log k) / O(nk); tối ưu O(L + 26n) / O(L + 26n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 03_group_anagrams.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(words):
    """So từng từ với đại diện các nhóm sau khi sắp xếp ký tự."""
    groups = []
    # So từng từ với đại diện của từng nhóm đã có.
    for word in words:
        signature = sorted(word)
        for group in groups:
            if sorted(group[0]) == signature:
                group.append(word)
                break
        else:
            groups.append([word])
    return groups


# CÁCH 2: TỐI ƯU
# Thời gian: O(L + 26n).
# Bộ nhớ: O(L + 26n).
# Giải thích: n là số từ, L là tổng số ký tự; tính cả kết quả.

from collections import defaultdict

def build_signature(word):
    """Tạo chữ ký gồm số lần xuất hiện của 26 chữ cái."""
    counts = [0] * 26
    for char in word:
        index = ord(char) - ord('a')
        counts[index] += 1
    return tuple(counts)


def group_anagrams(words):
    # Các từ có cùng chữ ký sẽ được đưa vào cùng nhóm.
    groups = defaultdict(list)
    for word in words:
        signature = build_signature(word)
        groups[signature].append(word)
    return list(groups.values())


if __name__ == '__main__':
    args = (["eat", "tea", "tan", "ate"],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', group_anagrams(*args))
