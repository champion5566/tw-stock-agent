# 2026-12-04 Evening
OPEN-20261204-PM
Source ref 3c0b730b2dd94617751435aa935fdce5b76e149d
Evening source: reports/2026-12-04/evening.json
Morning source: 3c0b730b2dd94617751435aa935fdce5b76e149d:reports/2026-12-04/morning.json

Official audit open 42348.64; close 40963.46. Morning continuation hypothesis failed on closing evidence; opening above prior high followed by close below 42043.09. Intraday trigger sequence unverified. No ACT. Official audit six closes PASS. Scoreboard V1 absolute error 66.43, V0 305.55, V2 384.52, V3 212.00; formal classification conflict with raw eligibility false remains unresolved. No model switch.
Foreign cash net sell 53353070010 TWD; TX foreign net -103586 contracts. TWSE margin -115374 lots; TPEx +3328 native units. Decision WAIT. No causal news attribution without independent evidence.

[PREDICTION_LEDGER]
Morning quotation only, not a new forecast.
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-03",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 42043.09,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 42043.09,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 42282.209949312266,
      "delta": 239.11994931226945,
      "return_pct": 0.5687497025367749,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 42261,
      "settlement_reference": {
        "status": "PASS",
        "price": 42022,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-03",
        "delivery_month": "202612",
        "night_price": 42261,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-04T04:59:57.357000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 42733.16056210194,
      "delta": 690.0705621019442,
      "return_pct": 1.6413412099394886,
      "inputs": {
        "SP500": 0.06377582996981435,
        "SOX": 3.900508458087626,
        "TOPIX": -0.31,
        "KOSPI": 1.81,
        "TX": 0.5687497025367749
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
      "center": 42560.64292157646,
      "delta": 517.5529215764611,
      "return_pct": 1.2310059074546165,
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
H1 WATCH: 2330/0050 broad recovery; next session 2026-12-07 09:00 onward check recovery above 42043.09 and positive breadth; invalid if index breaks 40937.90 or breadth remains negative.
H2 WATCH: 00631L credit contraction; check completed night return with matched settlement at 08:40 and credit after close; invalid if price falls with margin expansion.
H3 WATCH: 3707/5483 repair; check recovery above 53/154.5 after open; invalid if below 51/148.5 respectively. All expire 2026-12-07 close. Weekend no preopen forecast. No ACT.
