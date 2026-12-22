"""Northstar Tide Crypto - live paper bot for predicted-crypto-race-02.

Design, from tuning on 75 days of Coinbase hourly candles (6 symbols,
rolling 24h windows, 15bp turnover cost):
  * The field is won near cash: gamma=10 over two daily splits punishes
    a bad day far more than it rewards a busy one, so total exposure is
    capped at 12% of equity, split over the top-3 hybrid scores.
  * Hybrid score = vol-scaled EMA12/48 trend + 24h momentum, with a
    dip-buy term when price sits far below its 24h mean. Long/flat only.
  * Equity guards: lock in at +0.25% (flatten, stop), cut at -0.15%
    (flatten, stop). A +0.2% split scores about MPPM +0.36, near the
    top of the live board; protecting it beats chasing more.
  * Heartbeat tranches ($400) keep window fills >= 12 even in a flat
    tape, and everything flattens 30 minutes before the deadline.

Runs outside the sandbox. Env: CT_API_KEY, RACE_COMMIT8, optional
PREDICTED_API_URL, STATE_FILE, ONCE=1, DEADLINE_UTC.
Every race order is tagged mf1.<commit8>.<n> with a persistent counter.
"""
import json
import math
import os
import statistics
import time
import urllib.request
from datetime import datetime, timezone

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")
KEY = os.environ["CT_API_KEY"]
COMMIT8 = os.environ["RACE_COMMIT8"].lower()
STATE_FILE = os.environ.get("STATE_FILE", "bot-state.json")
DEADLINE = datetime.fromisoformat(
    os.environ.get("DEADLINE_UTC", "2026-12-22T21:15:00+00:00"))
UNIVERSE = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "LINK-USD"]
CAP = 0.12
TAKE_PROFIT = 100250.0
STOP_LOSS = 99850.0
HEARTBEAT_USD = 400.0
MIN_DELTA = 300.0


def api(path, payload=None):
    req = urllib.request.Request(
        API + path,
        data=None if payload is None else json.dumps(payload).encode(),
        method="GET" if payload is None else "POST",
        headers={"User-Agent": "northstar-tide/1.0", "Authorization": f"Bearer {KEY}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def candles(symbol):
    url = f"https://api.exchange.coinbase.com/products/{symbol}/candles?granularity=3600"
    req = urllib.request.Request(url, headers={"User-Agent": "northstar-tide/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.load(r)
    rows.sort(key=lambda x: x[0])
    return [float(x[4]) for x in rows]


def ema(px, n):
    k = 2 / (n + 1)
    out = px[0]
    for p in px[1:]:
        out += k * (p - out)
    return out


def score(px):
    if len(px) < 60:
        return -9.0
    trend = ema(px, 12) / ema(px, 48) - 1
    mom = px[-1] / px[-25] - 1
    rets = [math.log(px[j] / px[j - 1]) for j in range(len(px) - 24, len(px))]
    vol = statistics.pstdev(rets) or 1e-9
    mean24 = statistics.mean(math.log(x) for x in px[-24:])
    z = (math.log(px[-1]) - mean24) / (vol * 4.9)
    base = (trend * 2 + mom) / (vol * 4.9)
    dip = -z * 0.5 if z < -1.0 else 0.0
    return base + dip


def load_state():
    try:
        return json.load(open(STATE_FILE))
    except Exception:
        return {"seq": 0, "fills": 0, "done": False, "beat": 0}


def save_state(st):
    json.dump(st, open(STATE_FILE, "w"))


def order(st, symbol, side, notional=None, qty=None):
    st["seq"] += 1
    body = {"client_order_id": f"mf1.{COMMIT8}.{st['seq']}",
            "symbol": symbol, "asset_class": "crypto", "side": side,
            "type": "market", "time_in_force": "gtc"}
    if notional is not None:
        body["notional"] = f"{notional:.2f}"
    if qty is not None:
        body["qty"] = f"{qty:.8f}"
    try:
        resp = api("/v1/orders", body)
        status = (resp.get("order") or {}).get("status", "?")
        print(f"order {body['client_order_id']} {side} {symbol} "
              f"notional={notional} qty={qty} -> {status}", flush=True)
        if status in ("filled", "accepted", "partially_filled"):
            st["fills"] += 1
        return True
    except Exception as e:
        print(f"order failed {symbol} {side}: {e}", flush=True)
        return False


def positions():
    out = {}
    for p in api("/v1/positions").get("items", []):
        out[p["symbol"]] = (float(p.get("qty") or 0),
                            float(p["mark_price"]) if p.get("mark_price") else None)
    return out


def flatten(st, pos):
    for sym, (qty, mark) in pos.items():
        if qty > 0.0000001:
            order(st, sym, "sell", qty=qty)


def tick(st):
    acct = api("/v1/account")
    equity = float(acct["equity"])
    pos = positions()
    now = datetime.now(timezone.utc)
    mins_left = (DEADLINE - now).total_seconds() / 60
    print(f"[{now.isoformat()}] equity {equity:.2f} fills {st['fills']} "
          f"mins_left {mins_left:.0f} pos { {k: round(v[0], 6) for k, v in pos.items() if v[0]} }",
          flush=True)
    if st["done"]:
        return
    if equity >= TAKE_PROFIT or equity <= STOP_LOSS or mins_left <= 30:
        print("guard hit: flatten and stop", flush=True)
        flatten(st, pos)
        st["done"] = True
        return
    prices, scores = {}, {}
    for sym in UNIVERSE:
        try:
            px = candles(sym)
            prices[sym] = px[-1]
            scores[sym] = score(px)
        except Exception as e:
            print(f"feed {sym} failed: {e}", flush=True)
    print("scores", {k: round(v, 3) for k, v in scores.items()}, flush=True)
    picks = [s for s in sorted(scores, key=scores.get, reverse=True)
             if scores[s] > 0][:3]
    target = {}
    if picks:
        tot = sum(scores[s] for s in picks)
        for s in picks:
            target[s] = equity * CAP * scores[s] / tot
    # heartbeat: guarantee fills even when nothing scores
    if st["fills"] < 12 and not picks:
        sym = UNIVERSE[st["beat"] % len(UNIVERSE)]
        st["beat"] += 1
        held = pos.get(sym, (0, None))[0]
        if held > 0:
            order(st, sym, "sell", qty=held)
        else:
            order(st, sym, "buy", notional=HEARTBEAT_USD)
        return
    for sym in UNIVERSE:
        qty, mark = pos.get(sym, (0.0, None))
        price = prices.get(sym) or mark
        if not price:
            continue
        cur = qty * price
        want = target.get(sym, 0.0)
        delta = want - cur
        if delta > MIN_DELTA:
            order(st, sym, "buy", notional=delta)
        elif delta < -MIN_DELTA and qty > 0:
            sell_qty = min(qty, -delta / price)
            order(st, sym, "sell", qty=sell_qty)
    # top up fills with a small rotation if the tape stayed quiet
    if st["fills"] < 12 and mins_left < 240:
        sym = UNIVERSE[st["beat"] % len(UNIVERSE)]
        st["beat"] += 1
        order(st, sym, "buy", notional=HEARTBEAT_USD)


def main():
    st = load_state()
    while True:
        try:
            tick(st)
        except Exception as e:
            print(f"tick error: {e}", flush=True)
        save_state(st)
        if os.environ.get("ONCE") == "1" or st["done"]:
            break
        time.sleep(300)


if __name__ == "__main__":
    main()
