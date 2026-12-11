# OPEN-20261211-PM
Source ref f368df12d6f82a1325e402688cfbfadca3af5c6b

Fact: 12/11 開37758.85、收36814.39（-5.31%），45漲1009跌。晨報偏空獲支持；廣度修復及中小半導體假說失效，正二信用背離獲支持。官方審計開盤及六核心收盤PASS。資料 DATA_PARTIAL，VIX延遲。Inference: 法人現貨撤資與ETF信用背離顯示風險尚未解除；獨立新聞證據待核。Hypothesis: 等待下一交易日廣度修復，不建立ACT。12/12及13休市，不補造預測。

[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261211-PM",
  "parent_report_id": "OPEN-20261211-AM",
  "parent_ref": "f368df12d6f82a1325e402688cfbfadca3af5c6b:predictions/2026-12-11/morning.md",
  "updated_at_taipei": "2026-12-11T22:55:04+08:00",
  "candidates": [
    {
      "idea_id": "20261211-breadth",
      "claim": "急跌後廣度修復待驗證",
      "evidence": [
        {
          "source": "f368df12d6f82a1325e402688cfbfadca3af5c6b:reports/2026-12-11/evening.json",
          "time": "2026-12-11T22:52:11.793938+08:00",
          "detail": "收36814.39，45漲1009跌；前一假說失效"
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
    "completed_night_input 缺失與V1來源一致性",
    "週末休市，12/14再驗證"
  ],
  "corrections_applied": []
}
```

[PREDICTION_LEDGER]
晨報引用，非新預測：f368df12d6f82a1325e402688cfbfadca3af5c6b:reports/2026-12-11/morning.json
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-10",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 38880.12,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 38880.12,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 37609.99084890167,
      "delta": -1270.1291510983356,
      "return_pct": -3.266783001437079,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 37695,
      "settlement_reference": {
        "status": "PASS",
        "price": 38968,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-10",
        "delivery_month": "202612",
        "night_price": 37695,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-11T04:59:59.498000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 37453.33784392551,
      "delta": -1426.7821560744924,
      "return_pct": -3.6696958653278102,
      "inputs": {
        "SP500": -2.913997868886109,
        "SOX": -4.694275904362244,
        "TOPIX": -2.27,
        "KOSPI": -3.88,
        "TX": -3.266783001437079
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
      "center": 37810.03338294413,
      "delta": -1070.0866170558684,
      "return_pct": -2.7522718989958577,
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
來源 f368df12d6f82a1325e402688cfbfadca3af5c6b:ledger/model_scoreboard.json；正式分類照錄，資格待核。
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
