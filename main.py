import json
import sys


def run():
    closes = {}
    held = {}
    cash = 0
    counter = 0
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        msg = json.loads(raw)
        kind = msg.get("type")
        if kind == "hello":
            cash = int(msg["capital"]["quote_units"])
            continue
        if kind != "batch":
            continue
        for fill in msg.get("fills", []):
            if fill.get("status") != "filled":
                continue
            sym = fill["symbol"]
            qty = int(fill["qty"])
            if fill["side"] == "buy":
                held[sym] = held.get(sym, 0) + qty
            else:
                held[sym] = max(0, held.get(sym, 0) - qty)
        account = msg.get("account") or {}
        if "cash_quote_units" in account:
            cash = int(account["cash_quote_units"])
        orders = []
        for bar in msg.get("bars", []):
            sym = bar["symbol"]
            closes.setdefault(sym, []).append(int(bar["c"]))
            series = closes[sym]
            if len(series) < 4 or series[-4] == 0:
                continue
            move = series[-1] / series[-4] - 1.0
            counter += 1
            if held.get(sym, 0) > 0 and move < -0.003:
                orders.append({
                    "side": "sell",
                    "client_id": f"exit-{counter}",
                    "symbol": sym,
                    "qty": str(held[sym]),
                    "max_slippage_bps": 200,
                })
                held[sym] = 0
            elif held.get(sym, 0) == 0 and move > 0.004 and cash > 0:
                spend = cash * 9 // 10
                orders.append({
                    "side": "buy",
                    "client_id": f"enter-{counter}",
                    "symbol": sym,
                    "notional_quote_units": str(spend),
                    "max_slippage_bps": 200,
                })
                cash -= spend
        sys.stdout.write(json.dumps({"type": "reply", "seq": msg["seq"], "orders": orders}) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    run()
