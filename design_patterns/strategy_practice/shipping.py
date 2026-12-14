from abc import ABC, abstractmethod
from dataclasses import dataclass


class ShippingNotEligibleError(ValueError):
    """Raised when a shipment does not meet a strategy's eligibility rules."""


@dataclass(frozen=True)
class Shipment:
    weight_kg: float
    distance_km: float
    order_total: float
    is_fragile: bool = False

    def __post_init__(self) -> None:
        if self.weight_kg <= 0 or self.distance_km < 0 or self.order_total < 0:
            raise ValueError("Weight must be positive; distance and total must be non-negative.")


class ShippingStrategy(ABC):
    @abstractmethod
    def calculate_cost(self, shipment: Shipment) -> float:
        ...


class StandardShipping(ShippingStrategy):
    def __init__(self, base_fee: float = 10.0, per_kg_rate: float = 1.0) -> None:
        self.base_fee = base_fee
        self.per_kg_rate = per_kg_rate

    def calculate_cost(self, shipment: Shipment) -> float:
        return round(self.base_fee + shipment.weight_kg * self.per_kg_rate, 2)


class ExpressShipping(ShippingStrategy):
    def __init__(
        self,
        base_fee: float = 20.0,
        per_kg_rate: float = 1.0,
        per_km_rate: float = 0.4,
    ) -> None:
        self.base_fee = base_fee
        self.per_kg_rate = per_kg_rate
        self.per_km_rate = per_km_rate

    def calculate_cost(self, shipment: Shipment) -> float:
        cost = (
            self.base_fee
            + shipment.weight_kg * self.per_kg_rate
            + shipment.distance_km * self.per_km_rate
        )
        return round(cost, 2)


class SameDayShipping(ShippingStrategy):
    def __init__(
        self,
        flat_fee: float = 100.0,
        max_weight_kg: float = 15.0,
        max_distance_km: float = 30.0,
    ) -> None:
        self.flat_fee = flat_fee
        self.max_weight_kg = max_weight_kg
        self.max_distance_km = max_distance_km

    def calculate_cost(self, shipment: Shipment) -> float:
        if shipment.weight_kg > self.max_weight_kg or shipment.distance_km > self.max_distance_km:
            raise ShippingNotEligibleError("Exceeds same-day weight or distance limit.")
        return self.flat_fee


class FreeTierShipping(ShippingStrategy):
    def __init__(self, min_order_total: float = 100.0, max_weight_kg: float = 5.0) -> None:
        self.min_order_total = min_order_total
        self.max_weight_kg = max_weight_kg

    def calculate_cost(self, shipment: Shipment) -> float:
        if shipment.order_total < self.min_order_total or shipment.weight_kg > self.max_weight_kg:
            raise ShippingNotEligibleError("Order does not qualify for free tier.")
        return 0.0


class CheckoutSession:
    def __init__(self, shipment: Shipment, strategy: ShippingStrategy) -> None:
        self.shipment = shipment
        self._strategy = strategy

    def set_strategy(self, strategy: ShippingStrategy) -> None:
        self._strategy = strategy

    def get_shipping_cost(self) -> float:
        return self._strategy.calculate_cost(self.shipment)


if __name__ == "__main__":
    order = Shipment(weight_kg=4.5, distance_km=20, order_total=120.0)
    session = CheckoutSession(order, StandardShipping())
    print("Standard:", session.get_shipping_cost())

    session.set_strategy(FreeTierShipping())
    print("Free Tier:", session.get_shipping_cost())