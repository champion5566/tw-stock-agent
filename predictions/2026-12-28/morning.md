# OPEN-20261228-AM
Source ref f45191a24e1928978b33a89ce7f621d8c812ef82
2026-12-28；正式發布08:28:27，cutoff PASS，DATA_PARTIAL。主判偏弱整理，等待。費半-0.90%、韓股-1.01%、夜盤-0.78%，TOPIX+0.01%；五因子齊備，日經延遲排除。收復38040.02且廣度改善才支持開低走高；跌破37460.48且廣度負向反證修復。09:05觀察，13:30到期。無ACT。韓股候選時間標記矛盾保留。 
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
  "report_id": "OPEN-20261228-AM",
  "parent_report_id": "OPEN-20261224-PM",
  "parent_ref": "f45191a24e1928978b33a89ce7f621d8c812ef82:predictions/2026-12-24/evening.md",
  "updated_at_taipei": "2026-12-28T08:43:15+08:00",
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
    "12/28 09:05及收盤驗證廣度、相對強勢及正二信用",
    "日經延遲；韓股候選時間標記矛盾；正式樣本資格待核"
  ],
  "corrections_applied": []
}
```
[ROLLING_ERROR_LOG]
f45191a24e1928978b33a89ce7f621d8c812ef82:ledger/model_scoreboard.json
近五筆MAE V0 340.0880000000019 V1 474.292723484381 V2 433.4850443781208 V3 303.60261339608405；INSUFFICIENT_SAMPLE。
