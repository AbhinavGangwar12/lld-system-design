# CREATIONAL PATTERNS
> + **Threads** - Threads are the individual lightweight processes that runs on shared resources under a process.
> + **Race Condition** - When two or more threads aquire a resource at the same time and the final outcome depends on the unpredictable order in which the operations execute.
## 1. Singleton Pattern
The singleton pattern guarentees that a class has only one instance throughout the application's lifecycle and provides a single, point of access to it. It centralizes object creation and encapsulates the lifecycle management of that resource.

In Python, you have three different ways to handle singletons:
+ ##### Module level Singleton:
    The imported files are executed only once when they are imported into the program. The python interpretor catches the imported modules into*sys.modules*.
    > *example : db_pool = DatabasePool() inside database.py. Any other file that calls from database import db_pool gets the exact same object in memory. No classes or boilerplate required!*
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

## 2. The Factory Method
As the system grows, using concrete classnames tightly couples you high-level business logic to low-level implementation details

> *The Problem: Imagine your application needs to store user uploads. You start by hardcoding AWS S3 client instantiations throughout your codebase. Six months later, the CTO decides to migrate to Google Cloud Storage (GCS) or Azure. You now have to hunt down and replace every S3StorageClient() call across dozens of files, violating the Open/Closed Principle (code should be open for extension, closed for modification).*

The Factory method defines an interface for creating an object, but lets subclasses alter the type of objects that will be created.
It encapsulates the instantiation logic, allowing client code to interact with the abstract interfaces rather than concrete class names.

There are two ways to implement it:
+   ##### The Registry / Dictionary Map:
    Since classes can be stored as values in a dictionary, a factory method can simply look up the target class in a dictionary and invoke it: FACTORIES["s3"](config).
+   ##### Abstract Base Classes (abc.ABC):
    We still enforce strict contracts on the products being created using Python's abc module, ensuring that no matter what concrete class the factory spits out, the client code can interact with it uniformly.

```python
from abc import ABC, abstractmethod
from typing import Dict, Type, Any

# ==========================================
# 1. The Abstract Product Interface
# ==========================================
class CloudStorageService(ABC):
    """Abstract Base Class defining the contract for all cloud storage providers."""
    
    @abstractmethod
    def upload_file(self, file_name: str, content: bytes) -> str:
        """Upload a file and return its remote URI."""
        pass

    @abstractmethod
    def delete_file(self, file_name: str) -> bool:
        """Delete a file from remote storage."""
        pass


# ==========================================
# 2. Concrete Products
# ==========================================
class AWS3Service(CloudStorageService):
    def __init__(self, bucket_name: str) -> None:
        self.bucket_name = bucket_name

    def upload_file(self, file_name: str, content: bytes) -> str:
        # Simulate AWS S3 upload logic
        print(f"[AWS S3] Uploading {len(content)} bytes to bucket '{self.bucket_name}'...")
        return f"s3://{self.bucket_name}/{file_name}"

    def delete_file(self, file_name: str) -> bool:
        print(f"[AWS S3] Deleting '{file_name}' from bucket '{self.bucket_name}'.")
        return True


class GoogleCloudStorageService(CloudStorageService):
    def __init__(self, project_id: str) -> None:
        self.project_id = project_id

    def upload_file(self, file_name: str, content: bytes) -> str:
        # Simulate GCS upload logic
        print(f"[GCS] Uploading {len(content)} bytes to project '{self.project_id}'...")
        return f"gs://{self.project_id}/{file_name}"

    def delete_file(self, file_name: str) -> bool:
        print(f"[GCS] Deleting '{file_name}' from project '{self.project_id}'.")
        return True


# ==========================================
# 3. The Pythonic Factory Method (With Registry)
# ==========================================
class CloudStorageFactory:
    """
    Factory class responsible for instantiating concrete storage services.
    Uses a dynamic registry to allow extension without modifying existing code.
    """
    _registry: Dict[str, Type[CloudStorageService]] = {}

    @classmethod
    def register_provider(cls, provider_name: str, service_class: Type[CloudStorageService]) -> None:
        """Register a new storage provider at runtime."""
        cls._registry[provider_name.lower()] = service_class

    @classmethod
    def create_storage(cls, provider_name: str, **kwargs: Any) -> CloudStorageService:
        """
        The Factory Method. Instantiates and returns the requested service.
        """
        provider_key = provider_name.lower()
        if provider_key not in cls._registry:
            registered = ", ".join(cls._registry.keys())
            raise ValueError(f"Unknown provider '{provider_name}'. Available providers: [{registered}]")
        
        # Fetch the class from registry and instantiate it with provided keyword arguments
        service_class = cls._registry[provider_key]
        return service_class(**kwargs)

# Bootstrap the default providers
CloudStorageFactory.register_provider("aws", AWS3Service)
CloudStorageFactory.register_provider("gcp", GoogleCloudStorageService)
```

