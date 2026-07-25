# CREATIONAL PATTERNS
> + **Threads** - Threads are the individual lightweight processes that runs on shared resources under a process.
> + **Race Condition** - When two or more threads aquire a resource at the same time and the final outcome depends on the unpredictable order in which the operations execute.
## 1. Singleton Pattern
The singleton pattern guarentees that a class has only one instance throughout the application's lifecycle and provides a single, point of access to it. It centralizes object creation and encapsulates the lifecycle management of that resource.

In Python, you have three different ways to handle singletons:
+ ##### Module level Singleton:
    The imported files are executed only once when they are imported into the program. The python interpretor catches the imported modules into*sys.modules*.
    > example : db_pool = DatabasePool() inside database.py. Any other file that calls from database import db_pool gets the exact same object in memory. No classes or boilerplate required!
+ ##### Metaclass Approach:
    If you are building an OOP framework where clients expect to instantiate a class directly via pool = DatabasePool(), or you need inheritance hierarchy control, overriding __new__ directly in the class has a nasty trap: Python will run __init__ every single time you call MyClass(), even if __new__ returns an existing instance!
+ ##### The Anti-Pattern:
    Blindly writing def get_instance(): in Python is an anti-pattern that signals to an interviewer that you write Java code in syntax-highlighted Python files.

Here is a thread-safe Singleton Implementation via a Metaclass using *Double-Checked Locking*.

```python
import threading
from typing import Any, Dict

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
```
Why Double-Checked Locking?Acquiring a lock is computationally expensive. We check if the instance exists before acquiring the lock (fast path). Only if it doesn't exist do we lock the thread and check again (in case another thread slipped in while we were waiting for the lock).