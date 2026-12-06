"""Search Rotated

Độ phức tạp thời gian / bộ nhớ: brute force O(n) / O(1); tối ưu O(log n) / O(1).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 10_search_rotated.py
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
# Giải thích: n là số phần tử; giả sử các giá trị khác nhau.

def search_rotated(nums, target):
    # Giữ khoảng có thể chứa target.
    left = 0
    right = len(nums) - 1
    while left <= right:
        mid = (left + right) // 2
        if nums[mid] == target:
            return mid
        # Xác định nửa nào đã được sắp xếp tăng dần.
        if nums[left] <= nums[mid]:
            # Target thuộc nửa trái thì tìm tiếp ở nửa trái.
            if nums[left] <= target < nums[mid]:
                right = mid - 1
            else:
                left = mid + 1
        else:
            if nums[mid] < target <= nums[right]:
                left = mid + 1
            else:
                right = mid - 1
    return -1


if __name__ == '__main__':
    args = ([4,5,6,7,0,1,2], 0)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', search_rotated(*args))
