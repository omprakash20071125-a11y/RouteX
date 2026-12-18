
ROUTES = {
    "/users": "http://127.0.0.1:9001",
    "/products": "http://127.0.0.1:9002",
    "/orders": "http://127.0.0.1:9003"
}


def get_backend(path: str):

    matching_routes = [
        prefix
        for prefix in ROUTES
        if path == prefix or path.startswith(prefix + "/")
    ]

    if not matching_routes:
        return None

    # Select the longest matching prefix
    best_match = max(matching_routes, key=len)

    return ROUTES[best_match]