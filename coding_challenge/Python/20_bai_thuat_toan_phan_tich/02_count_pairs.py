"""Count Pairs

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(1); tối ưu O(n) trung bình / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 02_count_pairs.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(nums):
    """O(n²) thời gian, O(1) bộ nhớ: đếm các cặp i < j bằng nhau."""
    # Bước 1: Ban đầu chưa tìm thấy cặp nào.
    pair_count = 0

    # Bước 2: Chọn lần lượt từng vị trí đầu tiên.
    for first_index in range(len(nums)):
        # Chỉ xét vị trí phía sau để không đếm một cặp hai lần.
        for second_index in range(first_index + 1, len(nums)):
            first_number = nums[first_index]
            second_number = nums[second_index]

            # Bước 3: Hai số bằng nhau thì tìm được một cặp.
            if first_number == second_number:
                pair_count += 1

    return pair_count


# CÁCH 2: TỐI ƯU
# Thời gian: O(n) trung bình.
# Bộ nhớ: O(n).
# Giải thích: n là số phần tử; dictionary lưu tần suất từng số.

def count_frequencies(nums):
    """Đếm mỗi số xuất hiện bao nhiêu lần."""
    frequency = {}
    for number in nums:
        if number not in frequency:
            frequency[number] = 0
        frequency[number] += 1
    return frequency


def count_pairs(nums):
    # Bước 1: Đếm số lần xuất hiện của từng giá trị.
    frequency = count_frequencies(nums)

    # Bước 2: Với f lần xuất hiện, chọn 2 vị trí được f * (f - 1) / 2 cặp.
    pair_count = 0
    for number in frequency:
        count = frequency[number]
        pairs_for_number = count * (count - 1) // 2
        pair_count += pairs_for_number

    # Bước 3: Trả tổng số cặp của tất cả các giá trị.
    return pair_count


if __name__ == '__main__':
    args = ([1, 2, 1, 1],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', count_pairs(*args))
