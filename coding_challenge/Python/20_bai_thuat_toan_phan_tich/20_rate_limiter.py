"""Rate Limiter

Độ phức tạp thời gian / bộ nhớ: brute force O(T) mỗi request / O(T); tối ưu O(1) trung bình mỗi request / O(C × limit).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 20_rate_limiter.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
class BruteForceRateLimiter:
    """Lưu mọi request được chấp nhận; quét lại lịch sử mỗi lần gọi.

    O(T) thời gian mỗi lần trong trường hợp xấu, O(T) bộ nhớ sau T request
    được chấp nhận. now không giảm; cửa sổ là (now - window, now].
    """
    def __init__(self, limit, window_seconds):
        if limit <= 0 or window_seconds <= 0:
            raise ValueError('limit và window_seconds phải dương')
        self.limit = limit
        self.window_seconds = window_seconds
        self.history = []

    def allow(self, client_id, now):
        # Quét toàn bộ lịch sử và đếm request còn trong cửa sổ.
        count = 0
        window_start = now - self.window_seconds
        for client, timestamp in self.history:
            if client == client_id and timestamp > window_start:
                count += 1
        if count >= self.limit:
            return False
        self.history.append((client_id, now))
        return True


# CÁCH 2: TỐI ƯU
# Thời gian: O(1) trung bình mỗi request.
# Bộ nhớ: O(C × limit).
# Giải thích: C là số client có trạng thái; một lần gọi riêng có thể xóa O(limit) request.

from collections import deque

class RateLimiter:
    def __init__(self, limit, window_seconds):
        if limit <= 0 or window_seconds <= 0:
            raise ValueError('limit và window_seconds phải dương')
        self.limit = limit
        self.window_seconds = window_seconds
        self.requests = {}  # client_id -> deque thời điểm được chấp nhận

    def remove_expired_requests(self, queue, now):
        """Xóa các request nằm ngoài cửa sổ thời gian."""
        window_start = now - self.window_seconds
        while queue and queue[0] <= window_start:
            queue.popleft()

    def allow(self, client_id, now):
        # Bước 1: Lấy hàng đợi của client, tạo mới nếu chưa có.
        if client_id not in self.requests:
            self.requests[client_id] = deque()
        queue = self.requests[client_id]

        # Bước 2: Loại các request đã hết hạn.
        self.remove_expired_requests(queue, now)

        # Bước 3: Kiểm tra giới hạn trước khi ghi request mới.
        if len(queue) >= self.limit:
            return False
        queue.append(now)
        return True


if __name__ == '__main__':
    brute = BruteForceRateLimiter(2, 10)
    optimized = RateLimiter(2, 10)
    for now in (0, 5, 9, 10):
        print(f't={now}: brute={brute.allow("A", now)}, tối ưu={optimized.allow("A", now)}')
