# OPEN-20261208-AM
Target trading day: 2026-12-08
Source ref 17098453afbd2d1cff3ca56b1a864326e3508393

偏空等待。費半及台指夜盤同步負向，台積電前日收最低；無足夠交易優勢，不建立 ACT。

[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-07",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 38886.28,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 38886.28,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 38509.51950656627,
      "delta": -376.7604934337287,
      "return_pct": -0.9688776952532674,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 38534,
      "settlement_reference": {
        "status": "PASS",
        "price": 38911,
        "source": "TAIFEX futDataDown",
        "source_date": "2026-12-07",
        "delivery_month": "202612",
        "night_price": 38534,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-08T04:59:58.445000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 38211.51104154146,
      "delta": -674.7689584585387,
      "return_pct": -1.7352365884793866,
      "inputs": {
        "SP500": -1.0213659311424927,
        "SOX": -3.9587240460698503,
        "TOPIX": -0.88,
        "KOSPI": -0.14,
        "TX": -0.9688776952532674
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
      "center": 38380.20328115609,
      "delta": -506.0767188439065,
      "return_pct": -1.30142744135954,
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
日期：2026-12-08
來源：17098453afbd2d1cff3ca56b1a864326e3508393
父原稿 predictions/2026-12-07/evening.md 讀取404，未重建。
假說：弱勢延續；若大盤收復38886.28且2330收復2140、市場廣度改善，則偏空假說受反證。09:05後觀察，若再失守前收則修復假說失效；到期當日收盤。等待，無ACT。日經延遲，資料部分完整；預測未校準，正式資格待核實。
