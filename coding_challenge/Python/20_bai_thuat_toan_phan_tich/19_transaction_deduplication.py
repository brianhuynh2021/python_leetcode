"""Transaction Deduplication

Độ phức tạp thời gian / bộ nhớ: brute force O(n²) / O(n); tối ưu O(n) trung bình / O(n).
Bộ nhớ bao gồm kết quả trừ khi ghi "phụ".
Đề bài, ví dụ, giả định và phân tích: xem README.md cùng thư mục.
Chạy: python3 19_transaction_deduplication.py
"""


# CÁCH 1: BRUTE FORCE / CƠ BẢN
def contains_transaction_id(transactions, transaction_id):
    """Kiểm tra ID đã có trong danh sách giao dịch hay chưa."""
    for transaction in transactions:
        if transaction['transaction_id'] == transaction_id:
            return True
    return False


def brute_force(transactions):
    """O(n²) thời gian, O(n) kết quả: so ID với các giao dịch đã giữ."""
    result = []
    for transaction in transactions:
        transaction_id = transaction['transaction_id']
        # Chỉ giữ giao dịch nếu chưa có ID trong kết quả.
        if not contains_transaction_id(result, transaction_id):
            result.append(transaction)
    return result


# CÁCH 2: TỐI ƯU
# Thời gian: O(n) trung bình.
# Bộ nhớ: O(n).
# Giải thích: n là số giao dịch; tính set ID và danh sách kết quả.

def deduplicate_transactions(transactions):
    # Bước 1: Lưu ID đã gặp trong set để tra cứu nhanh.
    seen = set()
    result = []
    for transaction in transactions:
        transaction_id = transaction['transaction_id']
        # Bước 2: Chỉ giữ giao dịch đầu tiên của mỗi ID.
        if transaction_id not in seen:
            seen.add(transaction_id)
            result.append(transaction)
    return result


if __name__ == '__main__':
    args = ([{"transaction_id":"A","amount":10},{"transaction_id":"A","amount":10},{"transaction_id":"B","amount":20}],)
    print('Brute force:', brute_force(*args))
    print('Tối ưu:', deduplicate_transactions(*args))
