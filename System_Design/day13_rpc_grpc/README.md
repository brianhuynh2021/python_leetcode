# RPC và gRPC qua bài toán theo dõi đơn hàng

Ứng dụng giao hàng cần trả lời hai câu hỏi. **Đơn A101 đang ở đâu? Đơn đã đi qua những trạng thái nào?** Trong bài này, client và server là hai tiến trình Python riêng. Bạn sẽ gọi cùng một nghiệp vụ qua XML-RPC và gRPC, quan sát dữ liệu trả về, rồi cố ý làm một cuộc gọi hết hạn giữa chừng.

![Hai đường đi của cùng một truy vấn, từ client qua mạng tới lịch sử đơn hàng](images/01-rpc-paths.png)

## 1. Từ gọi hàm đến gọi qua mạng

Gọi `history_for("A101")[-1]` trong tiến trình server sẽ đọc phần tử cuối của lịch sử và trả `SHIPPED`. Để một tiến trình khác nhận giá trị đó, hai phía phải thống nhất tên thao tác, dữ liệu đầu vào, cách mã hóa và cách báo lỗi. **RPC** (*Remote Procedure Call*) là mô hình cho phép client gọi một thủ tục do tiến trình khác thực hiện. **gRPC** là một framework triển khai mô hình này. Bản XML-RPC bên dưới giúp bạn thấy một cách triển khai khác cho cùng lời gọi. [Python XML-RPC](https://docs.python.org/3/library/xmlrpc.client.html) · [gRPC core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/)

| Khi tra A101 | XML-RPC trong bài | gRPC trong bài |
|---|---|---|
| Client gọi | `proxy.orders.get("A101")` | `stub.GetOrder(OrderKey(order_id="A101"), timeout=3)` |
| Hai bên thống nhất gì? | Tên `orders.get`, một chuỗi đầu vào, hai khóa của kết quả | Service, method và kiểu message trong `tracking.proto` |
| Dữ liệu trên đường truyền | XML trong HTTP POST tới `/RPC2` | Message Protobuf trong HTTP/2 stream tới `/tracking.v1.OrderTracking/GetOrder` |
| Đơn không tồn tại | XML-RPC Fault có mã ứng dụng 404 | RPC kết thúc với `NOT_FOUND` |
| Nhận nhiều trạng thái | Method mẫu trả một kết quả cho mỗi lần gọi | `TrackOrder` trả nhiều message trong một lần gọi |

**Điểm khác quan trọng nhất so với một lời gọi cục bộ là kết quả có thể trở nên không xác định ở phía client.** Ví dụ, server đã cập nhật đơn và gửi phản hồi nhưng kết nối đứt trước khi client nhận được. Client quan sát thấy lỗi dù thao tác có thể đã thành công. Đây là lý do một API ghi dữ liệu cần thiết kế cách xử lý retry ngay từ đầu.

## 2. Chạy hai server và đối chiếu kết quả

Các lệnh dưới đây dùng macOS/Linux. Từ gốc repo, mở **hai terminal** và chạy lệnh sau ở cả hai:

```bash
cd System_Design/day13_rpc_grpc
```

### XML-RPC — chạy ngay bằng Python chuẩn

Terminal 1:

```bash
python3 xmlrpc_server.py
```

Terminal 2:

```bash
python3 xmlrpc_client.py A101
# A101 SHIPPED
python3 xmlrpc_client.py X999
# Fault 404: Unknown order: X999
```

Muốn thấy chính xác cấu trúc mà thư viện đóng gói, gửi cùng truy vấn bằng `curl`. Trong phản hồi XML, tìm hai phần tử `<name>order_id</name>` và `<name>status</name>`. Mã 404 ở ví dụ lỗi phía trên nằm trong **nội dung Fault** và do ứng dụng định nghĩa.

```bash
curl -s http://127.0.0.1:8000/RPC2 -H 'Content-Type: text/xml' --data-binary \
  '<methodCall><methodName>orders.get</methodName><params><param><value><string>A101</string></value></param></params></methodCall>'
```

### gRPC — chạy cùng nghiệp vụ và thử streaming

Dừng XML-RPC bằng `Ctrl+C` nếu muốn dùng lại Terminal 1. Ví dụ gRPC đã được kiểm tra bằng **Python 3.12**. Tạo môi trường một lần ở Terminal 1:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python grpc_server.py
```

Ở Terminal 2, kích hoạt **cùng môi trường** và chạy:

```bash
source .venv/bin/activate

python grpc_client.py get A101
# A101 SHIPPED

python grpc_client.py track A101
# A101 CREATED
# A101 PACKED
# A101 SHIPPED

python grpc_client.py summary A101 A102 A103
# checked=3 delivered=1

python grpc_client.py live A103 A102
# A103 CREATED
# A102 DELIVERED
```

Hai server chỉ lắng nghe trên loopback, lần lượt ở cổng 8000 và 50051. Dữ liệu mẫu dùng chung nằm trong [orders.py](orders.py). Server phát lại lịch sử có sẵn, cách nhau 250 ms giữa hai trạng thái để dễ nhìn thấy streaming.

## 3. Lần theo một lời gọi gRPC

![Sequence diagram cho GetOrder với nhánh thành công và lỗi không tìm thấy](images/02-grpc-unary.png)

1. **Khai báo hợp đồng.** Dòng `rpc GetOrder(OrderKey) returns (OrderState)` cho biết hai phía cần gửi và nhận kiểu gì. Trong `string order_id = 1;`, số 1 là mã định danh trường trên wire. Khi nâng cấp schema, giữ ổn định số trường đang dùng và dùng `reserved` cho số đã loại bỏ để tránh đọc dữ liệu cũ sai nghĩa. [tracking.proto](tracking.proto) · [Quy tắc tiến hóa Protobuf](https://protobuf.dev/programming-guides/proto3/#updating)
2. **Tạo channel và stub.** Channel quản lý kết nối tới địa chỉ server. Stub là đối tượng đại diện cho service ở phía client. `OrderTrackingStub` đã biết đường dẫn method và hàm mã hóa/giải mã tương ứng. Với client chạy lâu dài, có thể dùng lại cùng channel cho nhiều lời gọi. [grpc_client.py](grpc_client.py) · [Hướng dẫn Python gRPC](https://grpc.io/docs/languages/python/basics/)
3. **Chạy nghiệp vụ.** Runtime giải mã request và gọi handler `GetOrder`. Handler đọc lịch sử, lấy phần tử cuối, rồi tạo `OrderState(order_id="A101", status="SHIPPED")`. Nếu mã đơn vắng mặt, `context.abort` kết thúc RPC với mã lỗi. [grpc_server.py](grpc_server.py)
4. **Nhận kết quả.** Với unary thành công, client nhận một `OrderState`. Với stream, client đọc dần qua iterator. Stream vẫn có thể kết thúc với lỗi sau khi đã giao một phần dữ liệu. [Vòng đời một RPC](https://grpc.io/docs/what-is-grpc/core-concepts/)

Hai file [tracking_pb2.py](tracking_pb2.py) và [tracking_pb2_grpc.py](tracking_pb2_grpc.py) đã được sinh sẵn. File đầu định nghĩa các lớp message. File sau chứa stub, lớp servicer và hàm gắn handler vào server. Mỗi khi sửa `.proto`, chạy lệnh sau trong thư mục bài học rồi khởi động lại server. [Python quickstart](https://grpc.io/docs/languages/python/quickstart/)

```bash
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. tracking.proto
```

## 4. Bốn kiểu gọi và thời điểm có kết quả

![Bốn luồng unary, server streaming, client streaming và hai chiều với dữ liệu ví dụ](images/03-streaming.png)

| Kiểu gọi | Method trong lab | Khi nào client nhận được kết quả? |
|---|---|---|
| Unary (1 → 1) | `GetOrder` | Sau khi server tra xong một mã đơn. Phù hợp cho màn hình chi tiết. |
| Server streaming (1 → N) | `TrackOrder` | Ngay khi handler `yield` từng trạng thái. Client có thể hiển thị `CREATED` trong lúc chờ `PACKED`. |
| Client streaming (N → 1) | `Summarize` | Sau khi client gửi hết dãy mã và đóng chiều gửi. Server chỉ cần hai bộ đếm. Stream rỗng cho `checked=0 delivered=0`. |
| Hai chiều (N ↔ M) | `LookupLive` | Handler có thể trả từng kết quả trong khi chiều gửi vẫn mở. Lab trả một kết quả cho mỗi mã theo thứ tự nhận. |

Trong `.proto`, từ khóa `stream` ở trước kiểu **đầu vào** cho phép client gửi nhiều message. Từ khóa ở trước kiểu **đầu ra** cho phép server trả nhiều message. Với một RPC hai chiều, gRPC giữ thứ tự message **trong từng chiều**. Mẫu hỏi–đáp xen kẽ ở hình là một thứ tự hợp lệ. Ứng dụng cũng có thể gửi nhiều yêu cầu trước khi đọc kết quả đầu tiên. [gRPC core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/)

## 5. Thí nghiệm lỗi và deadline

Chạy các lệnh sau trong Terminal 2 khi gRPC server đang mở:

| Thử lệnh | Kết quả cần quan sát | Vì sao? |
|---|---|---|
| `python grpc_client.py get ''` | `INVALID_ARGUMENT` | Mã đơn rỗng, sửa đầu vào rồi gọi lại. |
| `python grpc_client.py get X999` | `NOT_FOUND` | Mã đúng kiểu nhưng không có trong dữ liệu. |
| `python grpc_client.py track A101 --timeout 0.15` | `DEADLINE_EXCEEDED`; có thể thấy `CREATED` trước lỗi | 150 ms ngắn hơn khoảng nghỉ 250 ms. Deadline áp dụng cho **toàn bộ RPC**, gồm cả thời gian thiết lập kết nối và đọc stream. |
| `python grpc_client.py live A101 X999` | In kết quả A101, sau đó báo `NOT_FOUND` | Kết quả đã gửi tới client vẫn tồn tại khi message sau làm stream kết thúc. |
| Dừng server rồi chạy `python grpc_client.py get A101` | Thường nhận `UNAVAILABLE` trên localhost | Client không kết nối được tới endpoint. Khởi động lại server trước lần thử tiếp theo. |

Client chuyển `--timeout` thành ngân sách thời gian của RPC. Trong `TrackOrder`, server đăng ký callback báo khi RPC kết thúc. Khi client hủy hoặc hết hạn, callback đánh thức `finished.wait(0.25)` để worker ngừng phát tiếp. **Hủy RPC không hoàn tác tác dụng đã xảy ra**. [gRPC deadlines](https://grpc.io/docs/guides/deadlines/) · [Cancellation](https://grpc.io/docs/guides/cancellation/)

## 6. Dùng những gì trong thiết kế hệ thống?

- **Deadline xuyên suốt.** Giả sử gateway có ngân sách 300 ms, đã dùng 180 ms và cần giữ 30 ms để trả phản hồi. Lời gọi tiếp theo tới dịch vụ đơn hàng còn tối đa 90 ms. Nếu mỗi tầng tự cấp lại 300 ms, gateway có thể đã bỏ cuộc trong lúc dịch vụ dưới vẫn chạy. [Deadlines](https://grpc.io/docs/guides/deadlines/)
- **Retry có giới hạn.** Đọc trạng thái là thao tác có thể lặp lại. Với lỗi tạm thời và thời gian còn đủ, có thể retry với backoff, jitter và giới hạn số lần. Với thao tác tạo đơn, client nên gửi cùng một idempotency key qua các lần thử. Server cần ghi nhận key và kết quả cùng giao dịch tạo đơn để tránh tạo hai đơn khi phản hồi đầu bị mất. [gRPC retry](https://grpc.io/docs/guides/retry/)
- **Client chậm và stream dài.** Flow control giúp hạn chế lượng dữ liệu đang truyền. Ứng dụng vẫn phải giới hạn hàng đợi của mình. Server Python đồng bộ trong lab có 8 worker. Nếu cả 8 đều phục vụ stream sống lâu, một RPC unary mới phải chờ. Đo thời gian chờ và số stream đồng thời trước khi tăng worker hoặc chuyển sang xử lý bất đồng bộ. [gRPC flow control](https://grpc.io/docs/guides/flow-control/)
- **Chọn giao diện theo người gọi.** Service nội bộ viết bằng nhiều ngôn ngữ hưởng lợi từ hợp đồng Protobuf và stub sinh tự động. Với API công khai mà người dùng thường gọi bằng trình duyệt hoặc curl, HTTP/JSON thuận tiện để khám phá. Gateway có thể chuyển sang gRPC bên trong. Khi đưa gRPC ra khỏi loopback, thiết kế TLS, xác thực và phân quyền theo method. [gRPC authentication](https://grpc.io/docs/guides/auth/)

### Bài tập cuối

Chạy `python grpc_client.py summary A102 A102`. Hãy dự đoán hai bộ đếm trước khi chạy, rồi xem vòng lặp trong `Summarize`. Nếu yêu cầu đổi thành “đếm số **đơn khác nhau** đã giao”, server cần nhớ những mã nào, và bộ nhớ tăng theo đại lượng nào?
