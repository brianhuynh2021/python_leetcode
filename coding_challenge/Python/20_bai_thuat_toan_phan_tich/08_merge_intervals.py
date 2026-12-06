"""Merge Intervals

Độ phức tạp thời gian / bộ nhớ: brute force O(n³) / O(n); tối ưu O(n log n) / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 08_merge_intervals.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def brute_force(intervals):
    """Liên tục tìm và gộp một cặp giao nhau, không cần sắp xếp trước."""
    # Sao chép từng đoạn để không sửa dữ liệu đầu vào.
    result = []
    for interval in intervals:
        result.append(list(interval))
    # Tìm một cặp giao nhau, gộp lại, rồi tìm tiếp.
    while True:
        merged = False
        for i in range(len(result)):
            for j in range(i + 1, len(result)):
                a, b = result[i], result[j]
                if a[0] <= b[1] and b[0] <= a[1]:
                    result[i] = [min(a[0], b[0]), max(a[1], b[1])]
                    result.pop(j)
                    merged = True
                    break
            if merged:
                break
        if not merged:
            return sorted(result)


# CÁCH 2: TỐI ƯU
# Thời gian: O(n log n).
# Bộ nhớ: O(n).
# Giải thích: n là số đoạn; tính bản sắp xếp và kết quả.

def merge_intervals(intervals):
    # Bước 1: Sắp xếp các đoạn theo điểm bắt đầu.
    result = []
    sorted_intervals = sorted(intervals)
    # Bước 2: So đoạn hiện tại với đoạn cuối trong kết quả.
    for start, end in sorted_intervals:
        if result and start <= result[-1][1]:
            # Hai đoạn giao nhau: cập nhật điểm kết thúc lớn hơn.
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result


if __name__ == '__main__':
    args = ([[1,3],[2,6],[8,10],[15,18]],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', merge_intervals(*args))
