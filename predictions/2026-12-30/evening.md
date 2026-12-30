# OPEN-20261230-PM
Source ref 76beccdd2368fcb2dec135f3637e000f99994c81
2026-12-30 evening REPORT; cutoff PASS; audit published 22:52:32+08:00.
parent_ref: null
parent_report_id: null
晨報原稿404，不能驗證原假說；晨報資料包另引。
Fact: 開38718.55 收39075.91，上市521漲441跌，上市櫃法人淨賣10626756410元，上市融資+35260張。
Inference: 權值反彈與籌碼背離，等廣度及信用確認，不追價。六核心收盤：0050 91.5、006208 205.9、00631L 24.69、2330 2175、3707 45.65、5483 161.5。
[ACT] 等；三項研究觸發與反證如下，12/31收盤到期。
[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261230-PM",
  "parent_report_id": null,
  "parent_ref": null,
  "updated_at_taipei": "2026-12-30T23:04:45.424+08:00",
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
      "next_check": "2026-12-31 08:40 海外及夜盤；收盤廣度",
      "falsifier": "上市廣度擴大且外資現貨轉買",
      "change_reason": "state_initialised_now"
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
      "next_check": "2026-12-31 08:40 查最新資券；收盤驗證",
      "falsifier": "融資轉減且價格守24.69",
      "change_reason": "state_initialised_now"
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
      "next_check": "2026-12-31 08:40 查消息；收盤驗證",
      "falsifier": "收復175.5且法人續買",
      "change_reason": "state_initialised_now"
    }
  ],
  "pending_checks": [
    "2026-12-31收盤到期",
    "晨報原稿404，交接斷鏈",
    "夜盤交割月缺失，不映射"
  ],
  "corrections_applied": [
    "state_initialised_now"
  ]
}
```
[PREDICTION_LEDGER]
晨報引用（非新預測）：76beccdd2368fcb2dec135f3637e000f99994c81:reports/2026-12-30/morning.json
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-29",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 38774.44,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "v1_status": "PASS",
  "models": {
    "V0-CARRY": {
      "center": 38774.44,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 38407.32357429822,
      "delta": -367.1164257017808,
      "return_pct": -0.9468000716497338,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 38709,
      "settlement_reference": {
        "status": "PASS",
        "price": 39079,
        "source": "TAIFEX DailyMarketReportFut",
        "source_date": "2026-12-29",
        "delivery_month": "202701",
        "night_price": 38709,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-30T04:59:59.464000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 38328.170806989365,
      "delta": -446.26919301063754,
      "return_pct": -1.1509365267703222,
      "inputs": {
        "SP500": -0.344661209837982,
        "SOX": -1.9366114587284322,
        "TOPIX": 0.42,
        "KOSPI": -1.44,
        "TX": -0.9468000716497338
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
      "center": 38439.73810524202,
      "delta": -334.70189475798196,
      "return_pct": -0.8632023950777417,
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
```json
{
  "source": "76beccdd2368fcb2dec135f3637e000f99994c81:ledger/model_scoreboard.json",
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
  },
  "last": {
    "date": "2026-12-30",
    "actual": 38718.55,
    "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json",
    "original_ref": "ed8d2bdf315d93c39867c5007ace56271394fba0:ledger/opening/2026-12-30.json",
    "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
    "scores": {
      "V0-CARRY": {
        "signed_error": 55.88999999999942,
        "absolute_error": 55.88999999999942,
        "direction_match": false
      },
      "V1-TX-ZERO-BASIS": {
        "signed_error": -311.2264257017814,
        "absolute_error": 311.2264257017814,
        "direction_match": true
      },
      "V2-CROSS-BLEND": {
        "signed_error": -390.3791930106381,
        "absolute_error": 390.3791930106381,
        "direction_match": true
      },
      "V3-SHRINK-075": {
        "signed_error": -278.811894757986,
        "absolute_error": 278.811894757986,
        "direction_match": true
      }
    }
  }
}
```
