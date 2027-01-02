import time

from fastapi import FastAPI, HTTPException, Query, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = FastAPI(title="EvoOps Demo App")


REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0),
)


@app.middleware("http")
async def track_metrics(request: Request, call_next):

    if request.url.path == "/metrics":
        return await call_next(request)

    start_time = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        duration = time.perf_counter() - start_time
        route = request.scope.get("route")
        endpoint = route.path if route else "unmatched"
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=endpoint,
            status=str(status_code),
        ).inc()
        REQUEST_LATENCY.labels(
            method=request.method,
            endpoint=endpoint,
        ).observe(duration)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/work")
def work(
    duration_ms: int = Query(default=50, ge=0, le=5000, description="CPU load duration in ms"),
    fail: bool = Query(default=False, description="Force a 500 error for alert testing"),
):
    if fail:
        raise HTTPException(status_code=500, detail="Simulated failure")


    end_time = time.perf_counter() + (duration_ms / 1000.0)
    counter = 0
    while time.perf_counter() < end_time:
        counter = (counter + 1) % 100000

    return {"status": "done", "duration_ms": duration_ms}


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
