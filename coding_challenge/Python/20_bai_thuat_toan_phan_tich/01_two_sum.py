"""Two Sum

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(1); tối ưu O(n) trung bình / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 01_two_sum.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums, target):
    """O(n²) thời gian, O(1) bộ nhớ: thử từng cặp chỉ số."""
    # Bước 1: Chọn phần tử thứ nhất.
    for i in range(len(nums)):
        # Bước 2: Chọn phần tử thứ hai ở phía sau i.
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []


# CÁCH 2: TỐI ƯU
# Thời gian: O(n) trung bình.
# Bộ nhớ: O(n).
# Giải thích: n là số phần tử; tra cứu dictionary trung bình O(1).

def two_sum(nums, target):
    # Bước 1: Lưu giá trị đã gặp cùng chỉ số của nó.
    seen = {}
    for i, x in enumerate(nums):
        # Bước 2: Tìm số còn thiếu để đạt target.
        need = target - x
        if need in seen:
            return [seen[need], i]
        # Bước 3: Chưa tìm thấy thì lưu số hiện tại.
        seen[x] = i
    return []


if __name__ == '__main__':
    args = ([2, 7, 11, 15], 9)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', two_sum(*args))
