from xmlrpc.client import Fault
from xmlrpc.server import SimpleXMLRPCServer

from orders import history_for


def get_order(order_id):
    try:
        history = history_for(order_id)
    except ValueError as error:
        raise Fault(400, str(error)) from error
    except KeyError as error:
        raise Fault(404, f"Unknown order: {order_id}") from error
    return {"order_id": order_id, "status": history[-1]}


if __name__ == "__main__":
    with SimpleXMLRPCServer(("127.0.0.1", 8000)) as server:
        server.register_function(get_order, "orders.get")
        print("XML-RPC listening on http://127.0.0.1:8000/RPC2", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
