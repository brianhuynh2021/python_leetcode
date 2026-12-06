"""Product Except Self

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(1) phụ; tối ưu O(n) / O(1) phụ.
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 05_product_except_self.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums):
    """O(n²) thời gian: nhân mọi phần tử khác i; O(n) cho kết quả."""
    result = []
    # Tại mỗi i, nhân tất cả phần tử trừ phần tử i.
    for i in range(len(nums)):
        product = 1
        for j, value in enumerate(nums):
            if i != j:
                product *= value
        result.append(product)
    return result


# CÁCH 2: TỐI ƯU
# Thời gian: O(n).
# Bộ nhớ: O(1) phụ.
# Giải thích: n là số phần tử; không tính mảng kết quả O(n).

def fill_left_products(nums, result):
    """Ghi tích các số bên trái mỗi vị trí vào result."""
    left_product = 1
    for index in range(len(nums)):
        result[index] = left_product
        left_product *= nums[index]


def multiply_right_products(nums, result):
    """Nhân thêm tích các số bên phải vào result."""
    right_product = 1
    for index in range(len(nums) - 1, -1, -1):
        result[index] *= right_product
        right_product *= nums[index]


def product_except_self(nums):
    result = [1] * len(nums)
    # Bước 1: Lưu tích bên trái của từng vị trí.
    fill_left_products(nums, result)
    # Bước 2: Nhân thêm tích bên phải của từng vị trí.
    multiply_right_products(nums, result)
    return result


if __name__ == '__main__':
    args = ([1, 2, 3, 4],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', product_except_self(*args))
