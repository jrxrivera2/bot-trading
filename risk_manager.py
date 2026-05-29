"""Modulo de gestion de riesgo (grafo 2).

Aplica las reglas del plan de trading: riesgo por trade, maximo
de operaciones diarias y drawdown maximo. Tambien calcula el
tamano de posicion y valida la configuracion de SL/TP.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class RiskPlan:
    """Reglas fijas del plan de trading."""
    risk_per_trade: float = 0.01      # 1% del capital
    max_trades_per_day: int = 3       # 3 operaciones por dia
    max_daily_drawdown: float = 0.03  # 3% diario
    min_rr_ratio: float = 2.0         # Ratio R:R minimo 1:2


@dataclass
class RiskState:
    """Estado dinamico del riesgo durante el dia."""
    capital: float = 10000.0
    initial_capital: float = 10000.0
    trades_today: int = 0
    drawdown_today: float = 0.0
    alerts: List[str] = field(default_factory=list)


class RiskManager:
    """Aplica el flujo del grafo de gestion de riesgo."""

    def __init__(self, plan: RiskPlan = None, state: RiskState = None):
        self.plan = plan or RiskPlan()
        self.state = state or RiskState()

    def plan_respected(self) -> bool:
        """Verifica si el plan se esta respetando."""
        if self.state.trades_today >= self.plan.max_trades_per_day:
            self._log_alert("Limite diario de trades alcanzado")
            return False
        if self.state.drawdown_today >= self.plan.max_daily_drawdown:
            self._log_alert("Drawdown maximo diario alcanzado")
            return False
        return True

    def position_size(self, entry: float, stop_loss: float) -> float:
        """Capital x riesgo% / distancia al SL."""
        sl_distance = abs(entry - stop_loss)
        if sl_distance == 0:
            return 0.0
        risk_amount = self.state.capital * self.plan.risk_per_trade
        return round(risk_amount / sl_distance, 2)

    def valid_rr(self, entry: float, stop_loss: float, take_profit: float) -> bool:
        """Verifica que el ratio riesgo:beneficio sea >= 1:2."""
        risk = abs(entry - stop_loss)
        reward = abs(take_profit - entry)
        if risk == 0:
            return False
        return (reward / risk) >= self.plan.min_rr_ratio

    def risk_amount(self) -> float:
        """Cantidad en $ que se arriesga por operacion."""
        return self.state.capital * self.plan.risk_per_trade

    def open_trade(self):
        """Registra la apertura de una operacion (cuenta el trade del dia)."""
        self.state.trades_today += 1

    def close_trade(self, pnl: float):
        """Actualiza capital y drawdown al cerrar la operacion."""
        self.state.capital += pnl
        if pnl < 0:
            loss_pct = abs(pnl) / self.state.initial_capital
            self.state.drawdown_today += loss_pct

    def metrics(self) -> dict:
        """Snapshot de metricas para la interfaz."""
        return {
            "capital": round(self.state.capital, 2),
            "drawdown_today": round(self.state.drawdown_today * 100, 2),
            "trades_today": self.state.trades_today,
            "max_trades": self.plan.max_trades_per_day,
            "risk_per_trade": round(self.plan.risk_per_trade * 100, 2),
        }

    def _log_alert(self, message: str):
        if message not in self.state.alerts:
            self.state.alerts.append(message)