##### Cautions:
+ If used recklessly for trivial object instantiation, you end up with dozens of tiny factory classes or registry boilerplate that adds structural complexity without adding real architectural value.
+ Because factory parameters are often dynamically passed (like **kwargs in our example), a typo in the client configuration can lead to runtime TypeError exceptions during instantiation if the arguments don't match the concrete class constructor.

## 3. The Abstract Factory Method
While the *factory method* focuses on creating a single product, the **Abstract Factory Method** is responsible for creating families of related/dependent products without specifying their concrete classes.
> The Problem: Imagine you are building a Multi-Cloud Infrastructure-as-Code (IaC) deployment engine. A complete cloud environment requires a family of components that must work together: a Virtual Private Cloud (VPC), a Compute Engine, and Object Storage. If a developer accidentally provisions an AWS EC2 compute instance and attempts to attach it to a Google Cloud VPC network using AWS IAM roles, your deployment will catastrophically fail. The components are interdependent—they must belong to the same family (e.g., all AWS, or all GCP).
The Intent: The Abstract Factory pattern provides an interface that groups together a suite of individual factory methods, where each method creates one product of the family. By swapping the factory implementation, you guarantee that the entire suite of generated objects is compatible.

```python
from abc import ABC, abstractmethod
from typing import Type

# ==========================================
# 1. Abstract Products (The Family of Components)
# ==========================================
class VirtualMachine(ABC):
    @abstractmethod
    def start(self) -> None:
        pass

class ObjectStore(ABC):
    @abstractmethod
    def store(self, object_name: str, data: bytes) -> str:
        pass


# ==========================================
# 2. Concrete Product Families (AWS Family vs GCP Family)
# ==========================================
# --- AWS Family ---
class EC2Instance(VirtualMachine):
    def __init__(self, instance_type: str) -> None:
        self.instance_type = instance_type

    def start(self) -> None:
        print(f"[AWS] Booting EC2 VM ({self.instance_type}) inside AWS VPC...")

class S3Bucket(ObjectStore):
    def __init__(self, bucket_name: str) -> None:
        self.bucket_name = bucket_name

    def store(self, object_name: str, data: bytes) -> str:
        print(f"[AWS] Writing {len(data)} bytes to S3 Bucket '{self.bucket_name}'...")
        return f"arn:aws:s3:::{self.bucket_name}/{object_name}"

# --- GCP Family ---
class ComputeEngineVM(VirtualMachine):
    def __init__(self, machine_type: str) -> None:
        self.machine_type = machine_type

    def start(self) -> None:
        print(f"[GCP] Booting Compute Engine VM ({self.machine_type}) inside GCP VPC...")

class CloudStorageBucket(ObjectStore):
    def __init__(self, bucket_name: str) -> None:
        self.bucket_name = bucket_name

    def store(self, object_name: str, data: bytes) -> str:
        print(f"[GCP] Writing {len(data)} bytes to GCS Bucket '{self.bucket_name}'...")
        return f"gs://{self.bucket_name}/{object_name}"


# ==========================================
# 3. The Abstract Factory Interface
# ==========================================
class CloudStackFactory(ABC):
    """
    The Abstract Factory interface guarantees that any subclass will provide
    the complete family of required cloud resources.
    """
    @abstractmethod
    def create_virtual_machine(self, config_param: str) -> VirtualMachine:
        pass

    @abstractmethod
    def create_object_store(self, config_param: str) -> ObjectStore:
        pass


# ==========================================
# 4. Concrete Factories
# ==========================================
class AWSStackFactory(CloudStackFactory):
    def create_virtual_machine(self, config_param: str) -> VirtualMachine:
        return EC2Instance(instance_type=config_param)

    def create_object_store(self, config_param: str) -> ObjectStore:
        return S3Bucket(bucket_name=config_param)


class GCPStackFactory(CloudStackFactory):
    def create_virtual_machine(self, config_param: str) -> VirtualMachine:
        return ComputeEngineVM(machine_type=config_param)

    def create_object_store(self, config_param: str) -> ObjectStore:
        return CloudStorageBucket(bucket_name=config_param)
```

