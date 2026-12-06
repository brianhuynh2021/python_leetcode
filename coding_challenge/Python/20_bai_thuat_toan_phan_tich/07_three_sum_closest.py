"""Three Sum Closest

Độ phức tạp thời gian / bộ nhớ: brute force O(n³) / O(1); tối ưu O(n²) / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 07_three_sum_closest.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums, target):
    """O(n³) thời gian, O(1) bộ nhớ: thử mọi bộ ba."""
    if len(nums) < 3:
        raise ValueError('Cần ít nhất 3 phần tử')
    best = sum(nums[:3])
    for i in range(len(nums) - 2):
        for j in range(i + 1, len(nums) - 1):
            for k in range(j + 1, len(nums)):
                total = nums[i] + nums[j] + nums[k]
                if abs(total - target) < abs(best - target):
                    best = total
    return best


# CÁCH 2: TỐI ƯU
# Thời gian: O(n²).
# Bộ nhớ: O(n).
# Giải thích: n là số phần tử; sorted tạo bản sao của mảng.

def three_sum_closest(nums, target):
    if len(nums) < 3:
        raise ValueError('Cần ít nhất 3 phần tử')
    # Bước 1: Sắp xếp để có thể dùng hai con trỏ.
    nums = sorted(nums)
    best = sum(nums[:3])
    # Bước 2: Cố định số thứ nhất, tìm hai số còn lại.
    for i in range(len(nums) - 2):
        left = i + 1
        right = len(nums) - 1
        while left < right:
            total = nums[i] + nums[left] + nums[right]
            # Bước 3: Cập nhật đáp án gần target nhất.
            if abs(total - target) < abs(best - target):
                best = total
            if total == target:
                return total
            # Tổng nhỏ thì tăng trái; tổng lớn thì giảm phải.
            if total < target:
                left += 1
            else:
                right -= 1
    return best


if __name__ == '__main__':
    args = ([-1, 2, 1, -4], 1)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', three_sum_closest(*args))
