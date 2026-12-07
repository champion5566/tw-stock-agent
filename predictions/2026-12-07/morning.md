# 2026-12-07 Morning
OPEN-20261207-AM
Source ref 187d266534d16cdc3cd0bf4edfedf57c9e1fad36
WAIT: US semiconductor weakness versus positive completed TX night and Asian indices; no ACT. Data partial, Nikkei delayed; publication eligibility pending.

[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-04",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 40963.46,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 40963.46,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 40979.570696622584,
      "delta": 16.110696622585237,
      "return_pct": 0.03932943316453663,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 40698,
      "settlement_reference": {
        "status": "PASS",
        "price": 40682,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-04",
        "delivery_month": "202612",
        "night_price": 40698,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-05T04:59:59.343000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 40185.65155384599,
      "delta": -777.8084461540057,
      "return_pct": -1.898786006245579,
      "inputs": {
        "SP500": -1.4705704921863294,
        "SOX": -6.39663084967359,
        "TOPIX": 0.39,
        "KOSPI": 0.26,
        "TX": 0.03932943316453663
      },
      "weights": {
        "SP500": 0.05,
        "SOX": 0.3,
        "TOPIX": 0.1,
        "KOSPI": 0.15,
        "TX": 0.4
      },
      "formula": "weighted_mean_of_available_returns",
      "limitation": "Heuristic weights; overlapping signals; not calibrated."
    },
    "V3-SHRINK-075": {
      "center": 40380.10366538449,
      "delta": -583.3563346155039,
      "return_pct": -1.4240895046841842,
      "formula": "0.75 * V2 return",
      "limitation": "Post-replay candidate; prospective evaluation required."
    }
  },
  "interval": null,
  "confidence": null,
  "formal_sample_eligible": false,
  "note": "Experimental models; consumer must verify target trading day, publication cutoff and original ledger timing."
}
```

[RESEARCH_STATE]
Parent: 187d266534d16cdc3cd0bf4edfedf57c9e1fad36:predictions/2026-12-04/evening.md
H1 WATCH: 2330/0050 recovery; US SOX -6.40% and TSM ADR -4.69% weaken recovery hypothesis. After 09:05 check recovery above 40963.46 and positive breadth; stronger confirmation above 42043.09; invalid below 40937.90. H2 WATCH: 00631L avoid chasing if opening gains reverse below 40963.46; counterevidence recovery with positive breadth; completed TX matched return +0.03932943316453663%; credit confirmation after close. H3 WATCH: 3707/5483 recovery above 53/154.5; invalid below 51/148.5. All expire 2026-12-07 close. No ACT.