## 4. The Builder Pattern
Imagine you are building a system that needs to configure and create HTTP requests.Each request can contain a mix of required and optional fields.
+ URL (required)
+ HTTP verb (required)
+ Headers (optinal)
+ Query Parameters (optional)
+ Request Body (optional)
+ Timeout (optional)

It seems managable at first glance, but as the optional paramters increases so does the complexity.

**A Naive Approach**
Telescoping constructors (Constructor Overloading)
```python 
class HttpRequestTelescoping:
    def __init__(self, url, method='GET', headers=None, query_params=None, body=None, timeout=30000):
        self.url = url
        self.method = method
        self.headers = headers
        self.query_params = query_params
        self.body = body
        self.timeout = timeout

        print(
            f"HttpRequest creater: URL={self.url}, Method={self.method}, Headers={self.headers}, Query Parameters={self.query_params}, Body={self.body}, Timeout={self.timeout}"
        )
    # Optional : add getters and setters
```
What's wrong with this approach ?
1. Multiple Parameters of the same type makes it easy to accidentally swap the arguments. Code is difficult to understand at the glance, because most the items are null.
2. Error prone as the client has to pass null to the objects which they don't want to set, it makes this approach more error prone.
3. Inflexible because if I don't want to set param 3 and 4, but still i have to pass null for those 3 and 4 as the arguments making the code inflexible.

```The Builder Pattern```
It separates the construction of a complex object from it's representation, following the same construction process to create different configurations.

Main components:
+ Step-by-step construction: Instead of passing everything all at once to the constructor, we set each field throught individual method calls.We can call the methods for the fields needed.
+ Fluent interface: Each setter returns a builder itself, allowing us to chain the calls into a single readable expression that ends with *.build()*

```before```
```python
req = HttpRequest(url, method, headers, None, None, 30000)
```
```after```
```python
req = (HttpRequest.Buider(url).method("POST").add_header('key','value').build())
```
***Check the builder code implementation in builder.py file***

What we achieved ? 
1. No Telescoping constructors or null arguments.
2. Readable, flexible and self-documenting code.
3. Immutable ie once built the HttpRequest cannot be modified therefore threadsafe

**The Director Pattern** - It provides pre-defined builder logic to build the objects in one statement.Helpful when we need to create the builder objects multiple times in the code. It sits on the builder.
> **DIRECTOR ---> BUILDER ---> (STEP1, STEP2, STEP3 ...)**

## 5. Prototype Pattern
This pattern provides a way to create objects from the pre-defined objects. Used when object creation is an expensive operation.
- The cloned object can modify only selected properties, eliminating the unnecessary changes to the original object.
- This approach saves time and system resources.
- The *clone()* is a simple way to implement this method.
> Example: Consider a game character system where creating a character involves loading graphics, skills and configuratoins.
```mermaid
classDiagram
    class Character {
        - String name
        - String weapon
        - int level
        + Character clone()
    }

    class Warrior {
        + Character clone()
    }

    class Mage {
        + Character clone()
    }

    class Archer {
        + Character clone()
    }
    class Extends


    Extends <|-- Warrior
    Extends <|-- Mage
    Extends <|-- Archer
    Character <|-- Extends
```
**Features**
- Reduces the need for expensive object initialization
- Uses a clone() method to duplicate objects
- Allows modification of selected properties after cloning

**Prototype Interface**
```python
from abc import ABC, abstractmethod
class Shape(ABC):
    @abstractmethod
    def clone(self):
        """Make a copy of itself"""
        pass
    @abstractmethod
    def draw(self):
        pass
```
**Concrete Prototype**
```python
from abc import ABC, abstractmethod
class Shape(ABC):
    @abstractmethod
    def clone(self):
        """Make a copy of itself"""
        pass
    @abstractmethod
    def draw(self):
        pass
class Circle(Shape):
    def __init__(self, color):
        self.color = color
    def clone(self):
        return Circle(self.color)
    def draw(self):
        print(f"Drawing a {self.color} colored circle.")
```
**Client (ShapeClient)**
Uses the prototype to create new shape objects
```python
from copy import copy
class Shape:
    def clone(self):
        return copy(self)

class ShapeClient(Shape):
    def __init__(self, shape_prototype):
        self.shape_prototype = shape_prototype
    def create_shape(self):
        return self.shape_prototype.clone()

```

**Disadvantages**
- Cloning complex objects can be difficult.
- Deep copy implementation can be complicated.
- Requires careful handling of references to avoid shared state issues.
- Every class must implement cloning logic properly.


