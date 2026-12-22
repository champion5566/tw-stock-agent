# OPEN-20261222-AM
Source ref c04e4188a151a1c821437263c6666bb09fbd94b4

主判：偏弱整理，等待確認，不新增ACT。正式包08:28:25發布，cutoff PASS，DATA_PARTIAL（日經延遲）。昨收39520.69，上漲868家、下跌157家；費半-0.67%、TSM ADR+0.84%、KOSPI-1.07%、TOPIX+0.55%。V1同契約基準PASS，信心區間未校準。前夜原稿404，交接斷鏈，不重建。

[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-21",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 39520.69,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 39520.69,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 39508.801694575355,
      "delta": -11.888305424647115,
      "return_pct": -0.030081219292088512,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 39880,
      "settlement_reference": {
        "status": "PASS",
        "price": 39892,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-21",
        "delivery_month": "202701",
        "night_price": 39880,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-22T04:59:59.425000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 39407.177011657004,
      "delta": -113.51298834299814,
      "return_pct": -0.28722420672057264,
      "inputs": {
        "SP500": 0.6550871911447986,
        "SOX": -0.6748202618699239,
        "TOPIX": 0.55,
        "KOSPI": -1.07,
        "TX": -0.030081219292088512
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
      "center": 39435.55525874276,
      "delta": -85.13474125724751,
      "return_pct": -0.2154181550404295,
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
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261222-AM",
  "parent_report_id": null,
  "parent_ref": null,
  "updated_at_taipei": "2026-12-22T08:38:25.763+08:00",
  "state_initialised_now": true,
  "handoff_status": "PARENT_MISSING",
  "candidates": [
    {
      "idea_id": "20261222-breadth",
      "hypothesis": "昨日廣度修復後，今日海外分歧可能導致整理",
      "trigger": "站穩39621.2且上漲家數多於下跌",
      "counterevidence": "跌破39520.69且廣度轉弱",
      "invalidation": "跌破38759.42",
      "expiry": "2026-12-22T13:30:00+08:00"
    },
    {
      "idea_id": "20261222-5483",
      "hypothesis": "中美晶法人買超且融資下降，觀察延續",
      "trigger": "站穩151",
      "counterevidence": "法人轉賣且融資增加",
      "invalidation": "跌破143.5",
      "expiry": "2026-12-22T13:30:00+08:00"
    }
  ],
  "pending_checks": [
    "09:05檢查廣度及前收",
    "盤後檢查法人與融資"
  ],
  "corrections_applied": []
}
```

[ROLLING_ERROR_LOG]
Verified scoreboard at c04e4188a151a1c821437263c6666bb09fbd94b4:ledger/model_scoreboard.json: formal n=14, V1 n=12; insufficient sample. Recent MAE V0 504.0419999999998, V1 301.0298198337288, V2 380.7915426908381, V3 193.43898713061935.
