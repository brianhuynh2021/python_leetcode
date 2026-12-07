import argparse
import sys
from xmlrpc.client import Fault, ProtocolError, ServerProxy


def main():
    parser = argparse.ArgumentParser(description="Look up one order using XML-RPC.")
    parser.add_argument("order_id", nargs="?", default="A101")
    args = parser.parse_args()
    try:
        with ServerProxy("http://127.0.0.1:8000/RPC2") as proxy:
            order = proxy.orders.get(args.order_id)
        print(order["order_id"], order["status"])
    except Fault as error:
        sys.exit(f"Fault {error.faultCode}: {error.faultString}")
    except (OSError, ProtocolError) as error:
        sys.exit(f"Connection failed: {error}")


if __name__ == "__main__":
    main()
