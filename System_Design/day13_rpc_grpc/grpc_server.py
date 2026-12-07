import threading
from concurrent import futures

import grpc

import tracking_pb2 as pb
import tracking_pb2_grpc as rpc
from orders import history_for


def read_history(request, context):
    try:
        return history_for(request.order_id)
    except ValueError as error:
        context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(error))
    except KeyError:
        context.abort(grpc.StatusCode.NOT_FOUND, f"Unknown order: {request.order_id}")


class OrderTracking(rpc.OrderTrackingServicer):
    def GetOrder(self, request, context):
        history = read_history(request, context)
        return pb.OrderState(order_id=request.order_id, status=history[-1])

    def TrackOrder(self, request, context):
        history = read_history(request, context)
        finished = threading.Event()
        if not context.add_callback(finished.set):
            return
        for index, status in enumerate(history):
            # Replay one snapshot every 250 ms. Cancellation interrupts the wait.
            if index and finished.wait(0.25):
                return
            if not context.is_active():
                return
            yield pb.OrderState(order_id=request.order_id, status=status)

    def Summarize(self, request_iterator, context):
        checked = delivered = 0
        for request in request_iterator:
            history = read_history(request, context)
            checked += 1
            if history[-1] == "DELIVERED":
                delivered += 1
        return pb.Summary(checked=checked, delivered=delivered)

    def LookupLive(self, request_iterator, context):
        for request in request_iterator:
            yield self.GetOrder(request, context)


if __name__ == "__main__":
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    rpc.add_OrderTrackingServicer_to_server(OrderTracking(), server)
    server.add_insecure_port("127.0.0.1:50051")
    server.start()
    print("gRPC listening on 127.0.0.1:50051", flush=True)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        pass
    finally:
        server.stop(grace=1).wait()
