// Refresca el dashboard cada 2 segundos consultando /api/snapshot.

const $ = (id) => document.getElementById(id);

async function refresh() {
  try {
    const res = await fetch("/api/snapshot");
    const data = await res.json();
    renderStatus(data.status);
    renderMetrics(data.metrics);
    renderOpenTrades(data.open_trades);
    renderSignals(data.signals);
    renderClosedTrades(data.closed_trades);
  } catch (err) {
    console.error(err);
  }
}

function renderStatus(s) {
  const badge = $("bot-state");
  badge.textContent = s.active ? "Activo" : "Pausado";
  badge.className = "badge " + (s.active ? "badge-on" : "badge-off");
  $("status-msg").textContent = s.message;
  $("status-session").textContent = s.session;
  $("clock").textContent = s.time;
}

function renderMetrics(m) {
  $("m-capital").textContent = m.capital.toLocaleString("en-US");
  $("m-drawdown").textContent = m.drawdown_today.toFixed(1);
  $("m-trades").textContent = m.trades_today;
  $("m-trades-max").textContent = m.max_trades;
  $("m-risk").textContent = m.risk_per_trade.toFixed(1);

  // Barra de drawdown: el limite es 3%.
  const pct = Math.min((m.drawdown_today / 3) * 100, 100);
  $("m-drawdown-bar").style.width = pct + "%";
}

function renderSignals(signals) {
  const container = $("signals");
  container.innerHTML = "";

  if (signals.length === 0) {
    container.innerHTML = '<p style="color:#8a93a0;font-size:13px;">Sin señales por ahora…</p>';
    return;
  }

  for (const s of signals) {
    const dirClass = s.direction === "LONG" ? "tag-long" : "tag-short";
    const blocked = s.blocked
      ? `<span class="blocked-badge">Bloqueada</span>`
      : "";

    container.insertAdjacentHTML("beforeend", `
      <div class="signal ${s.blocked ? "blocked" : ""}">
        <div class="signal-left">
          <span class="tag ${dirClass}">${s.direction}</span>
          <div>
            <p class="signal-pair">${s.par} ${blocked}</p>
            <p class="signal-desc">${s.description}</p>
          </div>
        </div>
        <div class="signal-right">
          Entrada <b class="entry">${s.entry}</b><br/>
          SL <span class="sl">${s.stop_loss}</span><br/>
          TP <span class="tp">${s.take_profit}</span>
        </div>
      </div>
    `);
  }
}

function renderOpenTrades(trades) {
  const container = $("open-trades");
  container.innerHTML = "";

  if (!trades || trades.length === 0) {
    container.innerHTML = '<p class="muted">Sin operaciones abiertas…</p>';
    return;
  }

  for (const t of trades) {
    const dirClass = t.direction === "LONG" ? "tag-long" : "tag-short";
    container.insertAdjacentHTML("beforeend", `
      <div class="signal">
        <div class="signal-left">
          <span class="tag ${dirClass}">${t.direction}</span>
          <div>
            <p class="signal-pair">${t.par} <span class="open-badge">En curso</span></p>
            <p class="signal-desc">Abierta a las ${t.opened_at} · Riesgo $${t.risk_amount} · Tamaño ${t.position_size}</p>
          </div>
        </div>
        <div class="signal-right">
          Entrada <b class="entry">${t.entry}</b><br/>
          SL <span class="sl">${t.stop_loss}</span><br/>
          TP <span class="tp">${t.take_profit}</span>
        </div>
      </div>
    `);
  }
}

function renderClosedTrades(trades) {
  const container = $("closed-trades");
  container.innerHTML = "";

  if (!trades || trades.length === 0) {
    container.innerHTML = '<p class="muted">Aún no hay operaciones cerradas…</p>';
    return;
  }

  for (const t of trades) {
    const dirClass = t.direction === "LONG" ? "tag-long" : "tag-short";
    const resultClass = t.result === "TP" ? "pnl-win" : "pnl-loss";
    const pnlSign = t.pnl >= 0 ? "+" : "";
    container.insertAdjacentHTML("beforeend", `
      <div class="signal">
        <div class="signal-left">
          <span class="tag ${dirClass}">${t.direction}</span>
          <div>
            <p class="signal-pair">${t.par} <span class="result-badge ${resultClass}">${t.result}</span></p>
            <p class="signal-desc">Cerrada · Entrada ${t.entry} · Abierta ${t.opened_at}</p>
          </div>
        </div>
        <div class="signal-right">
          <span class="${resultClass}"><b>${pnlSign}$${t.pnl}</b></span>
        </div>
      </div>
    `);
  }
}

$("btn-start").addEventListener("click", () => fetch("/api/start", { method: "POST" }).then(refresh));
$("btn-pause").addEventListener("click", () => fetch("/api/pause", { method: "POST" }).then(refresh));

refresh();
setInterval(refresh, 2000);
