import argparse
import math
import sys

import grpc

import tracking_pb2 as pb
import tracking_pb2_grpc as rpc


def print_state(state):
    print(state.order_id, state.status, flush=True)


def main():
    parser = argparse.ArgumentParser(description="Call the order tracking service.")
    parser.add_argument("method", choices=("get", "track", "summary", "live"))
    parser.add_argument("order_ids", nargs="*")
    parser.add_argument("--timeout", type=float, default=3.0, help="RPC deadline in seconds")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a positive finite number")
    if args.method in ("get", "track") and len(args.order_ids) != 1:
        parser.error("get and track require exactly one order ID")

    with grpc.insecure_channel("127.0.0.1:50051") as channel:
        stub = rpc.OrderTrackingStub(channel)
        keys = (pb.OrderKey(order_id=order_id) for order_id in args.order_ids)
        try:
            if args.method == "get":
                print_state(stub.GetOrder(next(keys), timeout=args.timeout))
            elif args.method == "summary":
                summary = stub.Summarize(keys, timeout=args.timeout)
                print(f"checked={summary.checked} delivered={summary.delivered}")
            else:
                if args.method == "track":
                    responses = stub.TrackOrder(next(keys), timeout=args.timeout)
                else:
                    responses = stub.LookupLive(keys, timeout=args.timeout)
                for state in responses:
                    print_state(state)
        except grpc.RpcError as error:
            sys.exit(f"{error.code().name}: {error.details()}")


if __name__ == "__main__":
    main()
