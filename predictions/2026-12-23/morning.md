# OPEN-20261223-AM
Source ref 5b4b02c4ed9ca37949b448eda4fcb63dffd0bfed

發布稽核 PASS 08:28:24；cutoff PASS；DATA_PARTIAL。昨夜原稿404，parent_ref=null，parent_report_id=null，研究重新初始化。
主判偏空開盤，等待現貨修復，不追價。費半-4.57%、TSM ADR-3.06%、台指夜盤-0.858%，韓國+2.23%、TOPIX-0.24%。標普正式收盤缺失，V2四因子重新分配；日經延遲。昨日加權38667.49，低38549.58，上市453漲522跌。收復前收且廣度改善才支持開低走高；跌破前低且廣度惡化則失效。無ACT。

[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-22",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 38667.49,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 38667.49,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 38335.708114884656,
      "delta": -331.78188511534245,
      "return_pct": -0.8580383291373339,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 38592,
      "settlement_reference": {
        "status": "PASS",
        "price": 38926,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-22",
        "delivery_month": "202701",
        "night_price": 38592,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-23T04:59:58.647000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 38095.84620335943,
      "delta": -571.6437966405647,
      "return_pct": -1.4783576504204576,
      "inputs": {
        "SOX": -4.572414787481671,
        "TOPIX": -0.24,
        "KOSPI": 2.23,
        "TX": -0.8580383291373339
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
      "center": 38238.757152519574,
      "delta": -428.732847480424,
      "return_pct": -1.1087682378153432,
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
  "report_id": "OPEN-20261223-AM",
  "parent_report_id": null,
  "parent_ref": null,
  "updated_at_taipei": "2026-12-23T08:41:24+08:00",
  "state_initialised_now": true,
  "candidates": [
    {
      "idea_id": "20261223-breadth",
      "hypothesis": "弱勢開盤後觀察廣度修復",
      "trigger": "收復38667.49且上漲家數超過下跌家數",
      "counterevidence": "跌破38549.58且廣度惡化",
      "invalidation": "跌破38549.58且廣度惡化",
      "expiry": "2026-12-23T13:30:00+08:00"
    },
    {
      "idea_id": "20261223-relative",
      "hypothesis": "華通及燿華相對抗跌待驗證",
      "trigger": "華通站穩190或燿華站穩38.05且量價配合",
      "counterevidence": "華通跌破175或燿華跌破35.45",
      "expiry": "2026-12-23T13:30:00+08:00"
    }
  ],
  "pending_checks": [
    "盤中廣度與前低",
    "盤後法人與融資"
  ],
  "corrections_applied": []
}
```

[ROLLING_ERROR_LOG]
固定SHA ledger/model_scoreboard.json：近五筆MAE V0 469.912000000001，V1 356.7959029273246，V2 380.9275270156868，V3 231.72847537425696；樣本不足，未校準。
