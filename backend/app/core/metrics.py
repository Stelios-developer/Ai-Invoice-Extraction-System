"""Lightweight in-process Prometheus-compatible metrics.

No external dependencies. Exposes:
  - http_requests_total{method, endpoint, status}
  - http_request_duration_seconds{method, endpoint}  (sum + count for avg)
  - invoice_uploads_total{status}          (success | error)
  - extraction_confidence_bucket{le}       (histogram: 0-.25, .5, .75, .9, 1.0)
  - app_info{version, environment}

Usage:
    from app.core.metrics import metrics
    metrics.inc_request("GET", "/api/invoices", 200, 0.042)
    metrics.inc_upload("success")
    metrics.observe_confidence(0.86)
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict
from typing import Dict


class _Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # {(method, endpoint, status_code): count}
        self._req_count: Dict[tuple, int] = defaultdict(int)
        # {(method, endpoint): (sum_seconds, count)}
        self._req_duration: Dict[tuple, list] = defaultdict(lambda: [0.0, 0])
        # {"success"|"error": count}
        self._uploads: Dict[str, int] = defaultdict(int)
        # {bucket_label: count}  (cumulative)
        self._conf_buckets: Dict[str, int] = {
            "0.25": 0, "0.50": 0, "0.75": 0, "0.90": 0, "1.00": 0, "+Inf": 0
        }
        self._conf_sum = 0.0
        self._conf_count = 0
        self._start_time = time.time()

    def inc_request(self, method: str, endpoint: str, status: int, duration: float) -> None:
        with self._lock:
            self._req_count[(method, endpoint, str(status))] += 1
            d = self._req_duration[(method, endpoint)]
            d[0] += duration
            d[1] += 1

    def inc_upload(self, status: str) -> None:
        with self._lock:
            self._uploads[status] += 1

    def observe_confidence(self, value: float) -> None:
        with self._lock:
            self._conf_sum += value
            self._conf_count += 1
            for le, label in ((0.25, "0.25"), (0.50, "0.50"), (0.75, "0.75"),
                               (0.90, "0.90"), (1.00, "1.00")):
                if value <= le:
                    self._conf_buckets[label] += 1
            self._conf_buckets["+Inf"] += 1

    def render(self, app_version: str = "1.0.0", environment: str = "development") -> str:
        lines: list[str] = []

        def w(*parts: str) -> None:
            lines.append(" ".join(parts))

        uptime = round(time.time() - self._start_time, 1)

        with self._lock:
            w("# HELP http_requests_total Total HTTP requests")
            w("# TYPE http_requests_total counter")
            for (method, endpoint, status), count in self._req_count.items():
                w(f'http_requests_total{{method="{method}",endpoint="{endpoint}",status="{status}"}} {count}')

            w("# HELP http_request_duration_seconds_sum Sum of request durations")
            w("# TYPE http_request_duration_seconds_sum gauge")
            for (method, endpoint), (total_s, cnt) in self._req_duration.items():
                w(f'http_request_duration_seconds_sum{{method="{method}",endpoint="{endpoint}"}} {total_s:.4f}')
                w(f'http_request_duration_seconds_count{{method="{method}",endpoint="{endpoint}"}} {cnt}')

            w("# HELP invoice_uploads_total Invoice upload attempts")
            w("# TYPE invoice_uploads_total counter")
            for status, count in self._uploads.items():
                w(f'invoice_uploads_total{{status="{status}"}} {count}')

            w("# HELP extraction_confidence_bucket Extraction confidence histogram")
            w("# TYPE extraction_confidence_bucket histogram")
            for le, count in self._conf_buckets.items():
                w(f'extraction_confidence_bucket{{le="{le}"}} {count}')
            w(f"extraction_confidence_sum {self._conf_sum:.4f}")
            w(f"extraction_confidence_count {self._conf_count}")

            w("# HELP app_info Application metadata")
            w("# TYPE app_info gauge")
            w(f'app_info{{version="{app_version}",environment="{environment}",'
              f'uptime_seconds="{uptime}"}} 1')

        return "\n".join(lines) + "\n"


metrics = _Metrics()
