
from fastapi import FastAPI

app = FastAPI(title="Order Service")


@app.get("/orders")
def get_orders():
    return {
        "service": "Order Service",
        "orders": [
            {"id": 101, "product": "Laptop"},
            {"id": 102, "product": "Phone"}
        ]
    }


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    return {
        "service": "Order Service",
        "order": {
            "id": order_id,
            "status": "processing"
        }
    }
