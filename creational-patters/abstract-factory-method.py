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


class InfrastructureDeployer:
    """
    Client code that deploys an entire infrastructure stack.
    It is completely decoupled from AWS or GCP specifics.
    """
    def __init__(self, factory: CloudStackFactory) -> None:
        # We hold a reference to the abstract factory, not concrete classes
        self.factory = factory

    def deploy_environment(self, vm_config: str, storage_config: str) -> None:
        print("\n--- Starting Infrastructure Deployment ---")
        # Step 1: Provision Storage
        storage = self.factory.create_object_store(storage_config)
        uri = storage.store("bootstrap.sh", b"echo 'Hello World'")
        
        # Step 2: Provision Compute
        vm = self.factory.create_virtual_machine(vm_config)
        vm.start()
        print(f"--- Environment Deployed Successfully! Storage Root: {uri} ---")


# ==========================================
# Client Execution
# ==========================================
if __name__ == "__main__":
    # Deploying to AWS
    aws_deployer = InfrastructureDeployer(factory=AWSStackFactory())
    aws_deployer.deploy_environment(vm_config="t3.large", storage_config="prod-app-logs")

    # Swapping to GCP requires zero code changes inside InfrastructureDeployer!
    gcp_deployer = InfrastructureDeployer(factory=GCPStackFactory())
    gcp_deployer.deploy_environment(vm_config="n2-standard-4", storage_config="prod-app-logs-gcp")