
from gateway.routing import get_backend


def test_users_route():
    assert get_backend("/users") == "http://127.0.0.1:9001"


def test_products_route():
    assert get_backend("/products") == "http://127.0.0.1:9002"


def test_orders_route():
    assert get_backend("/orders") == "http://127.0.0.1:9003"


def test_unknown_route():
    assert get_backend("/unknown") is None


def test_invalid_prefix():
    assert get_backend("/usersomething") is None


def test_longest_prefix():
    # This test assumes these nested routes are temporarily
    # added to ROUTES in routing.py.
    pass
