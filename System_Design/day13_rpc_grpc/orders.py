"""Read-only order history shared by the XML-RPC and gRPC servers."""

HISTORY = {
    "A101": ("CREATED", "PACKED", "SHIPPED"),
    "A102": ("CREATED", "PACKED", "SHIPPED", "DELIVERED"),
    "A103": ("CREATED",),
}


def history_for(order_id: str) -> tuple[str, ...]:
    if not isinstance(order_id, str) or not order_id.strip():
        raise ValueError("order_id must be a non-empty string")
    if order_id not in HISTORY:
        raise KeyError(order_id)
    return HISTORY[order_id]
