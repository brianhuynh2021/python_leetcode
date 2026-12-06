"""Binary Search

Độ phức tạp thời gian / bộ nhớ: brute force O(n) / O(1); tối ưu O(log n) / O(1).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 09_binary_search.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums, target):
    """O(n) thời gian, O(1) bộ nhớ: duyệt tuyến tính."""
    for i, value in enumerate(nums):
        if value == target:
            return i
    return -1


# CÁCH 2: TỐI ƯU
# Thời gian: O(log n).
# Bộ nhớ: O(1).
# Giải thích: n là số phần tử; mỗi bước loại khoảng một nửa.

def binary_search(nums, target):
    # Bước 1: Khoảng tìm kiếm ban đầu là toàn bộ mảng.
    left = 0
    right = len(nums) - 1
    while left <= right:
        # Bước 2: So sánh target với phần tử ở giữa.
        mid = (left + right) // 2
        if nums[mid] == target:
            return mid
        # Bước 3: Loại bỏ nửa chắc chắn không chứa target.
        if nums[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1


if __name__ == '__main__':
    args = ([-1, 0, 3, 5, 9], 5)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', binary_search(*args))
