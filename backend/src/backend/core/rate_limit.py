import time
from collections import defaultdict, deque

from fastapi import HTTPException, status

# In-memory sliding window store: { user_id: deque([timestamps...]) }
_USER_REQUESTS: dict[str, deque[float]] = defaultdict(deque)


# Limit how many chat requests a user can send within a time window
def enforce_rate_limit(
    user_id: str,
    max_requests: int = 20,
    window_seconds: int = 60,
) -> None:
    now = time.time()
    timestamps = _USER_REQUESTS[user_id]

    # Remove timestamps older than the window
    while timestamps and (now - timestamps[0]) > window_seconds:
        timestamps.popleft()

    if len(timestamps) >= max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Max {max_requests} messages per {window_seconds}s.",
        )

    timestamps.append(now)
