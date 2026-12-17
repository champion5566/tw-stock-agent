# OPEN-20261217-PM
Source ref 620c5c8a07ebe7ea2065079797efc95911cb1bf4

2026-12-17｜資料包22:53:54生成，稽核發布22:53:59，cutoff PASS。開37487.85，收38267.23，841漲189跌。主判：廣度修復但外資期貨淨空101935口，等待續強，不新增ACT。晨報原稿404，斷鏈；晨報JSON非原稿。夜盤39343（22:53:53），契約月份缺失，不換算現貨。

[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261217-PM",
  "parent_report_id": null,
  "parent_ref": null,
  "updated_at_taipei": "2026-12-17T23:03:48+08:00",
  "candidates": [
    {
      "idea_id": "20261217-breadth",
      "claim": "廣度修復延續需確認突破38411.45",
      "evidence": [
        {
          "source": "620c5c8a07ebe7ea2065079797efc95911cb1bf4:reports/2026-12-17/evening.json",
          "time": "2026-12-17T22:52:38+08:00",
          "fact": "841漲189跌，收38267.23"
        }
      ],
      "status": "wait",
      "next_check": "12/18 08:40海外收盤，盤中突破38411.45且廣度正向；收盤到期",
      "falsifier": "跌破37487.85",
      "change_reason": "state_initialised_now"
    },
    {
      "idea_id": "20261217-credit",
      "claim": "ETF信用修復待延續",
      "evidence": [
        {
          "source": "620c5c8a07ebe7ea2065079797efc95911cb1bf4:reports/2026-12-17/evening.json",
          "time": "2026-12-17T22:52:14+08:00",
          "fact": "00631L融資-12253，法人+63256972股"
        }
      ],
      "status": "wait",
      "next_check": "12/18 08:40夜盤，盤中守22.92並於盤後核對融資；收盤到期",
      "falsifier": "跌破22.92或價跌融資增加",
      "change_reason": "state_initialised_now"
    },
    {
      "idea_id": "20261217-divergence",
      "claim": "中美晶弱勢背離待修復",
      "evidence": [
        {
          "source": "620c5c8a07ebe7ea2065079797efc95911cb1bf4:reports/2026-12-17/evening.json",
          "time": "2026-12-17T22:52:14+08:00",
          "fact": "5483收142，量比3.27，法人-3383798股，融資+941"
        }
      ],
      "status": "wait",
      "next_check": "12/18 08:40半導體海外訊號，盤中收復147並核對盤後法人；收盤到期",
      "falsifier": "跌破141，或法人續賣且融資增加",
      "change_reason": "state_initialised_now"
    }
  ],
  "pending_checks": [
    "晨報原稿404，斷鏈",
    "夜盤契約月份缺失，不映射現貨",
    "正式樣本資格與計分板分類矛盾"
  ],
  "corrections_applied": [
    "state_initialised_now"
  ]
}
```

[PREDICTION_LEDGER]
晨報引用（非新預測）：620c5c8a07ebe7ea2065079797efc95911cb1bf4:reports/2026-12-17/morning.json
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-16",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 36866.52,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 36866.52,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 37800.31737227068,
      "delta": 933.7973722706811,
      "return_pct": 2.5329143414422717,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 37849,
      "settlement_reference": {
        "status": "PASS",
        "price": 36914,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-16",
        "delivery_month": "202701",
        "night_price": 37849,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-17T04:59:59.998000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 38094.712464039505,
      "delta": 1228.1924640395082,
      "return_pct": 3.3314575502095356,
      "inputs": {
        "SOX": 5.992396453740501,
        "TOPIX": 0.99,
        "KOSPI": 1.7,
        "TX": 2.5329143414422717
      },
      "weights": {
        "SOX": 0.3157894736842105,
        "TOPIX": 0.10526315789473684,
        "KOSPI": 0.15789473684210525,
        "TX": 0.42105263157894735
      },
      "formula": "weighted_mean_of_available_returns",
      "limitation": "Heuristic weights; overlapping signals; not calibrated."
    },
    "V3-SHRINK-075": {
      "center": 37787.664348029626,
      "delta": 921.1443480296314,
      "return_pct": 2.498593162657152,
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

[ROLLING_ERROR_LOG]
計分板原值（分類尚待核對，非自行結算）：
```json
{
  "n": 5,
  "models": {
    "V0-CARRY": {
      "n": 5,
      "mae": 588.7020000000005,
      "bias": 137.14199999999983,
      "direction_rate": 0,
      "mae_vs_v0": 0
    },
    "V1-TX-ZERO-BASIS": {
      "n": 5,
      "mae": 154.8642620197308,
      "bias": 92.98808993744751,
      "direction_rate": 1,
      "mae_vs_v0": -433.8377379802696
    },
    "V2-CROSS-BLEND": {
      "n": 5,
      "mae": 324.70529439031816,
      "bias": 80.43670602535857,
      "direction_rate": 1,
      "mae_vs_v0": -263.99670560968224
    },
    "V3-SHRINK-075": {
      "n": 5,
      "mae": 116.8268239703917,
      "bias": 94.6130295190189,
      "direction_rate": 1,
      "mae_vs_v0": -471.8751760296087
    }
  },
  "leading_model": "INSUFFICIENT_SAMPLE",
  "leading_model_paired_n": 5
}
```
晨報 formal_sample_eligible=false，計分板列入正式日期，保留矛盾，不更換主模型。
