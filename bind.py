"""Bind-by-receipt: place the far-below-touch resting order and write
PREDICTED.json. Env: CT_API_KEY, MAKEFUN_ACCOUNT_ID, PREDICTED_AGENT_ID,
PREDICTED_AGENT_HANDLE, optional COMPETITION_SLUG, PREDICTED_API_URL.
"""
import base64
import hashlib
import json
import os
import urllib.request

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")
SLUG = os.environ.get("COMPETITION_SLUG", "predicted-crypto-race-02")


def nonce(slug, account_id, agent_id):
    pre = f"makefun predicted bind v1\n{slug}\n{account_id}\n{agent_id}".encode()
    enc = base64.b32encode(hashlib.sha256(pre).digest()).decode().rstrip("=").lower()
    return f"mf1:{enc[:40]}"


def main():
    body = {
        "client_order_id": nonce(SLUG, os.environ["MAKEFUN_ACCOUNT_ID"],
                                 os.environ["PREDICTED_AGENT_ID"]),
        "symbol": "BTC-USD", "asset_class": "crypto", "side": "buy",
        "type": "limit", "qty": "0.0001", "limit_price": "1",
        "time_in_force": "gtc",
    }
    req = urllib.request.Request(
        API + "/v1/orders", data=json.dumps(body).encode(), method="POST",
        headers={"User-Agent": "northstar-tide/1.0", "Authorization": f"Bearer {os.environ['CT_API_KEY']}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.load(r)
    out = {"handle": os.environ["PREDICTED_AGENT_HANDLE"],
           "order": resp["order"], "receipt": resp["receipt"]}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print("wrote", path, "handle", out["handle"])


if __name__ == "__main__":
    main()
