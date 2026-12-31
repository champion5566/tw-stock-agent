# OPEN-20261231-AM
Source ref 563338db74c5b7c4bdf2f766a2f07b32f27269d3
2026-12-31 morning REPORT; cutoff PASS; audit published 08:28:20+08:00.
Fact: TX night 38470, same-contract settlement 39190; SOX -1.49%; TSM ADR -0.35%; JP/KR MARKET_CLOSED.
Inference: 偏空開盤，等待承接；不預設產業主線。
Hypothesis: 收復39075.91且廣度轉正支持開低走高；跌回前收且廣度負向支持開高走低。13:30到期。
[ACT] 等，0筆。
[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-30",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 39075.91,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 39075.91,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 38358.00606532279,
      "delta": -717.9039346772115,
      "return_pct": -1.837203368206175,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 38470,
      "settlement_reference": {
        "status": "PASS",
        "price": 39190,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-30",
        "delivery_month": "202701",
        "night_price": 38470,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-31T04:59:59.483000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 38438.4812301707,
      "delta": -637.4287698293047,
      "return_pct": -1.6312576465379856,
      "inputs": {
        "SP500": -0.8380442253347886,
        "SOX": -1.4888655878475987,
        "TX": -1.837203368206175
      },
      "weights": {
        "SP500": 0.06666666666666667,
        "SOX": 0.39999999999999997,
        "TX": 0.5333333333333333
      },
      "formula": "weighted_mean_of_available_returns",
      "limitation": "Heuristic weights; overlapping signals; not calibrated."
    },
    "V3-SHRINK-075": {
      "center": 38597.838422628025,
      "delta": -478.0715773719761,
      "return_pct": -1.2234432349034892,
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
  "report_id": "OPEN-20261231-AM",
  "parent_report_id": "OPEN-20261230-PM",
  "parent_ref": "563338db74c5b7c4bdf2f766a2f07b32f27269d3:predictions/2026-12-30/evening.md",
  "updated_at_taipei": "2026-12-31T08:36:03.311+08:00",
  "candidates": [
    {
      "idea_id": "20261230-breadth",
      "claim": "權值反彈未形成全面修復",
      "evidence": {
        "source": "evening.json market_context",
        "time": "2026-12-30T22:52:27.548391+08:00",
        "advances": 521,
        "declines": 441,
        "foreign_net_twd": -23687706317
      },
      "status": "pending",
      "next_check": "今日收盤廣度與外資；夜盤-1.8372%、費半-1.49%偏弱",
      "falsifier": "上市廣度擴大且外資現貨轉買",
      "change_reason": "state_initialised_now",
      "expiry": "2026-12-31"
    },
    {
      "idea_id": "20261230-credit",
      "claim": "正二信用壓力增加",
      "evidence": {
        "source": "evening.json 00631L",
        "time": "2026-12-30T22:52:27.548391+08:00",
        "margin_change": 3331
      },
      "status": "pending",
      "next_check": "今日盤後融資及24.69收盤門檻",
      "falsifier": "融資轉減且價格守24.69",
      "change_reason": "state_initialised_now",
      "expiry": "2026-12-31"
    },
    {
      "idea_id": "20261230-divergence",
      "claim": "5483爆量收低，承接待確認",
      "evidence": {
        "source": "evening.json 5483",
        "time": "2026-12-30T22:52:27.548391+08:00",
        "close": 161.5,
        "volume_ratio_5d": 4.0532198293415
      },
      "status": "pending",
      "next_check": "今日收盤175.5及法人續買",
      "falsifier": "收復175.5且法人續買",
      "change_reason": "state_initialised_now",
      "expiry": "2026-12-31"
    }
  ],
  "pending_checks": [
    "13:30價格及廣度驗證；盤後法人與融資"
  ],
  "corrections_applied": [
    "日韓休市排除；V1同契約基準PASS"
  ]
}
```
[ROLLING_ERROR_LOG]
```json
{
  "source": "563338db74c5b7c4bdf2f766a2f07b32f27269d3:ledger/model_scoreboard.json",
  "formal": {
    "5": {
      "n": 5,
      "models": {
        "V0-CARRY": {
          "n": 5,
          "mae": 137.70800000000162,
          "bias": -82.02800000000279,
          "direction_rate": 0,
          "mae_vs_v0": 0
        },
        "V1-TX-ZERO-BASIS": {
          "n": 5,
          "mae": 349.1071846952676,
          "bias": 6.39937048934662,
          "direction_rate": 1,
          "mae_vs_v0": 211.399184695266
        },
        "V2-CROSS-BLEND": {
          "n": 5,
          "mae": 332.3686162088794,
          "bias": -125.00448950088757,
          "direction_rate": 1,
          "mae_vs_v0": 194.66061620887777
        },
        "V3-SHRINK-075": {
          "n": 5,
          "mae": 224.26791083054704,
          "bias": -114.2603671256671,
          "direction_rate": 1,
          "mae_vs_v0": 86.55991083054542
        }
      },
      "leading_model": "INSUFFICIENT_SAMPLE",
      "leading_model_paired_n": 5
    },
    "20": {
      "n": 20,
      "models": {
        "V0-CARRY": {
          "n": 20,
          "mae": 381.35300000000024,
          "bias": -57.3440000000006,
          "direction_rate": 0,
          "mae_vs_v0": 0
        },
        "V1-TX-ZERO-BASIS": {
          "n": 18,
          "mae": 312.1533788906579,
          "bias": 175.29554446377207,
          "direction_rate": 0.8888888888888888,
          "mae_vs_v0": -59.211621109342865
        },
        "V2-CROSS-BLEND": {
          "n": 20,
          "mae": 335.3578283173254,
          "bias": 81.69440437000557,
          "direction_rate": 1,
          "mae_vs_v0": -45.995171682674844
        },
        "V3-SHRINK-075": {
          "n": 20,
          "mae": 185.03452922900289,
          "bias": 46.93480327750403,
          "direction_rate": 1,
          "mae_vs_v0": -196.31847077099738
        }
      },
      "leading_model": "INSUFFICIENT_SAMPLE",
      "leading_model_paired_n": 18
    },
    "all": {
      "n": 20,
      "models": {
        "V0-CARRY": {
          "n": 20,
          "mae": 381.35300000000024,
          "bias": -57.3440000000006,
          "direction_rate": 0,
          "mae_vs_v0": 0
        },
        "V1-TX-ZERO-BASIS": {
          "n": 18,
          "mae": 312.1533788906579,
          "bias": 175.29554446377207,
          "direction_rate": 0.8888888888888888,
          "mae_vs_v0": -59.211621109342865
        },
        "V2-CROSS-BLEND": {
          "n": 20,
          "mae": 335.3578283173254,
          "bias": 81.69440437000557,
          "direction_rate": 1,
          "mae_vs_v0": -45.995171682674844
        },
        "V3-SHRINK-075": {
          "n": 20,
          "mae": 185.03452922900289,
          "bias": 46.93480327750403,
          "direction_rate": 1,
          "mae_vs_v0": -196.31847077099738
        }
      },
      "leading_model": "INSUFFICIENT_SAMPLE",
      "leading_model_paired_n": 18
    }
  }
}
```
