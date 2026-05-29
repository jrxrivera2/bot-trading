from dataclasses import dataclass, field
from datetime import datetime, time
from typing import List, Optional
import random

from risk_manager import RiskManager


# Probabilidades de la simulacion ajustables
WIN_RATE = 0.55       # 55% de las operaciones cierran en TP
CLOSE_CHANCE = 0.25   # 25% de probabilidad de cerrar en cada ciclo


SESSIONS = {
    "Londres":     (time(3, 0),  time(11, 0)),
    "Nueva York":  (time(8, 0),  time(16, 0)),
    "Asia":        (time(19, 0), time(23, 59)),
}
#Se eligen estos pares porque son correlacionados
PARES = [
    ("EURUSD", "GBPUSD"),
    ("GBPUSD", "AUDUSD"),
    ("USDJPY", "USDCHF"),
]


#Señal detectada por el bot
@dataclass
class Signal:
    par: str
    direction: str            # "LONG" o "SHORT"
    entry: float
    stop_loss: float
    take_profit: float
    confirmations: List[str]  # MSS, FVG, OB
    session: str
    time: str
    blocked: bool = False
    block_reason: str = ""


#Operacion abierta en el mercado
@dataclass
class Trade:
    par: str
    direction: str
    entry: float
    stop_loss: float
    take_profit: float
    position_size: float
    risk_amount: float        # $ en riesgo
    opened_at: str            # HH:MM
    closed: bool = False
    result: str = ""          # "TP" o "SL"
    pnl: float = 0.0


@dataclass
class BotStatus:
    active: bool = False
    session: str = "-"
    message: str = "Detenido"


