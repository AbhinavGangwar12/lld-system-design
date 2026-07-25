from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class NotificationChannel(ABC):
    @abstractmethod
    def send_message(self, recipient:str, message:str) -> None:
        """Send a message to the recipient."""
        pass

class EEmailNotificationChannel(NotificationChannel):
    def __init__(self, smtp_server: str)->None:
        self.smtp_server = smtp_server
        print(f"[Email] Initialized with SMTP server: {smtp_server}")
    def send_message(self, recipient: str, message: str) -> None:
        print(f"[Email] Sending to {recipient}: {message}")

class SMSNotificationChannel(NotificationChannel):
    def __init__(self, telecom_provider: str) -> None:
        self.telecom_provider = telecom_provider
        print(f"[SMS] Initialized with Telecom Provider: {telecom_provider}")

    def send_message(self, recipient: str, message: str) -> None:
        print(f"[SMS] Sending to {recipient}: {message}")


class SlackNotificationChannel(NotificationChannel):
    def __init__(self, workspace_url: str) -> None:
        self.workspace_url = workspace_url
        print(f"[Slack] Initialized with Workspace URL: {workspace_url}")
    
    def send_message(self, recipient: str, message: str) -> None:
        print(f"[Slack] Sending to {recipient}: {message}")

class UnsupportedChannelError(Exception):
    """Raised when a client requests an unregistered notification channel."""
    pass

class NotificationFactory:
    # Store the CLASS TYPE (Type[NotificationChannel]), not an instance!
    _registry: Dict[str, Type[NotificationChannel]] = {}

    @classmethod
    def register_channel(cls, channel_type: str, channel_class: Type[NotificationChannel]) -> None:
        """Register a class reference in the factory registry."""
        cls._registry[channel_type.lower()] = channel_class
        print(f"[Factory] Registered class for channel: {channel_type}")

    @classmethod
    def create_channel(cls, channel_type: str, **kwargs: Any) -> NotificationChannel:
        """The true Factory Method: Instantiates a NEW channel with client-provided config."""
        key = channel_type.lower()
        if key not in cls._registry:
            raise UnsupportedChannelError(
                f"Channel '{channel_type}' is not supported. Available: {list(cls._registry.keys())}"
            )
        
        # Grab the class from the registry and instantiate it dynamically with kwargs!
        channel_class = cls._registry[key]
        return channel_class(**kwargs)


if __name__ == "__main__":
    # Registering channels
    NotificationFactory.register_channel("email", EEmailNotificationChannel(smtp_server="smtp.example.com"))
    NotificationFactory.register_channel("sms", SMSNotificationChannel(telecom_provider="Verizon"))
    NotificationFactory.register_channel("slack", SlackNotificationChannel(workspace_url="https://workspace.slack.com"))

    # Using the factory to get channels and send messages
    email_channel = NotificationFactory.get_channel("email")
    email_channel.send_message("user@example.com", "Hello, this is an email message!")