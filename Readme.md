# GateFlow

A distributed API gateway built with Python, FastAPI, HTTPX, and Redis. GateFlow demonstrates reverse proxying, prefix-based routing, and distributed rate limiting with atomic Redis Lua scripts.

## Architecture

```text
                 Client
                   |
         +---------+---------+
         |                   |
     Gateway 1           Gateway 2
     :8000               :8001
         |                   |
         +---------+---------+
                   |
                 Redis
          (shared rate-limit state)
                   |
           Longest-prefix routing
                   |
      +------------+------------+
      |            |            |
 User Service  Product Service  Order Service
    :9001         :9002          :9003
```

**Request flow**

1. A gateway instance receives the request and reads the `X-User-ID` header.
2. A Redis Lua script atomically refills and updates the user's token bucket.
3. If the bucket is empty, the gateway returns `429 Too Many Requests` with a `Retry-After` header.
4. Otherwise, the gateway matches the route and forwards the request to the backend service.
5. The backend response is returned to the client.

## Features

- **Reverse proxy:** forwards GET, POST, PUT, PATCH, DELETE, OPTIONS, and HEAD requests, including query parameters, headers, and bodies. Handles upstream timeouts and connection errors.
- **Routing:** longest-prefix matching maps paths such as `/users`, `/products`, and `/orders` to their backend services.
- **Distributed rate limiting:** per-user token bucket (capacity 10, refill 1 token/second, cost 1 token) stored in a Redis Hash. Tokens are refilled lazily on each request.
- **Atomic execution:** the full refill, check, and consume cycle runs in a single Lua script, preventing race conditions across gateway instances. The script is cached via `EVALSHA`.
- **Multiple gateways:** all instances share the same Redis state, so limits apply globally per user.

## Tech Stack

Python, FastAPI, HTTPX, Redis (Lua scripting), pytest

## Project Structure

```text
gateflow/
├── gateway/        # main.py, routing.py
├── services/       # user, product, and order services
├── ratelimiter/    # limiter.py (token bucket + Lua script)
├── tests/          # test_routing.py, test_gateway.py
└── requirements.txt
```

## Getting Started

**Prerequisites:** Python 3.10+, Redis

```bash
git clone <YOUR_REPOSITORY_URL>
cd gateflow
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
redis-cli ping   # should return PONG
```

Start the backend services (separate terminals):

```bash
uvicorn services.user_service:app --port 9001
uvicorn services.product_service:app --port 9002
uvicorn services.order_service:app --port 9003
```

Start two gateway instances:

```bash
uvicorn gateway.main:app --port 8000
uvicorn gateway.main:app --port 8001
```

## Testing

Run the test suite:

```bash
python -m pytest -v
```

Verify rate limiting (the first 10 requests return `200`, then `429`):

```bash
for i in {1..12}; do
  curl -s -o /dev/null -w "%{http_code}\n" \
    http://localhost:8000/users -H "X-User-ID: test_user"
done
```

Verify distributed limiting by alternating requests between ports `8000` and `8001` with the same `X-User-ID`. The 11th request should return `429`. Inspect bucket state with:

```bash
redis-cli HGETALL ratelimit:<user_id>
```

## Limitations

GateFlow is an educational project. It does not yet include:

- Authentication and authorization (`X-User-ID` is for testing only and is not secure)
- Configurable per-user or per-route limits
- Persistent routing configuration
- Redis failure handling
- Request and response streaming
- Load testing, metrics, and observability
- High-availability deployment