class TradingBot:
    """Bot que sigue el flujo del grafo 1."""

    def __init__(self):
        self.status = BotStatus()
        self.risk = RiskManager()
        self.signals: List[Signal] = []
        self.open_trades: List[Trade] = []
        self.closed_trades: List[Trade] = []

    # Control del bot 
    def start(self):
        self.status.active = True
        self.status.message = "Monitoreando mercado"

    def pause(self):
        self.status.active = False
        self.status.message = "En pausa"

    #  Flujo del grafo 1 
    def validate_session(self) -> Optional[str]:
        """Devuelve el nombre de la sesion activa o None."""
        now = datetime.now().time()
        for name, (start, end) in SESSIONS.items():
            if start <= now <= end:
                return name
        return None

    def filter_correlated_pares(self, threshold: float = 0.75) -> list:
        """Devuelve solo pares con correlacion > threshold (simulado)."""
        return [p for p in PARES if random.uniform(0.6, 0.95) > threshold]

    def detect_smt_divergence(self, par_a: str, par_b: str) -> Optional[str]:
        """Detecta divergencia SMT entre dos activos correlacionados."""
        if random.random() < 0.7:
            return random.choice(["LONG", "SHORT"])
        return None

    def confirm_signal(self) -> List[str]:
        """Comprueba MSS, FVG y OB. Necesita 2 de 3."""
        checks = {
            "MSS": random.random() < 0.7,   # Ruptura de estructura
            "FVG": random.random() < 0.6,   # Gap de liquidez
            "OB":  random.random() < 0.5,   # Order Block
        }
        return [name for name, ok in checks.items() if ok]

    def scan_market(self):
        """Un ciclo completo del flujo: del inicio a registrar senales."""
        if not self.status.active:
            return

        # Primero monitorea las operaciones ya abiertas (grafo 2: monitoreo)
        self._update_open_trades()

        session = self.validate_session()
        if not session:
            self.status.message = "Esperando nueva sesion"
            self.status.session = "-"
            return

        self.status.session = session
        self.status.message = "Monitoreando mercado"

        for par_a, par_b in self.filter_correlated_pares():
            direction = self.detect_smt_divergence(par_a, par_b)
            if not direction:
                continue

            confirmations = self.confirm_signal()
            if len(confirmations) < 2:
                continue

            self._build_signal(par_a, par_b, direction, confirmations, session)

    def _build_signal(self, par_a, par_b, direction, confirmations, session):
        """Construye la senal pasando por el modulo de riesgo."""
        entry = round(random.uniform(1.05, 1.30), 4)
        sl_offset = round(random.uniform(0.0020, 0.0040), 4)
        tp_offset = sl_offset * 2  # Ratio 1:2

        if direction == "LONG":
            sl = round(entry - sl_offset, 4)
            tp = round(entry + tp_offset, 4)
        else:
            sl = round(entry + sl_offset, 4)
            tp = round(entry - tp_offset, 4)

        signal = Signal(
            par=f"{par_a} / {par_b}",
            direction=direction,
            entry=entry,
            stop_loss=sl,
            take_profit=tp,
            confirmations=confirmations,
            session=session,
            time=datetime.now().strftime("%H:%M"),
        )

        if not self.risk.plan_respected():
            signal.blocked = True
            signal.block_reason = self.risk.state.alerts[-1]
        elif not self.risk.valid_rr(entry, sl, tp):
            signal.blocked = True
            signal.block_reason = "Ratio R:R insuficiente"

        self.signals.insert(0, signal)
        self.signals = self.signals[:10]  # Solo guardamos las ultimas 10

        # Si la senal es valida -> ejecutar orden (grafo 1: "Ejecutar orden")
        if not signal.blocked:
            self._open_trade(signal)

    # Ejecucion y monitoreo de operaciones
    def _open_trade(self, signal: Signal):
        """Abre una operacion a partir de una senal valida."""
        size = self.risk.position_size(signal.entry, signal.stop_loss)
        trade = Trade(
            par=signal.par,
            direction=signal.direction,
            entry=signal.entry,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
            position_size=size,
            risk_amount=round(self.risk.risk_amount(), 2),
            opened_at=signal.time,
        )
        self.open_trades.append(trade)
        self.risk.open_trade()  # Cuenta el trade del dia

    def _update_open_trades(self):
        """Decide aleatoriamente si cada operacion abierta cierra en TP o SL."""
        for trade in self.open_trades:
            if random.random() < CLOSE_CHANCE:
                self._close_trade(trade)

        # Mueve las cerradas al historial
        still_open = [t for t in self.open_trades if not t.closed]
        just_closed = [t for t in self.open_trades if t.closed]
        self.closed_trades = just_closed + self.closed_trades
        self.closed_trades = self.closed_trades[:10]
        self.open_trades = still_open

    def _close_trade(self, trade: Trade):
        """Cierra la operacion con TP (gana) o SL (pierde) y registra el PnL."""
        hits_tp = random.random() < WIN_RATE
        trade.result = "TP" if hits_tp else "SL"
        trade.pnl = round(trade.risk_amount * 2, 2) if hits_tp else round(-trade.risk_amount, 2)
        trade.closed = True
        self.risk.close_trade(trade.pnl)

    #  Snapshot para la interfaz 
    def snapshot(self) -> dict:
        return {
            "status": {
                "active": self.status.active,
                "session": self.status.session,
                "message": self.status.message,
                "time": datetime.now().strftime("%H:%M:%S"),
            },
            "metrics": self.risk.metrics(),
            "signals": [self._signal_to_dict(s) for s in self.signals],
            "open_trades": [self._trade_to_dict(t) for t in self.open_trades],
            "closed_trades": [self._trade_to_dict(t) for t in self.closed_trades],
        }

    def _trade_to_dict(self, t: Trade) -> dict:
        return {
            "par": t.par,
            "direction": t.direction,
            "entry": t.entry,
            "stop_loss": t.stop_loss,
            "take_profit": t.take_profit,
            "position_size": t.position_size,
            "risk_amount": t.risk_amount,
            "opened_at": t.opened_at,
            "closed": t.closed,
            "result": t.result,
            "pnl": t.pnl,
        }

    def _signal_to_dict(self, s: Signal) -> dict:
        confirmations = " + ".join(s.confirmations) + " confirmados"
        smt_type = "SMT bullish" if s.direction == "LONG" else "SMT bearish"
        return {
            "par": s.par,
            "direction": s.direction,
            "entry": s.entry,
            "stop_loss": s.stop_loss,
            "take_profit": s.take_profit,
            "description": f"{smt_type} . {confirmations} . {s.session} {s.time}",
            "blocked": s.blocked,
            "block_reason": s.block_reason,
        }
