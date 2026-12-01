# 2026-12-01 evening
OPEN-20261201-PM
Source ref 49c164370c52de89b26df3c23e2b7ad04cc42206
Evening source reports/2026-12-01/evening.json; DATA_PARTIAL. Morning quotation source 49c164370c52de89b26df3c23e2b7ad04cc42206:reports/2026-12-01/morning.json (not a new forecast).
[PREDICTION_LEDGER]
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-11-30",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 41119.55,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 41119.55,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 40999.9294909091,
      "delta": -119.62050909090613,
      "return_pct": -0.2909090909090861,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 41130,
      "settlement_reference": {
        "status": "PASS",
        "price": 41250,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-11-30",
        "delivery_month": "202612",
        "night_price": 41130,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-01T04:59:58.089000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 41437.37459764271,
      "delta": 317.82459764270607,
      "return_pct": 0.7729281999504094,
      "inputs": {
        "SP500": 0.6473423680819268,
        "SOX": 2.7430823930331583,
        "TOPIX": -0.14,
        "KOSPI": 0.32,
        "TX": -0.2909090909090861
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
      "center": 41357.918448232034,
      "delta": 238.36844823203145,
      "return_pct": 0.579696149962807,
      "formula": "0.75 * V2 return",
      "limitation": "Post-replay candidate; prospective evaluation required."
    }
  },
  "interval": null,
  "confidence": null,
  "formal_sample_eligible": false,
  "note": "Experimental models; consumer must verify target trading day, publication cutoff and original ledger timing."
}

[RESEARCH_STATE]
Decision WAIT. Official opening audit 41118.57; scoreboard formal n=2, replay n=1; no model promotion. Morning public original: low open then reclaim prior close supports recovery; daily close 41540.04 supports recovery, intraday sequence after 09:05 unverified; no ACT. TAIEX high 42291.2, 2330 close 2280, sector semiconductor +0.95% vs index +1.02%; electronics components +3.58%. 
H1 WATCH: broadening beyond semiconductor; next 08:40 check SOX, TSM ADR, Asian early quotes; after open check breadth and 2330 above 2280; invalidated by breadth deterioration and loss of 41540.04.
H2 WATCH: leverage contraction supports stability; 00631L margin -16757 lots, five-day -126177; check completed TX return against matched settlement at 08:40; invalidated by renewed price weakness and margin expansion; margin confirmed after close.
H3 WATCH: component relative strength; 2313, 2367, 3491 watch only; check overseas tech signals at 08:40 and relative performance after open; invalidated by reversal of relative strength. All expire 2026-12-02 close. No ACT. No private data.
