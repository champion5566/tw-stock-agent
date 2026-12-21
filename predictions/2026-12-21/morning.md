# OPEN-20261221-AM
Source ref a0c1d87f2510aa3c6806fc741319c9fb21e0675a
發布 2026-12-21T08:28:27+08:00；cutoff PASS；DATA_PARTIAL（日經延遲）。主判：偏多開盤，等待廣度確認，不追價。Fact：夜盤+2.1740814376823625%，費半+0.14125579616419692%，TSM ADR -0.56%，TOPIX +1.33%，KOSPI +0.82%。Inference：期貨強於半導體，傳導不均。Hypothesis：站穩39030.44且廣度改善才支持續強，跌破38131.29失效；09:05後觀察，13:30到期。無ACT。

| 代號 | 收盤 |
|---|---:|
| 0050 | 90.00 |
| 006208 | 202.55 |
| 00631L | 23.79 |
| 2330 | 2125.00 |
| 3707 | 44.85 |
| 5483 | 144.50 |

[PREDICTION_LEDGER]
```json
{
    "warnings": [],
    "status": "UNCALIBRATED",
    "previous_session": "2026-12-18",
    "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
    "previous_close": 38437.38,
    "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
    "v1_status": "PASS",
    "models": {
      "V0-CARRY": {
        "center": 38437.38,
        "delta": 0,
        "return_pct": 0,
        "formula": "previous_close"
      },
      "V1-TX-ZERO-BASIS": {
        "center": 39273.03994371143,
        "delta": 835.6599437114346,
        "return_pct": 2.1740814376823625,
        "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
        "night_last": 39571.0,
        "settlement_reference": {
          "status": "PASS",
          "price": 38729.0,
          "source": "TAIFEX DailyMarketReportFut",
          "source_date": "2026-12-18",
          "delivery_month": "202701",
          "night_price": 39571.0,
          "contract_match": "broker_delivery_month"
        },
        "source": "Shioaji_futures_snapshot",
        "trade_time": "2026-12-19T04:59:59.478000+08:00",
        "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
      },
      "V2-CROSS-BLEND": {
        "center": 38914.30056629169,
        "delta": 476.92056629169383,
        "return_pct": 1.240772826586231,
        "inputs": {
          "SP500": 1.4552702532805384,
          "SOX": 0.14125579616419692,
          "TOPIX": 1.33,
          "KOSPI": 0.82,
          "TX": 2.1740814376823625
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
        "center": 38795.07042471877,
        "delta": 357.6904247187679,
        "return_pct": 0.9305796199396732,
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
  "report_id": "OPEN-20261221-AM",
  "parent_report_id": "OPEN-20261218-PM",
  "parent_ref": "a0c1d87f2510aa3c6806fc741319c9fb21e0675a:predictions/2026-12-18/evening.md",
  "updated_at_taipei": "2026-12-21T08:42:11.486+08:00",
  "candidates": [
    {
      "idea_id": "20261217-breadth",
      "claim": "反彈轉區間，需重新站穩39030.44",
      "evidence": [
        {
          "source": "91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:reports/2026-12-18/evening.json",
          "time": "2026-12-18T22:55:10.918153+08:00",
          "fact": "開39030.44，高39409.04，低38131.29，收38437.38；600漲411跌"
        },
        {
          "source": "a0c1d87f2510aa3c6806fc741319c9fb21e0675a:reports/2026-12-21/morning.json",
          "time": "2026-12-21T08:28:22.681975+08:00",
          "fact": "TX +2.1740814376823625%, SOX +0.14125579616419692%, TSM ADR -0.56%; TOPIX +1.33%, KOSPI +0.82%"
        }
      ],
      "status": "wait",
      "next_check": "09:05後站穩39030.44且廣度正向；跌破38131.29失效",
      "falsifier": "跌破38131.29",
      "change_reason": "承接前夜，夜盤強於費半及ADR，等待現貨驗證",
      "expiry": "2026-12-21T13:30:00+08:00"
    },
    {
      "idea_id": "20261217-credit",
      "claim": "正二信用修復延續但價格回吐",
      "evidence": [
        {
          "source": "91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:reports/2026-12-18/evening.json",
          "time": "2026-12-18T22:55:10.918153+08:00",
          "fact": "00631L收23.79，低23.62，融資-20483，法人+126882202股"
        },
        {
          "source": "a0c1d87f2510aa3c6806fc741319c9fb21e0675a:reports/2026-12-21/morning.json",
          "time": "2026-12-21T08:28:22.681975+08:00",
          "fact": "00631L 23.79，夜盤偏多但費半近乎持平"
        }
      ],
      "status": "wait",
      "next_check": "09:05後守23.62，盤後核對融資；跌破23.62或價跌融資增加反證",
      "falsifier": "跌破23.62或價跌融資增加",
      "change_reason": "承接前夜，夜盤強於費半及ADR，等待現貨驗證",
      "expiry": "2026-12-21T13:30:00+08:00"
    },
    {
      "idea_id": "20261217-divergence",
      "claim": "中美晶籌碼改善但147未守住",
      "evidence": [
        {
          "source": "91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:reports/2026-12-18/evening.json",
          "time": "2026-12-18T22:55:10.918153+08:00",
          "fact": "5483收144.5，高149，低143，法人+2307098股，融資-697"
        },
        {
          "source": "a0c1d87f2510aa3c6806fc741319c9fb21e0675a:reports/2026-12-21/morning.json",
          "time": "2026-12-21T08:28:22.681975+08:00",
          "fact": "5483 144.5，法人+2307098股、融資-697；MU -6.22%"
        }
      ],
      "status": "wait",
      "next_check": "09:05後站穩147，盤後核對法人；跌破143或法人轉賣且融資增加反證",
      "falsifier": "跌破143或法人續賣且融資增加",
      "change_reason": "承接前夜，夜盤強於費半及ADR，等待現貨驗證",
      "expiry": "2026-12-21T13:30:00+08:00"
    }
  ],
  "pending_checks": [
    "09:05後站穩39030.44且廣度正向；跌破38131.29失效",
    "09:05後守23.62，盤後核對融資；跌破23.62或價跌融資增加反證",
    "09:05後站穩147，盤後核對法人；跌破143或法人轉賣且融資增加反證"
  ],
  "corrections_applied": [
    "發布稽核PASS 08:28:27；日經延遲排除；不重算模型"
  ]
}
```

[ROLLING_ERROR_LOG]
來源 a0c1d87f2510aa3c6806fc741319c9fb21e0675a:ledger/model_scoreboard.json；正式近5筆MAE V0 517.0899999999995、V1 277.8971439987319、V2 455.0719368324368、V3 212.03145262432662；INSUFFICIENT_SAMPLE。不重算。
