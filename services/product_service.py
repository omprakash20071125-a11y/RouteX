
from fastapi import FastAPI

app = FastAPI(title="Product Service")


@app.get("/products")
def get_products():
    return {
        "service": "Product Service",
        "products": [
            {"id": 1, "name": "Laptop", "price": 75000},
            {"id": 2, "name": "Phone", "price": 35000}
        ]
    }


@app.get("/products/{product_id}")
def get_product(product_id: int):
    return {
        "service": "Product Service",
        "product": {
            "id": product_id,
            "name": "Example Product"
        }
    }
