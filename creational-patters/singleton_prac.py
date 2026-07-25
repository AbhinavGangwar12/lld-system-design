import os 
import threading
from typing import Dict, Any, Optional

class SingletonMeta(type):
    _cls = {}
    _lock : threading.Lock = threading.Lock()
    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        if cls not in cls._cls:
            with cls._lock:
                if cls not in cls._cls:
                    instance = super().__call__(*args, **kwargs)
                    cls._cls[cls] = instance
        return cls._cls[cls]

class MetricsCollector(metaclass=SingletonMeta):
    def __init__(self, env: str = "production") -> None:
        print(f"[System] Initializing MetricsCollector for {env} environment.")
        self._env = env
        # Dynamic storage: { "/login": {"requests": 5, "errors": 1}, ... }
        self._metrics: Dict[str, Dict[str, int]] = {}
        # Dedicated operational lock for mutating _metrics, separate from SingletonMeta._lock
        self._lock = threading.Lock()

    def record_request(self, endpoint: str, is_error: bool = False) -> None:
        """Safely increment request and error counts for any endpoint."""
        with self._lock:
            if endpoint not in self._metrics:
                self._metrics[endpoint] = {"request_count": 0, "error_count": 0}
            
            self._metrics[endpoint]["request_count"] += 1
            if is_error:
                self._metrics[endpoint]["error_count"] += 1

    def get_metrics(self) -> Dict[str, Any]:
        """Return a thread-safe snapshot of current metrics."""
        with self._lock:
            # Return a shallow copy or deepcopy so client mutations don't corrupt state
            return {
                "environment": self._env,
                "data": {ep: dict(counts) for ep, counts in self._metrics.items()}
            }

if __name__ == "__main__":
    # Example usage
    metrics_collector = MetricsCollector(env="staging")
    metrics_collector.record_request("/login/checkout", is_error=False)
    metrics_collector.record_request("/login/checkout", is_error=True)
    
    print(metrics_collector.get_metrics())