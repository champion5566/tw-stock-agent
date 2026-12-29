# OPEN-20261229-AM
Source ref 884c4d6fecc135db79570d64f11847e3118b012c
2026-12-29 morning REPORT；發布08:28:26，cutoff PASS，DATA_PARTIAL。主判偏多開盤但等待承接。費半+0.84%、台指夜盤+1.6955%、KOSPI+0.96%，標普-0.16%，日本因子缺失。觀察38040.02及廣度，若開高跌回37870.34且廣度轉負則反證；收盤到期。無ACT。前夜三項研究承接如下。
| 代號 | 收盤 |
|---|---:|
| 0050 | 88.85 |
| 006208 | 199.90 |
| 00631L | 23.16 |
| 2330 | 2120.00 |
| 3707 | 43.15 |
| 5483 | 148.50 |
[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-28",
  "source": "FinMind TaiwanStockPrice TAIEX",
  "previous_close": 37870.34,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 37870.34,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 38512.4298549351,
      "delta": 642.0898549351041,
      "return_pct": 1.6954953531843175,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 38627,
      "settlement_reference": {
        "status": "PASS",
        "price": 37983,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-28",
        "delivery_month": "202701",
        "night_price": 38627,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-29T04:59:58.264000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 38318.93183775372,
      "delta": 448.59183775372367,
      "return_pct": 1.1845466339983466,
      "inputs": {
        "SP500": -0.16094836924291922,
        "SOX": 0.8398041592897698,
        "KOSPI": 0.96,
        "TX": 1.6954953531843175
      },
      "weights": {
        "SP500": 0.05555555555555556,
        "SOX": 0.3333333333333333,
        "KOSPI": 0.16666666666666666,
        "TX": 0.4444444444444445
      },
      "formula": "weighted_mean_of_available_returns",
      "limitation": "Heuristic weights; overlapping signals; not calibrated."
    },
    "V3-SHRINK-075": {
      "center": 38206.78387831529,
      "delta": 336.44387831529707,
      "return_pct": 0.88840997549876,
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
  "report_id": "OPEN-20261229-AM",
  "parent_report_id": "OPEN-20261228-PM",
  "parent_ref": "884c4d6fecc135db79570d64f11847e3118b012c:predictions/2026-12-28/evening.md",
  "updated_at_taipei": "2026-12-29T08:43:05.860+08:00",
  "candidates": [
    {
      "idea_id": "20261223-breadth",
      "claim": "廣度修復未確認，明日觀察是否收復38040.02且漲家多於跌家",
      "evidence": {
        "source": "5d2dab8ecdc65f3688eac6dc619ef0d732807156:reports/2026-12-28/evening.json",
        "time": "2026-12-28T22:52:26.512329+08:00",
        "facts": {
          "close": 37870.34,
          "low": 37208.29,
          "advances": 260,
          "declines": 735
        }
      },
      "status": "prior_trigger_not_met",
      "next_check": "12/29 08:40海外風險及09:05廣度，收盤確認38040.02",
      "falsifier": "收盤低於37460.48且廣度負向",
      "change_reason": "盤中破37460.48，收盤收回；盤中廣度未核，收盤廣度負向",
      "expiry": "2026-12-29 close"
    },
    {
      "idea_id": "20261223-relative",
      "claim": "華通燿華守住門檻，觀察相對強勢能否延續",
      "evidence": {
        "source": "5d2dab8ecdc65f3688eac6dc619ef0d732807156:reports/2026-12-28/evening.json",
        "time": "2026-12-28T22:52:26.512329+08:00",
        "facts": {
          "close_2313": 175.5,
          "close_2367": 36.8
        }
      },
      "status": "prior_trigger_met",
      "next_check": "12/29 08:40產業消息，收盤守175及35.45",
      "falsifier": "任一收盤跌破175或35.45",
      "change_reason": "兩者收盤守門檻",
      "expiry": "2026-12-29 close"
    },
    {
      "idea_id": "20261223-credit",
      "claim": "正二價跌資增，觀察信用壓力是否重新消化",
      "evidence": {
        "source": "5d2dab8ecdc65f3688eac6dc619ef0d732807156:reports/2026-12-28/evening.json",
        "time": "2026-12-28T22:52:26.512329+08:00",
        "facts": {
          "close": 23.16,
          "margin_change": 104
        }
      },
      "status": "prior_falsified",
      "next_check": "12/29 08:40夜盤風險，盤後守22.30且融資不增",
      "falsifier": "跌破22.30或價跌資增",
      "change_reason": "價跌且融資增加104",
      "expiry": "2026-12-29 close"
    }
  ],
  "pending_checks": [
    "09:05 廣度及38040.02承接；收盤驗證三項原假說",
    "日本因子缺失，勿視為零報酬；盤後核對信用籌碼"
  ],
  "corrections_applied": [
    "V1沿用晨報同契約日結算報酬率映射，不以夜盤絕對點位代替現貨",
    "V2僅四因子，沿用包內有效權重"
  ]
}
```
[ROLLING_ERROR_LOG]
884c4d6fecc135db79570d64f11847e3118b012c:ledger/model_scoreboard.json
正式18筆，配對16筆，INSUFFICIENT_SAMPLE。近五筆MAE V0 202.30800000000164；V1 366.0402562252493；V2 280.09792564574747；V3 223.00727434680593。
