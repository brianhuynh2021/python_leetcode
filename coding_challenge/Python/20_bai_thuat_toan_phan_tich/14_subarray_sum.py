"""Subarray Sum

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(1); tối ưu O(n) trung bình / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 14_subarray_sum.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums, k):
    """O(n²) thời gian, O(1) bộ nhớ: thử mọi đoạn con."""
    answer = 0
    for start in range(len(nums)):
        total = 0
        for end in range(start, len(nums)):
            total += nums[end]
            if total == k:
                answer += 1
    return answer


# CÁCH 2: TỐI ƯU
# Thời gian: O(n) trung bình.
# Bộ nhớ: O(n).
# Giải thích: n là số phần tử; dictionary lưu số lần gặp prefix sum.

def subarray_sum(nums, k):
    counts = {0: 1}  # tổng trước khi bắt đầu mảng
    prefix = 0
    answer = 0
    for value in nums:
        # Bước 1: Tính tổng từ đầu mảng đến vị trí hiện tại.
        prefix += value
        # Bước 2: Đếm các prefix cũ tạo thành đoạn có tổng k.
        needed_prefix = prefix - k
        answer += counts.get(needed_prefix, 0)
        # Bước 3: Lưu prefix hiện tại cho các vị trí sau.
        counts[prefix] = counts.get(prefix, 0) + 1
    return answer


if __name__ == '__main__':
    args = ([1, 1, 1], 2)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', subarray_sum(*args))
