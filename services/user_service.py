
from fastapi import FastAPI

app = FastAPI(title="User Service")


@app.get("/users")
def get_users():
    return {
        "service": "User Service",
        "users": [
            {"id": 1, "name": "Aman"},
            {"id": 2, "name": "Rahul"}
        ]
    }


@app.get("/users/{user_id}")
def get_user(user_id: int):
    return {
        "service": "User Service",
        "user": {
            "id": user_id,
            "name": "Example User"
        }
    }
