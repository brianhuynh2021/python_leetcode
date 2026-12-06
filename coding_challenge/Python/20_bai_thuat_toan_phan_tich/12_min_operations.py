"""Min Operations

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(n); tối ưu O(n) / O(1).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 12_min_operations.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums, x):
    """O(n²) thời gian, O(n) bộ nhớ: thử số phần tử xóa ở mỗi đầu."""
    n = len(nums)
    prefix = [0]
    for value in nums:
        prefix.append(prefix[-1] + value)
    best = n + 1
    for left_count in range(n + 1):
        for right_count in range(n - left_count + 1):
            removed = prefix[left_count] + prefix[n] - prefix[n - right_count]
            if removed == x:
                best = min(best, left_count + right_count)
    return -1 if best == n + 1 else best


# CÁCH 2: TỐI ƯU
# Thời gian: O(n).
# Bộ nhớ: O(1).
# Giải thích: n là số phần tử; giả sử các phần tử đều dương.

def longest_subarray_with_sum(nums, target):
    """Tìm độ dài đoạn có tổng target; giả sử các số đều dương."""
    left = 0
    current_sum = 0
    # Khi target = 0, đoạn rỗng có độ dài 0 là hợp lệ.
    longest = 0 if target == 0 else -1

    for right in range(len(nums)):
        # Mở rộng cửa sổ sang phải.
        current_sum += nums[right]
        # Nếu tổng quá lớn, thu hẹp từ bên trái.
        while left <= right and current_sum > target:
            current_sum -= nums[left]
            left += 1
        if current_sum == target:
            window_length = right - left + 1
            longest = max(longest, window_length)
    return longest


def min_operations(nums, x):
    # Bước 1: Tìm tổng của đoạn cần giữ lại.
    target = sum(nums) - x
    if target < 0:
        return -1
    # Bước 2: Giữ đoạn dài nhất để số phần tử bị xóa ít nhất.
    longest = longest_subarray_with_sum(nums, target)
    if longest == -1:
        return -1
    return len(nums) - longest


if __name__ == '__main__':
    args = ([1, 1, 4, 2, 3], 5)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', min_operations(*args))
