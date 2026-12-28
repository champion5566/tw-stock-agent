# OPEN-20261228-PM
Source ref 5d2dab8ecdc65f3688eac6dc619ef0d732807156
2026-12-28 evening REPORT；發布22:52:30，cutoff PASS，DATA_READY。主判等待：開37965.71，收37870.34，低37208.29，廣度260/735；晨報偏弱方向符合，原稿08:43:33發布晚於目標，不冒稱準時。0050價跌資增、正二價跌資增，華通燿華守門檻。外資現貨小幅買超但期貨淨空98632口；夜盤38008為22:52:24盤中價，非現貨預測。無ACT。VIX延遲、日韓延遲參考、上櫃廣度缺項。明日三項條件見研究狀態。
晨報引用（非新預測）：5d2dab8ecdc65f3688eac6dc619ef0d732807156:reports/2026-12-28/morning.json
[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-24",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 38040.02,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 38040.02,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 37742.94877530232,
      "delta": -297.07122469767637,
      "return_pct": -0.7809439235249571,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 37988,
      "settlement_reference": {
        "status": "PASS",
        "price": 38287,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-24",
        "delivery_month": "202701",
        "night_price": 37988,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-25T04:59:53.033000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 37775.300225376785,
      "delta": -264.7197746232123,
      "return_pct": -0.6958980952775972,
      "inputs": {
        "SP500": 0.7114001711992834,
        "SOX": -0.8953017814252617,
        "TOPIX": 0.01,
        "KOSPI": -1.01,
        "TX": -0.7809439235249571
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
      "center": 37841.480169032584,
      "delta": -198.53983096741274,
      "return_pct": -0.5219235714581979,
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
  "report_id": "OPEN-20261228-PM",
  "parent_report_id": "OPEN-20261228-AM",
  "parent_ref": "5d2dab8ecdc65f3688eac6dc619ef0d732807156:predictions/2026-12-28/morning.md",
  "updated_at_taipei": "2026-12-28T22:56:20.991+08:00",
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
    "12/29 08:40核對美股正式收盤、同契約夜盤基準及日韓時效",
    "12/29盤後驗證三項條件"
  ],
  "corrections_applied": [
    "V1沿用晨報同契約日結算報酬率映射，不以夜盤絕對點位代替現貨"
  ]
}
```
[ROLLING_ERROR_LOG]
5d2dab8ecdc65f3688eac6dc619ef0d732807156:ledger/model_scoreboard.json
正式18筆，配對16筆，INSUFFICIENT_SAMPLE。近五筆MAE：{"V0-CARRY":202.30800000000164,"V1-TX-ZERO-BASIS":366.0402562252493,"V2-CROSS-BLEND":280.09792564574747,"V3-SHRINK-075":223.00727434680593}。不重算；回放不混入。
