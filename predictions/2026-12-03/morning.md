# 2026-12-03 morning
OPEN-20261203-AM
Source ref 45a98cda0b51ccd02ff6799e9232606187eeb166
Source: reports/2026-12-03/morning.json; generated 2026-12-03T08:28:15.245913+08:00; DATA_PARTIAL; publication status PENDING_PUSH_AND_READBACK; formal eligibility false in source, pending independent adjudication.
WAIT. V1 41529.91954520028, V2 41152.47740032616, V3 41177.36055024462. Uncalibrated. SOX -2.59%, TSM ADR -2.04%, TOPIX +1.06%, KOSPI +1.09%; matched TX settlement restored. Prior breadth weak; no ACT.
 
[PREDICTION_LEDGER]
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-02",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 41252.01,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 41252.01,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 41529.91954520028,
      "delta": 277.90954520028026,
      "return_pct": 0.6736872826324847,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 41394,
      "settlement_reference": {
        "status": "PASS",
        "price": 41117,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-02",
        "delivery_month": "202612",
        "night_price": 41394,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-03T04:59:58.186000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 41152.47740032616,
      "delta": -99.53259967383929,
      "return_pct": -0.2412793938376243,
      "inputs": {
        "SP500": -0.039712995461160805,
        "SOX": -2.5942288570585337,
        "TOPIX": 1.06,
        "KOSPI": 1.09,
        "TX": 0.6736872826324847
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
      "center": 41177.36055024462,
      "delta": -74.64944975537713,
      "return_pct": -0.18095954537821823,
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
Parent 45a98cda0b51ccd02ff6799e9232606187eeb166:predictions/2026-12-02/evening.md (pinned tree reference).
H1 WATCH: semiconductor resilience weakened by US semiconductor decline; after 09:05 observe 2330 reclaim 2350 and improving breadth; invalidated below 2280 or renewed breadth weakness.
H2 WATCH: matched TX settlement restored, positive night return; leverage contraction remains a hypothesis, invalidated by falling price with renewed margin expansion.
H3 WATCH: component rebound unconfirmed; 3707 reclaim 53 and 5483 reclaim 154; invalidated below 50.5/147.5 respectively.
Index recovery above 41252.01 with breadth improvement after 09:05 is evidence against continued weakness; loss of 40884.15 invalidates recovery. All expire 2026-12-03 close. No ACT.
