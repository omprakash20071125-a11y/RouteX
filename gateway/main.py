
from contextlib import asynccontextmanager
from ratelimiter.limiter import RateLimiter
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import Response

from gateway.routing import get_backend


HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = httpx.AsyncClient(
        timeout=10.0,
        follow_redirects=False
    )
    app.state.rate_limiter = RateLimiter()

    yield
    await app.state.http_client.aclose()
    await app.state.rate_limiter.close()


app = FastAPI(lifespan=lifespan)


@app.api_route(
    "/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"]
)
async def reverse_proxy(path: str, request: Request):
    user_id = request.headers.get("X-User-ID", "test_user")

    rate_limiter = request.app.state.rate_limiter

    result = await rate_limiter.allow_request(user_id)

    if not result["allowed"]:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={
                "Retry-After": str(result["retry_after"])
            }
        )
    # 1. Extract the complete request path
    request_path = "/" + path

    # 2. Find the destination backend
    backend_url = get_backend(request_path)

    if backend_url is None:
        raise HTTPException(
            status_code=404,
            detail="No matching backend service found"
        )

    # 3. Construct the destination URL
    target_url = backend_url + request_path

    if request.url.query:
        target_url += "?" + request.url.query

    # 4. Read request body
    body = await request.body()

    # 5. Forward request headers
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in HOP_BY_HOP_HEADERS
        and key.lower() not in {"host", "content-length"}
    }

    try:
        client = request.app.state.http_client

        backend_response = await client.request(
            method=request.method,
            url=target_url,
            headers=headers,
            content=body
        )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Backend request timed out"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to backend"
        )

    # 6. Forward backend response
    response_headers = {
        key: value
        for key, value in backend_response.headers.items()
        if key.lower() not in HOP_BY_HOP_HEADERS
        and key.lower() != "content-length"
    }

    return Response(
        content=backend_response.content,
        status_code=backend_response.status_code,
        headers=response_headers
    )
