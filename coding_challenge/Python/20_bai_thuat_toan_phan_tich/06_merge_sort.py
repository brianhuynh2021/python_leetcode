"""Merge Sort

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(n); tối ưu O(n log n) / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 06_merge_sort.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums):
    """Selection sort: O(n²) thời gian, O(n) bộ nhớ cho bản sao."""
    result = nums[:]
    for i in range(len(result)):
        smallest = i
        for j in range(i + 1, len(result)):
            if result[j] < result[smallest]:
                smallest = j
        result[i], result[smallest] = result[smallest], result[i]
    return result


# CÁCH 2: TỐI ƯU
# Thời gian: O(n log n).
# Bộ nhớ: O(n).
# Giải thích: n là số phần tử; tính cả mảng tạm và ngăn xếp đệ quy.

def merge_sorted_arrays(left, right):
    """Trộn hai mảng đã sắp xếp thành một mảng tăng dần."""
    result = []
    left_index = 0
    right_index = 0

    # Mỗi lần chọn phần tử nhỏ hơn ở đầu hai mảng.
    while left_index < len(left) and right_index < len(right):
        if left[left_index] <= right[right_index]:
            result.append(left[left_index])
            left_index += 1
        else:
            result.append(right[right_index])
            right_index += 1

    # Một mảng đã hết; thêm các phần tử còn lại của mảng kia.
    while left_index < len(left):
        result.append(left[left_index])
        left_index += 1
    while right_index < len(right):
        result.append(right[right_index])
        right_index += 1
    return result


def merge_sort(nums):
    if len(nums) <= 1:
        return nums[:]

    # Bước 1: Chia mảng thành hai nửa và sắp xếp từng nửa.
    middle = len(nums) // 2
    left = merge_sort(nums[:middle])
    right = merge_sort(nums[middle:])

    # Bước 2: Trộn hai nửa đã sắp xếp.
    return merge_sorted_arrays(left, right)


if __name__ == '__main__':
    args = ([4, 1, 3, 2],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', merge_sort(*args))
