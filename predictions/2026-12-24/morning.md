# OPEN-20261224-AM
Source ref a4d228cd126c51712a517d128a530b837717623e
2026-12-24；正式包發布08:28:23，audit PASS，cutoff PASS，DATA_PARTIAL。主判：反彈待確認，等；夜盤+2.135745637512043%，TOPIX+0.65%，KOSPI+1.07%。美股正式收盤表全N/A，SOX及SP500不入模型，日經延遲。前夜三項假說承接，廣度收復38658.49且漲家多於跌家才支持修復，跌破37263.14且廣度負則失效；華通175、燿華35.45修復，跌破168或34.75反證；正二22.30及融資停止增加待驗證。無ACT。信心區間未校準。
[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-23",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 37271.13,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 37271.13,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 38067.14653302644,
      "delta": 796.0165330264426,
      "return_pct": 2.135745637512043,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 38162,
      "settlement_reference": {
        "status": "PASS",
        "price": 37364,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-23",
        "delivery_month": "202701",
        "night_price": 38162,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-24T04:59:59.697000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 37890.288479016264,
      "delta": 619.1584790162669,
      "return_pct": 1.6612280846227958,
      "inputs": {
        "TOPIX": 0.65,
        "KOSPI": 1.07,
        "TX": 2.135745637512043
      },
      "weights": {
        "TOPIX": 0.15384615384615385,
        "KOSPI": 0.23076923076923075,
        "TX": 0.6153846153846154
      },
      "formula": "weighted_mean_of_available_returns",
      "limitation": "Heuristic weights; overlapping signals; not calibrated."
    },
    "V3-SHRINK-075": {
      "center": 37735.4988592622,
      "delta": 464.3688592622042,
      "return_pct": 1.245921063467097,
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
  "report_id": "OPEN-20261224-AM",
  "parent_report_id": "OPEN-20261223-PM",
  "parent_ref": "a4d228cd126c51712a517d128a530b837717623e:predictions/2026-12-23/evening.md",
  "updated_at_taipei": "2026-12-24T08:44:51.444+08:00",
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
      "next_check": "09:05後廣度與38658.49，13:30驗證",
      "falsifier": "跌破37263.14且廣度仍負",
      "change_reason": "原晨報反證成立",
      "morning_evidence": {
        "source": "a4d228cd126c51712a517d128a530b837717623e:reports/2026-12-24/morning.json",
        "TX": 2.135745637512043,
        "TOPIX": 0.65,
        "KOSPI": 1.07
      },
      "expiry": "2026-12-24 close"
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
      "next_check": "09:05後華通175與燿華35.45，13:30驗證",
      "falsifier": "華通跌破168或燿華跌破34.75",
      "change_reason": "原反證觸發",
      "morning_evidence": {
        "source": "a4d228cd126c51712a517d128a530b837717623e:reports/2026-12-24/morning.json",
        "TX": 2.135745637512043,
        "TOPIX": 0.65,
        "KOSPI": 1.07
      },
      "expiry": "2026-12-24 close"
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
      "next_check": "22.30防守及盤後融資變化",
      "falsifier": "跌破22.30或價跌資增",
      "change_reason": "新增信用背離觀察",
      "morning_evidence": {
        "source": "a4d228cd126c51712a517d128a530b837717623e:reports/2026-12-24/morning.json",
        "TX": 2.135745637512043,
        "TOPIX": 0.65,
        "KOSPI": 1.07
      },
      "expiry": "2026-12-24 close"
    }
  ],
  "pending_checks": [
    "三項承接至今日收盤；信用盤後驗證",
    "SOX/SP500正式報酬缺失，V2僅三因子",
    "formal_sample_eligible=false與計分板正式列並存，不重算"
  ],
  "corrections_applied": []
}
```
[ROLLING_ERROR_LOG]
a4d228cd126c51712a517d128a530b837717623e:ledger/model_scoreboard.json
{"n":5,"models":{"V0-CARRY":{"n":5,"mae":426.4840000000011,"bias":-304.26399999999995,"direction_rate":0,"mae_vs_v0":0},"V1-TX-ZERO-BASIS":{"n":5,"mae":415.4528913332295,"bias":286.3401372870925,"direction_rate":1,"mae_vs_v0":-11.031108666771615},"V2-CROSS-BLEND":{"n":5,"mae":468.89584138276985,"bias":243.838322726544,"direction_rate":1,"mae_vs_v0":42.41184138276876},"V3-SHRINK-075":{"n":5,"mae":308.5617111495696,"bias":106.81274204490765,"direction_rate":1,"mae_vs_v0":-117.9222888504315}},"leading_model":"INSUFFICIENT_SAMPLE","leading_model_paired_n":5}
