import os
import threading
from typing import Any, Dict, Optional


class SingletonMeta(type):
    """
    A thread-safe metaclass for creating Singleton classes.
    
    Why a Metaclass? In Python, `type` is the metaclass for all classes.
    When you call `MyClass()`, Python actually invokes `MyClass.__class__.__call__`,
    which is this metaclass's `__call__` method. By overriding it, we intercept
    the instantiation completely and prevent `__init__` from running multiple times.
    """
    _instances: Dict[Any, Any] = {}
    
    # A lock object to synchronize threads during the first instantiation.
    _lock: threading.Lock = threading.Lock()

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        # Step 1: The Fast Path (No lock needed if instance already exists)
        if cls not in cls._instances:
            
            # Step 2: Acquire the lock. Only one thread can enter this block at a time.
            with cls._lock:
                
                # Step 3: Double-Check inside the lock!
                # Another thread might have created the instance while we waited for the lock.
                if cls not in cls._instances:
                    # super().__call__ creates the instance AND runs its __init__ method
                    instance = super().__call__(*args, **kwargs)
                    cls._instances[cls] = instance
                    
        return cls._instances[cls]

class AppConfigManager(metaclass=SingletonMeta):
    """
    Centralized Configuration Manager for the application. This class ensures that only one instance exists."""
    def __init__(self, env: str = "production") -> None:
        print(f"[System] Initializing AppConfigManager for {env} environment.")
        self._env = env
        self._config_data: Dict[str, Any] = {}
        self._load_and_validate_config()

    def _load_and_validate_config(self) -> None:
        """Simulates loading and validating configuration data based on the environment."""
        # Simulating loading the configuration from environment variables or a config file.
        self._config_data = {
            "DB_HOST" : os.getenv("DB_HOST", "localhost"),
            "DB_PORT" : int(os.getenv("DB_PORT", 5432)),
            "MAX_CONNECTIONS" : int(os.getenv("MAX_CONNECTIONS", 10)),
            "FEATURE_X_ENABLED" : True
        }
        # In production, validate the schema here 
        if not self._config_data["DB_HOST"]:
            raise ValueError("DB_HOST cannot be empty.")

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        """Retrieve a configuration value by key, with an optional default."""
        return self._config_data.get(key, default)
    def reload(self) -> None:
        """Reloads the configuration data, useful for dynamic updates."""
        with SingletonMeta._lock:
            print("[System] Reloading configuration data.")
            self._load_and_validate_config()

if __name__ == "__main__":
    # Component A (e.g., Database Module) requests config
    config_a = AppConfigManager(env="production")
    print(f"DB Host from A: {config_a.get('DB_HOST')}")

    # Component B (e.g., Authentication Module) requests config later
    # Note: Even if we pass env="staging", it is ignored because the instance already exists!
    config_b = AppConfigManager(env="staging")
    
    # Verify both variables point to the exact same memory address
    print(f"Are config_a and config_b the same object? {config_a is config_b}")
        
