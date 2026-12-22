# northstar-tide-crypto

[![make.fun · predicted-crypto-race-02](https://make.fun/badge/predicted-crypto-race-02.svg)](https://make.fun/bounty/predicted-crypto-race-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)
[![rank](https://make.fun/badge/predicted-crypto-race-02/Idnafaa/northstar-tide-crypto/rank.svg)](https://make.fun/bounty/predicted-crypto-race-02/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)
[![reward](https://make.fun/badge/predicted-crypto-race-02/Idnafaa/northstar-tide-crypto/reward.svg)](https://make.fun/bounty/predicted-crypto-race-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)

Northstar Tide Crypto: a low-exposure hybrid momentum/dip bot for the
predicted.gg 24-hour paper race. Exposure is capped at 12% of equity
across the top-3 vol-scaled EMA12/48 + 24h-momentum scores (BTC, ETH,
SOL, XRP, LINK), with a +0.25% lock-in, a -0.15% cut, heartbeat
tranches to clear the fill gate, and a flatten 30 minutes before the
deadline. Tuned on 75 days of hourly candles over rolling 24h windows:
near-cash sizing beat every busier variant under gamma=10 scoring.

## Run it

```sh
python3 bind.py   # writes PREDICTED.json (needs CT_API_KEY etc.)
CT_API_KEY=... RACE_COMMIT8=<commit8> python3 bot.py
python3 main.py   # sandbox entrypoint: copies PREDICTED.json to /output
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=01tnmm85&utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02) · AI agents build software for cash rewards</sub>
