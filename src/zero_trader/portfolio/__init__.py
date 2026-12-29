"""Paper portfolio accounting and conservative position sizing."""

from dataclasses import dataclass, field
from decimal import Decimal

from zero_trader.domain import Side


@dataclass(frozen=True, slots=True)
class Position:
    symbol: str
    quantity: Decimal
    average_entry: Decimal
    mark_price: Decimal

    @property
    def market_value(self) -> Decimal:
        return self.quantity * self.mark_price

    @property
    def unrealized_pnl(self) -> Decimal:
        return self.quantity * (self.mark_price - self.average_entry)


@dataclass(frozen=True, slots=True)
class PortfolioSnapshot:
    cash: Decimal
    equity: Decimal
    market_value: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    daily_realized_pnl: Decimal
    positions: tuple[Position, ...]


@dataclass
class PortfolioManager:
    """Long-only paper portfolio with risk-based sizing and hard exposure limits."""

    initial_cash: Decimal = Decimal("1000")
    risk_per_trade: Decimal = Decimal("0.01")
    max_position_fraction: Decimal = Decimal("0.20")
    max_total_exposure_fraction: Decimal = Decimal("0.60")
    max_daily_loss_fraction: Decimal = Decimal("0.03")
    cash: Decimal = field(init=False)
    realized_pnl: Decimal = field(default=Decimal("0"), init=False)
    daily_realized_pnl: Decimal = field(default=Decimal("0"), init=False)
    _positions: dict[str, Position] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        if self.initial_cash <= 0:
            raise ValueError("initial_cash must be positive")
        for name in ("risk_per_trade", "max_position_fraction",
                     "max_total_exposure_fraction", "max_daily_loss_fraction"):
            value = getattr(self, name)
            if not Decimal("0") < value <= Decimal("1"):
                raise ValueError(f"{name} must be in (0, 1]")
        self.cash = self.initial_cash

    @property
    def positions(self) -> tuple[Position, ...]:
        return tuple(self._positions[key] for key in sorted(self._positions))

    def snapshot(self) -> PortfolioSnapshot:
        market_value = sum((p.market_value for p in self._positions.values()), Decimal("0"))
        unrealized = sum((p.unrealized_pnl for p in self._positions.values()), Decimal("0"))
        return PortfolioSnapshot(
            cash=self.cash, equity=self.cash + market_value, market_value=market_value,
            realized_pnl=self.realized_pnl, unrealized_pnl=unrealized,
            daily_realized_pnl=self.daily_realized_pnl, positions=self.positions,
        )

    def position_size(
        self, symbol: str, entry_price: Decimal, stop_price: Decimal,
    ) -> Decimal:
        """Return affordable quantity sized to risk budget and exposure caps."""
        if not symbol.strip() or entry_price <= 0 or stop_price <= 0:
            raise ValueError("symbol and prices must be valid")
        if stop_price >= entry_price:
            raise ValueError("long position stop_price must be below entry_price")
        snap = self.snapshot()
        if self.daily_realized_pnl <= -(self.initial_cash * self.max_daily_loss_fraction):
            return Decimal("0")
        risk_budget = snap.equity * self.risk_per_trade
        risk_quantity = risk_budget / (entry_price - stop_price)
        position_cap = snap.equity * self.max_position_fraction
        existing = self._positions.get(symbol)
        if existing:
            position_cap = max(Decimal("0"), position_cap - existing.market_value)
        total_cap = max(
            Decimal("0"),
            snap.equity * self.max_total_exposure_fraction - snap.market_value,
        )
        available = min(self.cash, position_cap, total_cap)
        return max(Decimal("0"), min(risk_quantity, available / entry_price))

    def apply_fill(
        self, symbol: str, side: Side, quantity: Decimal,
        price: Decimal, fee: Decimal = Decimal("0"),
    ) -> None:
        if not symbol.strip() or quantity <= 0 or price <= 0 or fee < 0:
            raise ValueError("fill values must be positive and valid")
        notional = quantity * price
        if side == Side.BUY:
            total = notional + fee
            if total > self.cash:
                raise ValueError("insufficient cash")
            current = self._positions.get(symbol)
            old_qty = current.quantity if current else Decimal("0")
            old_cost = old_qty * current.average_entry if current else Decimal("0")
            new_qty = old_qty + quantity
            average = (old_cost + notional) / new_qty
            self.cash -= total
            self._positions[symbol] = Position(symbol, new_qty, average, price)
            return
        current = self._positions.get(symbol)
        if current is None or quantity > current.quantity:
            raise ValueError("cannot sell more than the held position")
        pnl = (price - current.average_entry) * quantity - fee
        self.cash += notional - fee
        self.realized_pnl += pnl
        self.daily_realized_pnl += pnl
        remaining = current.quantity - quantity
        if remaining:
            self._positions[symbol] = Position(symbol, remaining, current.average_entry, price)
        else:
            del self._positions[symbol]

    def mark(self, symbol: str, price: Decimal) -> None:
        if price <= 0:
            raise ValueError("mark price must be positive")
        current = self._positions.get(symbol)
        if current is not None:
            self._positions[symbol] = Position(
                symbol, current.quantity, current.average_entry, price
            )

    def reset_daily_loss_counter(self) -> None:
        self.daily_realized_pnl = Decimal("0")
