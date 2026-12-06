"""Single Number Iii

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(1) phụ; tối ưu O(n) / O(1) phụ.
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 18_single_number_iii.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums):
    """O(n²) thời gian, O(n) bộ nhớ kết quả: đếm lại cho từng số."""
    result = []
    for value in nums:
        # Đếm số lần xuất hiện bằng cách duyệt lại toàn bộ mảng.
        count = 0
        for number in nums:
            if number == value:
                count += 1
        if count == 1:
            result.append(value)
    return result


# CÁCH 2: TỐI ƯU
# Thời gian: O(n).
# Bộ nhớ: O(1) phụ.
# Giải thích: n là số phần tử; giả sử thao tác XOR trên số nguyên máy là O(1).

def single_number_iii(nums):
    # Bước 1: XOR toàn bộ: các cặp triệt tiêu, còn a XOR b.
    xor_all = 0
    for value in nums:
        xor_all ^= value
    # Bước 2: Chọn một bit khác nhau giữa hai số đơn.
    bit = xor_all & -xor_all
    first = 0
    second = 0
    # Bước 3: Chia theo bit đó rồi XOR từng nhóm.
    for value in nums:
        if value & bit:
            first ^= value
        else:
            second ^= value
    return [first, second]


if __name__ == '__main__':
    args = ([1, 2, 1, 3, 2, 5],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', single_number_iii(*args))
