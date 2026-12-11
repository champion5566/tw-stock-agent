# OPEN-20261211-AM
Source ref 0e89dfa8c7272f0ea7acc241318c23a4940ee320

主判：偏空等待。費半-4.69%、TSM ADR-5.03%、TOPIX-2.27%、KOSPI-3.88%，夜盤模型-3.266783%。日經延遲；資料部分完整，completed_night_input 為 null，V1模型欄仍有同合約結算基準，來源一致性待核。09:05後若收復39108.59且廣度改善，反證偏空；跌破38738.29或廣度轉負則放棄追價。今日收盤到期。無ACT。

[PREDICTION_LEDGER]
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

[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261211-AM",
  "parent_report_id": "OPEN-20261210-PM",
  "parent_ref": "0e89dfa8c7272f0ea7acc241318c23a4940ee320:predictions/2026-12-10/evening.md",
  "updated_at_taipei": "2026-12-11T08:40:00+08:00",
  "candidates": [
    {
      "idea_id": "20261210-breadth",
      "claim": "廣度改善但權值開高走低",
      "evidence": [
        {
          "source": "b7eb77b6cb94a83d1e5e3db163e69583caede7eb:reports/2026-12-10/evening.json",
          "time": "2026-12-10T22:52:30+08:00",
          "detail": "853漲145跌；收38880.12"
        }
      ],
      "status": "WATCH",
      "next_check": "09:05後收復39108.59且廣度正向",
      "falsifier": "跌破38738.29或廣度轉負",
      "change_reason": "海外轉弱；保留原反證及到期",
      "expiry": "2026-12-11 close"
    },
    {
      "idea_id": "20261210-credit",
      "claim": "正二信用擴張風險",
      "evidence": [
        {
          "source": "b7eb77b6cb94a83d1e5e3db163e69583caede7eb:reports/2026-12-10/evening.json",
          "time": "2026-12-10T22:52:30+08:00",
          "detail": "00631L法人淨賣45543471股，融資+5556"
        }
      ],
      "status": "WATCH",
      "next_check": "夜盤模型報酬率-3.266783%；盤後核融資",
      "falsifier": "價格修復且融資收縮",
      "change_reason": "海外轉弱；保留原反證及到期",
      "expiry": "2026-12-11 close"
    },
    {
      "idea_id": "20261210-smallsemi",
      "claim": "中小半導體修復待量能確認",
      "evidence": [
        {
          "source": "b7eb77b6cb94a83d1e5e3db163e69583caede7eb:reports/2026-12-10/evening.json",
          "time": "2026-12-10T22:52:30+08:00",
          "detail": "3707收48.15、5483收146，法人買超"
        }
      ],
      "status": "WATCH",
      "next_check": "09:05後突破49.1及149.5且量能改善",
      "falsifier": "分別跌破47.8及144",
      "change_reason": "海外轉弱；保留原反證及到期",
      "expiry": "2026-12-11 close"
    }
  ],
  "pending_checks": [
    "09:05後驗證廣度及價格",
    "正式樣本資格待核",
    "盤後核融資"
  ],
  "corrections_applied": []
}
```

[ROLLING_ERROR_LOG]
帳本來源 0e89dfa8c7272f0ea7acc241318c23a4940ee320:ledger/model_scoreboard.json；12/10實際39108.59，V1誤差595.957601232396、V2 501.2279523935431、V3 257.0959642951566；正式資格待核。
