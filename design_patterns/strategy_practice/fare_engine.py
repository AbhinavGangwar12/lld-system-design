from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Optional


@dataclass(frozen=True)
class TripContext:
    distance_km: float
    duration_min: float
    pickup_zone: str
    dropoff_zone: str
    request_timestamp: datetime
    waiting_min: float = 0.0
    demand: int = 1
    supply: int = 1

    def __post_init__(self) -> None:
        if self.distance_km < 0 or self.duration_min < 0 or self.waiting_min < 0:
            raise ValueError("Distance, duration, and waiting time must be non-negative.")
        if self.demand < 0 or self.supply < 0:
            raise ValueError("Demand and supply must be non-negative.")


@dataclass(frozen=True)
class FareBreakdown:
    strategy_name: str
    base_fare: float
    variable_fare: float
    surcharges: float

    @property
    def total(self) -> float:
        return round(self.base_fare + self.variable_fare + self.surcharges, 2)


class FareStrategy(ABC):
    @abstractmethod
    def calculate(self, trip: TripContext) -> FareBreakdown:
        ...


class StandardMeteredStrategy(FareStrategy):
    def __init__(
        self,
        base_fare: float = 10.0,
        per_km: float = 1.5,
        per_min: float = 0.5,
        waiting_per_min: float = 1.0,
        grace_min: float = 3.0,
    ) -> None:
        self.base_fare = base_fare
        self.per_km = per_km
        self.per_min = per_min
        self.waiting_per_min = waiting_per_min
        self.grace_min = grace_min

    def calculate(self, trip: TripContext) -> FareBreakdown:
        variable = round(trip.distance_km * self.per_km + trip.duration_min * self.per_min, 2)
        billable_wait = max(0.0, trip.waiting_min - self.grace_min)
        surcharges = round(billable_wait * self.waiting_per_min, 2)
        return FareBreakdown("StandardMetered", self.base_fare, variable, surcharges)


class SurgePricingStrategy(FareStrategy):
    def __init__(
        self,
        base_strategy: FareStrategy,
        min_multiplier: float = 1.0,
        max_multiplier: float = 3.5,
    ) -> None:
        self.base_strategy = base_strategy
        self.min_multiplier = min_multiplier
        self.max_multiplier = max_multiplier

    def _compute_multiplier(self, trip: TripContext) -> float:
        raw = self.max_multiplier if trip.supply == 0 else trip.demand / trip.supply
        return max(self.min_multiplier, min(raw, self.max_multiplier))

    def calculate(self, trip: TripContext) -> FareBreakdown:
        base = self.base_strategy.calculate(trip)
        multiplier = self._compute_multiplier(trip)
        surge_extra = round(base.total * (multiplier - 1.0), 2)
        return FareBreakdown(
            strategy_name=f"Surge({multiplier:.2f}x)",
            base_fare=base.base_fare,
            variable_fare=base.variable_fare,
            surcharges=round(base.surcharges + surge_extra, 2),
        )


class AirportFlatRateStrategy(FareStrategy):
    def __init__(
        self,
        zone_rates: Optional[dict[tuple[str, str], float]] = None,
        toll_fee: float = 5.0,
        grace_min: float = 15.0,
        overtime_strategy: Optional[FareStrategy] = None,
    ) -> None:
        self.zone_rates = zone_rates or {
            ("Downtown", "Airport"): 45.0,
            ("Airport", "Downtown"): 45.0,
            ("Suburbs", "Airport"): 60.0,
            ("Airport", "Suburbs"): 60.0,
        }
        self.toll_fee = toll_fee
        self.grace_min = grace_min
        self.overtime_strategy = overtime_strategy or StandardMeteredStrategy()

    def calculate(self, trip: TripContext) -> FareBreakdown:
        route = (trip.pickup_zone, trip.dropoff_zone)
        if route not in self.zone_rates:
            raise ValueError(f"No flat rate configured for route {route}.")

        if trip.waiting_min > self.grace_min:
            metered = self.overtime_strategy.calculate(trip)
            return FareBreakdown(
                strategy_name="AirportOvertimeMetered",
                base_fare=metered.base_fare,
                variable_fare=metered.variable_fare,
                surcharges=round(metered.surcharges + self.toll_fee, 2),
            )

        return FareBreakdown("AirportFlatRate", self.zone_rates[route], 0.0, self.toll_fee)


class OffPeakCommuterStrategy(FareStrategy):
    def __init__(
        self,
        base_fare: float = 5.0,
        discounted_per_km: float = 0.9,
        min_fare_floor: float = 12.0,
    ) -> None:
        self.base_fare = base_fare
        self.discounted_per_km = discounted_per_km
        self.min_fare_floor = min_fare_floor

    def calculate(self, trip: TripContext) -> FareBreakdown:
        variable = round(trip.distance_km * self.discounted_per_km, 2)
        subtotal = self.base_fare + variable
        floor_adjustment = round(max(0.0, self.min_fare_floor - subtotal), 2)
        return FareBreakdown("OffPeakCommuter", self.base_fare, variable, floor_adjustment)


class FareStrategySelector:
    def __init__(self, default_strategy: FareStrategy) -> None:
        self._rules: list[tuple[Callable[[TripContext], bool], FareStrategy]] = []
        self._default_strategy = default_strategy

    def register_rule(
        self, predicate: Callable[[TripContext], bool], strategy: FareStrategy
    ) -> None:
        self._rules.append((predicate, strategy))

    def select(self, trip: TripContext) -> FareStrategy:
        for predicate, strategy in self._rules:
            if predicate(trip):
                return strategy
        return self._default_strategy


class FareCalculator:
    def __init__(self, selector: FareStrategySelector) -> None:
        self._selector = selector

    def calculate_fare(
        self, trip: TripContext, strategy_override: Optional[FareStrategy] = None
    ) -> FareBreakdown:
        strategy = strategy_override or self._selector.select(trip)
        return strategy.calculate(trip)


if __name__ == "__main__":
    standard = StandardMeteredStrategy()
    selector = FareStrategySelector(default_strategy=standard)
    selector.register_rule(
        lambda t: "Airport" in (t.pickup_zone, t.dropoff_zone),
        AirportFlatRateStrategy(overtime_strategy=standard),
    )
    selector.register_rule(
        lambda t: t.supply == 0 or (t.demand / t.supply) > 1.2,
        SurgePricingStrategy(base_strategy=standard),
    )
    selector.register_rule(
        lambda t: 10 <= t.request_timestamp.hour < 16,
        OffPeakCommuterStrategy(),
    )

    calculator = FareCalculator(selector)

    trips = [
        TripContext(12.0, 20.0, "Downtown", "Airport", datetime(2026, 12, 13, 9, 0)),
        TripContext(8.0, 15.0, "Downtown", "Midtown", datetime(2026, 12, 13, 18, 30), demand=25, supply=10),
        TripContext(3.0, 8.0, "Midtown", "Suburbs", datetime(2026, 12, 13, 13, 0)),
    ]

    for trip in trips:
        breakdown = calculator.calculate_fare(trip)
        print(breakdown, "-> Total:", breakdown.total)