import math

import redis.asyncio as redis


# Token Bucket configuration
CAPACITY = 10
REFILL_RATE = 1.0  # tokens per second
REQUEST_COST = 1


# Redis Lua script
TOKEN_BUCKET_SCRIPT = """
-- KEYS[1] = user's bucket key
-- ARGV[1] = bucket capacity
-- ARGV[2] = refill rate (tokens per second)
-- ARGV[3] = request cost

local key = KEYS[1]

local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local request_cost = tonumber(ARGV[3])

-- Get current time from Redis (milliseconds)
local time = redis.call("TIME")
local now = tonumber(time[1]) * 1000
            + math.floor(tonumber(time[2]) / 1000)

-- Read existing bucket state
local tokens = tonumber(redis.call("HGET", key, "tokens"))
local last_refill = tonumber(redis.call("HGET", key, "last_refill"))

-- Initialize bucket for a new user
if tokens == nil then
    tokens = capacity
    last_refill = now
end

-- Calculate elapsed time
local elapsed = math.max(0, now - last_refill)

-- Calculate tokens to refill
local new_tokens = (elapsed / 1000) * refill_rate

-- Refill bucket, but never exceed capacity
tokens = math.min(capacity, tokens + new_tokens)

-- Update refill timestamp
last_refill = now

local allowed = 0
local retry_after = 0

-- Check whether the request can consume a token
if tokens >= request_cost then
    tokens = tokens - request_cost
    allowed = 1
else
    retry_after = math.ceil(
        ((request_cost - tokens) / refill_rate) * 1000
    )
end

-- Save updated state
redis.call(
    "HSET",
    key,
    "tokens", tokens,
    "last_refill", last_refill
)

-- Expire inactive bucket eventually
local expiration = math.max(
    60000,
    math.ceil((capacity / refill_rate) * 2000)
)

redis.call("PEXPIRE", key, expiration)

-- Return decision and remaining tokens
return {
    allowed,
    tokens,
    retry_after
}
"""


class RateLimiter:

    def __init__(self, redis_url="redis://localhost:6379/0"):

        self.redis = redis.from_url(
            redis_url,
            decode_responses=True
        )

        # Register the Lua script with Redis
        self.script = self.redis.register_script(
            TOKEN_BUCKET_SCRIPT
        )

    async def allow_request(self, user_id: str):

        key = f"ratelimit:{user_id}"

        result = await self.script(
            keys=[key],
            args=[
                CAPACITY,
                REFILL_RATE,
                REQUEST_COST
            ]
        )

        allowed = int(result[0])
        remaining = float(result[1])
        retry_after_ms = int(result[2])

        return {
            "allowed": bool(allowed),
            "remaining": remaining,
            "retry_after": math.ceil(retry_after_ms / 1000)
        }

    async def close(self):
        await self.redis.aclose()
