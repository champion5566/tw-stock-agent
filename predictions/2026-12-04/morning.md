# 2026-12-04 Morning
OPEN-20261204-AM
Source ref d855c43ef1afc35e3344bf61f5f6117475ffe74a

[PREDICTION_LEDGER]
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
上一交易日夜報原稿讀取 404，未重建。主判等待。費半、韓國及台指夜盤偏多，TOPIX偏弱；昨日廣度改善但核心個股量比偏低。假說：反彈延續須有廣度確認。09:05後觀察指數突破42212.98及台積電2330；若高開跌回42043.09則放棄追價，重新站穩昨日高點且廣度改善為反證。到期今日收盤。無正式ACT。資料部分缺漏，日經延遲；正式資格待核實。
