# OPEN-20261223-PM
Source ref 9ca0664577eeb7d7438b5f846ef314671b96b854
報告日期 2026-12-23；資料發布 22:55:41（同日稽核 PASS），cutoff PASS。
parent_ref 9ca0664577eeb7d7438b5f846ef314671b96b854:predictions/2026-12-23/morning.md
PARENT_REPORT_ID OPEN-20261223-AM
主判：等。大盤開38658.49、收37271.13，上市187漲830跌；晨報廣度及相對抗跌假說均失敗。0050與正二價跌資增；中美晶法人買超但價格下跌。無新增ACT。
[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261223-PM",
  "parent_report_id": "OPEN-20261223-AM",
  "parent_ref": "9ca0664577eeb7d7438b5f846ef314671b96b854:predictions/2026-12-23/morning.md",
  "updated_at_taipei": "2026-12-23T23:05:01.862+08:00",
  "candidates": [
    {
      "idea_id": "20261223-breadth",
      "claim": "廣度修復尚未成立；下個交易日觀察收復38658.49及上漲家數超過下跌家數",
      "evidence": {
        "source": "9ca0664577eeb7d7438b5f846ef314671b96b854:reports/2026-12-23/evening.json",
        "time": "2026-12-23T22:55:36.731318+08:00",
        "close": 37271.13,
        "advances": 187,
        "declines": 830
      },
      "status": "prior_failed_new_test",
      "next_check": "2026-12-24 08:40 海外及亞洲；收盤驗證",
      "falsifier": "跌破37263.14且廣度仍負",
      "change_reason": "原晨報反證成立"
    },
    {
      "idea_id": "20261223-relative",
      "claim": "華通及燿華相對抗跌假說失敗；觀察是否收復175及35.45",
      "evidence": {
        "source": "9ca0664577eeb7d7438b5f846ef314671b96b854:reports/2026-12-23/evening.json",
        "time": "2026-12-23T22:55:36.731318+08:00",
        "close_2313": 171,
        "low_2367": 34.75
      },
      "status": "prior_failed_new_test",
      "next_check": "2026-12-24 收盤",
      "falsifier": "華通跌破168或燿華跌破34.75",
      "change_reason": "原反證觸發"
    },
    {
      "idea_id": "20261223-credit",
      "claim": "正二信用壓力未消化；觀察守22.30且融資停止增加",
      "evidence": {
        "source": "9ca0664577eeb7d7438b5f846ef314671b96b854:reports/2026-12-23/evening.json",
        "time": "2026-12-23T22:55:36.731318+08:00",
        "margin_change": 4642,
        "close": 22.3
      },
      "status": "pending",
      "next_check": "2026-12-24 08:40 夜盤；盤後資券",
      "falsifier": "跌破22.30或價跌資增",
      "change_reason": "新增信用背離觀察"
    }
  ],
  "pending_checks": [
    "三項均於12/24收盤到期",
    "SP500報酬缺項與夜盤同契約基準",
    "晨報原始模型formal_sample_eligible=false與計分板正式列並存，僅引用不重算"
  ],
  "corrections_applied": []
}
```
[PREDICTION_LEDGER]
晨報引用，非新預測。來源 9ca0664577eeb7d7438b5f846ef314671b96b854:reports/2026-12-23/morning.json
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
[ROLLING_ERROR_LOG]
來源 9ca0664577eeb7d7438b5f846ef314671b96b854:ledger/model_scoreboard.json；正式16筆、共同配對14筆，INSUFFICIENT_SAMPLE。近五筆原值：{"V0-CARRY":{"n":5,"mae":426.4840000000011,"bias":-304.26399999999995,"direction_rate":0,"mae_vs_v0":0},"V1-TX-ZERO-BASIS":{"n":5,"mae":415.4528913332295,"bias":286.3401372870925,"direction_rate":1,"mae_vs_v0":-11.031108666771615},"V2-CROSS-BLEND":{"n":5,"mae":468.89584138276985,"bias":243.838322726544,"direction_rate":1,"mae_vs_v0":42.41184138276876},"V3-SHRINK-075":{"n":5,"mae":308.5617111495696,"bias":106.81274204490765,"direction_rate":1,"mae_vs_v0":-117.9222888504315}}
