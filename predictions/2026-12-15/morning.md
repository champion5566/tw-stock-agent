# OPEN-20261215-AM
Source ref c35aaa4540e498391359e13348ea5b6842bf2478
資料生成 2026-12-15T08:28:20.914415+08:00；08:38截止；08:52後出報，非準時08:40。DATA_PARTIAL；正式樣本資格 false。
主判：偏空等待，不新增 ACT。費半及台指夜盤下跌，日韓偏弱；昨日廣度354漲656跌。V1採同契約結算基準。前日夜報404，未承接。
[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-14",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 37028.17,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 37028.17,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 36555.138720892624,
      "delta": -473.03127910737385,
      "return_pct": -1.2774902975420388,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 36630,
      "settlement_reference": {
        "status": "PASS",
        "price": 37104,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-14",
        "delivery_month": "202612",
        "night_price": 36630,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-15T04:59:58.795000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 36378.61290996724,
      "delta": -649.5570900327584,
      "return_pct": -1.7542241218854644,
      "inputs": {
        "SP500": -1.1546544259772085,
        "SOX": -3.0733176052326283,
        "TOPIX": -0.52,
        "KOSPI": -1.41,
        "TX": -1.2774902975420388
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
      "center": 36541.00218247543,
      "delta": -487.16781752456774,
      "return_pct": -1.3156680914140984,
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
  "report_id": "OPEN-20261215-AM",
  "parent_report_id": null,
  "updated_at_taipei": "2026-12-15T08:52:03+08:00",
  "candidates": [
    {
      "idea_id": "20261215-breadth",
      "claim": "海外偏空且昨日廣度弱，開低後修復須廣度確認",
      "evidence": [
        {
          "source": "c35aaa4540e498391359e13348ea5b6842bf2478:reports/2026-12-15/morning.json",
          "time": "2026-12-15T08:28:20.914415+08:00",
          "detail": "SOX -3.07%; TWSE 354 advances / 656 declines"
        }
      ],
      "status": "WATCH",
      "next_check": "09:15 觀察是否收復昨收37028.17且廣度轉正；今日收盤到期",
      "falsifier": "收復昨收且廣度轉正",
      "change_reason": "state_initialised_now"
    },
    {
      "idea_id": "20261215-credit",
      "claim": "正二昨日融資收縮但海外風險未解除",
      "evidence": [
        {
          "source": "c35aaa4540e498391359e13348ea5b6842bf2478:reports/2026-12-15/morning.json",
          "time": "2026-12-14",
          "detail": "00631L margin -3806"
        }
      ],
      "status": "WATCH",
      "next_check": "今日收盤檢查22.18及融資變化",
      "falsifier": "收復23.14且融資續減",
      "change_reason": "state_initialised_now"
    },
    {
      "idea_id": "20261215-smallsemi",
      "claim": "中小半導體弱於權值",
      "evidence": [
        {
          "source": "c35aaa4540e498391359e13348ea5b6842bf2478:reports/2026-12-15/morning.json",
          "time": "2026-12-14",
          "detail": "3707 close 42.65; 5483 close 133; 2330 close 2050"
        }
      ],
      "status": "WATCH",
      "next_check": "今日收盤檢查42.5及133是否守住",
      "falsifier": "3707收復45.7且5483收復142",
      "change_reason": "state_initialised_now"
    }
  ],
  "pending_checks": [
    "前日夜報原稿404，未承接",
    "今日收盤驗證三項"
  ],
  "corrections_applied": []
}
```
[ROLLING_ERROR_LOG]
已讀計分板新版累計 MAE V0 457.97333333333273, V1 297.63058611592925, V2 328.7020844656573, V3 155.63787067016287；INSUFFICIENT_SAMPLE；共同樣本7。未重算。
