# OPEN-20261224-PM
Source ref 6ee17b632f81d56f2dd1a8c5b9c3997fc6f81a7b
2026-12-24；正式發布22:51:58，audit PASS，cutoff PASS。主判：量縮反彈，等；開37460.48，收38040.02，廣度651/321，0050及2330價漲資減，正二融資減5294。廣度原門檻未達，華通燿華收盤門檻達成，正二收盤及融資條件達成。12/25休市，下一交易日12/28。無ACT。VIX延遲，SEC識別403。晨報引用來源 6ee17b632f81d56f2dd1a8c5b9c3997fc6f81a7b:reports/2026-12-24/morning.json，非新預測。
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
  "report_id": "OPEN-20261224-PM",
  "parent_report_id": "OPEN-20261224-AM",
  "parent_ref": "6ee17b632f81d56f2dd1a8c5b9c3997fc6f81a7b:predictions/2026-12-24/morning.md",
  "updated_at_taipei": "2026-12-24T23:03:57.383+08:00",
  "candidates": [
    {
      "idea_id": "20261223-breadth",
      "claim": "量縮反彈尚未確認反轉；收復38658.49且廣度正向才支持",
      "evidence": {
        "source": "6ee17b632f81d56f2dd1a8c5b9c3997fc6f81a7b:reports/2026-12-24/evening.json",
        "time": "2026-12-24T22:51:55.023290+08:00",
        "close": 38040.02,
        "advances": 651,
        "declines": 321
      },
      "status": "partial_expired_new_test",
      "next_check": "12/28 09:05及收盤；12/25休市",
      "falsifier": "跌破37460.48且廣度轉負",
      "change_reason": "廣度改善但未達原價位",
      "expiry": "2026-12-28 close"
    },
    {
      "idea_id": "20261223-relative",
      "claim": "華通燿華收復門檻，觀察能否維持",
      "evidence": {
        "source": "6ee17b632f81d56f2dd1a8c5b9c3997fc6f81a7b:reports/2026-12-24/evening.json",
        "time": "2026-12-24T22:51:55.023290+08:00",
        "close_2313": 178.5,
        "close_2367": 36.4
      },
      "status": "trigger_met_new_test",
      "next_check": "12/28收盤守175及35.45",
      "falsifier": "任一收盤跌破上述門檻",
      "change_reason": "兩者收盤達原觸發",
      "expiry": "2026-12-28 close"
    },
    {
      "idea_id": "20261223-credit",
      "claim": "正二信用壓力改善，觀察是否持續",
      "evidence": {
        "source": "6ee17b632f81d56f2dd1a8c5b9c3997fc6f81a7b:reports/2026-12-24/evening.json",
        "time": "2026-12-24T22:51:55.023290+08:00",
        "close": 23.46,
        "margin_change": -5294,
        "low": 22.95
      },
      "status": "trigger_met_new_test",
      "next_check": "12/28盤後融資及22.30",
      "falsifier": "跌破22.30或價跌資增",
      "change_reason": "收盤回升且融資減少",
      "expiry": "2026-12-28 close"
    }
  ],
  "pending_checks": [
    "12/25休市，不產生盤前預測",
    "美股正式收盤與夜盤同契約基準待核",
    "formal_sample_eligible=false與正式計分板並存"
  ],
  "corrections_applied": []
}
```
[ROLLING_ERROR_LOG]
6ee17b632f81d56f2dd1a8c5b9c3997fc6f81a7b:ledger/model_scoreboard.json
{"n":5,"models":{"V0-CARRY":{"n":5,"mae":340.0880000000019,"bias":-217.86800000000076,"direction_rate":0,"mae_vs_v0":0},"V1-TX-ZERO-BASIS":{"n":5,"mae":474.292723484381,"bias":345.17996943824403,"direction_rate":1,"mae_vs_v0":134.20472348437906},"V2-CROSS-BLEND":{"n":5,"mae":433.4850443781208,"bias":208.42752572189494,"direction_rate":1,"mae_vs_v0":93.39704437811888},"V3-SHRINK-075":{"n":5,"mae":303.60261339608405,"bias":101.8536442914221,"direction_rate":1,"mae_vs_v0":-36.48538660391787}},"leading_model":"INSUFFICIENT_SAMPLE","leading_model_paired_n":5}
