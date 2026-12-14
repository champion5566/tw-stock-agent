# OPEN-20261214-AM
Source ref 6e6075bcbccdb350880bb6d88abb83dc1c2af635

Fact: 12/11收36814.39；今日08:28資料 DATA_PARTIAL，日經延遲；V1模型PASS但外層 completed_night_input=null。Inference: 海外反彈支持開高假說，尚未獨立核實，不確認反轉。Hypothesis: 等待收復37758.85且廣度轉正；跌破36743.82或廣度仍負為反證。今日收盤到期。無ACT。

[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-11",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 36814.39,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 36814.39,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 37599.62656453645,
      "delta": 785.236564536448,
      "return_pct": 2.132960955040808,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 37301,
      "settlement_reference": {
        "status": "PASS",
        "price": 36522,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-11",
        "delivery_month": "202612",
        "night_price": 37301,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-12T04:59:55.177000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 37727.952536999685,
      "delta": 913.5625369996851,
      "return_pct": 2.481536532317076,
      "inputs": {
        "SP500": 0.2781509038466634,
        "SOX": 4.239815350361398,
        "TOPIX": 0.92,
        "KOSPI": 1.67,
        "TX": 2.132960955040808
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
      "center": 37499.56190274977,
      "delta": 685.1719027497633,
      "return_pct": 1.861152399237807,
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
  "report_id": "OPEN-20261214-AM",
  "parent_report_id": "OPEN-20261211-PM",
  "parent_ref": "6e6075bcbccdb350880bb6d88abb83dc1c2af635:predictions/2026-12-11/evening.md",
  "updated_at_taipei": "2026-12-14T08:43:41+08:00",
  "candidates": [
    {
      "idea_id": "20261211-breadth",
      "claim": "急跌後廣度修復待驗證",
      "evidence": [
        {
          "source": "f368df12d6f82a1325e402688cfbfadca3af5c6b:reports/2026-12-11/evening.json",
          "time": "2026-12-11T22:52:11.793938+08:00",
          "detail": "收36814.39，45漲1009跌；前一假說失效"
        },
        {
          "source": "6e6075bcbccdb350880bb6d88abb83dc1c2af635:reports/2026-12-14/morning.json",
          "time": "2026-12-14T08:28:23.063180+08:00",
          "detail": "SOX +4.24%, TOPIX +0.92%, KOSPI +1.67%; 現貨待驗"
        }
      ],
      "status": "WATCH",
      "next_check": "12/14 08:40海外訊號；盤中收復37758.85且廣度轉正",
      "falsifier": "跌破36743.82或廣度仍負",
      "change_reason": "舊idea 20261210-breadth 已到期且失效",
      "expiry": "2026-12-14 close"
    },
    {
      "idea_id": "20261211-credit",
      "claim": "正二信用背離仍在",
      "evidence": [
        {
          "source": "f368df12d6f82a1325e402688cfbfadca3af5c6b:reports/2026-12-11/evening.json",
          "time": "2026-12-11T22:52:11.793938+08:00",
          "detail": "00631L收21.6，法人淨賣272828021股，融資+255"
        },
        {
          "source": "6e6075bcbccdb350880bb6d88abb83dc1c2af635:reports/2026-12-14/morning.json",
          "time": "2026-12-14T08:28:23.063180+08:00",
          "detail": "V1 +2.132960955040808%，外層 completed_night_input=null；盤後融資待驗"
        }
      ],
      "status": "WATCH",
      "next_check": "12/14 08:40核完整夜盤，盤後核融資",
      "falsifier": "價格修復且融資收縮",
      "change_reason": "舊idea 20261210-credit 獲支持但已到期",
      "expiry": "2026-12-14 close"
    },
    {
      "idea_id": "20261211-smallsemi",
      "claim": "中小半導體修復失敗，待重新止穩",
      "evidence": [
        {
          "source": "f368df12d6f82a1325e402688cfbfadca3af5c6b:reports/2026-12-11/evening.json",
          "time": "2026-12-11T22:52:11.793938+08:00",
          "detail": "3707收43.9、5483收137，均法人賣超"
        },
        {
          "source": "6e6075bcbccdb350880bb6d88abb83dc1c2af635:reports/2026-12-14/morning.json",
          "time": "2026-12-14T08:28:23.063180+08:00",
          "detail": "MU +6.62%, AVGO +8.72%；現貨待驗"
        }
      ],
      "status": "WATCH",
      "next_check": "12/14 08:40海外半導體；盤中收復47.8及144",
      "falsifier": "跌破12/11低點43.7或134.5",
      "change_reason": "舊idea 20261210-smallsemi 失效且到期",
      "expiry": "2026-12-14 close"
    }
  ],
  "pending_checks": [
    "正式資格與計分板分類不一致",
    "completed_night_input 缺失與V1來源一致性"
  ],
  "corrections_applied": []
}
```

[ROLLING_ERROR_LOG]
來源 6e6075bcbccdb350880bb6d88abb83dc1c2af635:ledger/model_scoreboard.json；資格待核。
```json
{
  "date": "2026-12-11",
  "actual": 37758.85,
  "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-11",
  "original_ref": "5dfdcf96fd082e564f097aef9f3cc39ba7903e2d:ledger/opening/2026-12-11.json",
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "scores": {
    "V0-CARRY": {
      "signed_error": 1121.270000000004,
      "absolute_error": 1121.270000000004,
      "direction_match": false
    },
    "V1-TX-ZERO-BASIS": {
      "signed_error": -148.8591510983315,
      "absolute_error": 148.8591510983315,
      "direction_match": true
    },
    "V2-CROSS-BLEND": {
      "signed_error": -305.5121560744883,
      "absolute_error": 305.5121560744883,
      "direction_match": true
    },
    "V3-SHRINK-075": {
      "signed_error": 51.183382944131154,
      "absolute_error": 51.183382944131154,
      "direction_match": true
    }
  }
}

```
