"""Top K Frequent

Độ phức tạp thời gian / bộ nhớ: brute force O(nu + u log u) / O(u); tối ưu O(n + u log(k+1)) / O(u+k).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 15_top_k_frequent.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums, k):
    """Đếm từng giá trị bằng cách duyệt lại mảng, rồi sắp xếp tần suất."""
    # Đếm lại số lần xuất hiện của từng giá trị.
    values = set(nums)
    frequencies = []
    for value in values:
        count = 0
        for number in nums:
            if number == value:
                count += 1
        frequencies.append((count, value))

    # Đưa tần suất lớn nhất lên trước và lấy k giá trị.
    frequencies.sort(reverse=True)
    result = []
    for index in range(k):
        result.append(frequencies[index][1])
    return result


# CÁCH 2: TỐI ƯU
# Thời gian: O(n + u log(k + 1)).
# Bộ nhớ: O(u + k).
# Giải thích: n là số phần tử, u là số giá trị khác nhau; heap tối đa k phần tử.

from collections import Counter
import heapq

def top_k_frequent(nums, k):
    # Bước 1: Đếm tần suất từng giá trị.
    counts = Counter(nums)
    heap = []
    # Bước 2: Giữ tối đa k giá trị có tần suất lớn nhất.
    for value, frequency in counts.items():
        heapq.heappush(heap, (frequency, value))
        if len(heap) > k:
            heapq.heappop(heap)
    # Bước 3: Lấy các giá trị trong heap ra kết quả.
    result = []
    for frequency, value in heap:
        result.append(value)
    return result


if __name__ == '__main__':
    args = ([1, 1, 1, 2, 2, 3], 2)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', top_k_frequent(*args))
