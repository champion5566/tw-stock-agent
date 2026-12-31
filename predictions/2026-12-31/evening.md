# OPEN-20261231-PM
Source ref 8cebea033aa530cd9be5dd22368b72eae8e12fc0
parent_report_id: OPEN-20261231-AM
parent_ref: 8cebea033aa530cd9be5dd22368b72eae8e12fc0:predictions/2026-12-31/morning.md
2026-12-31 evening REPORT; cutoff PASS; audit published 22:53:47+08:00.
Fact: open 38903.94, close 38835.27; breadth 554/412; foreign net -23302492330 TWD; TX foreign net -102910. 00631L 24.22 margin -11763; 5483 167.5 margin +207.
Inference: 權值弱、中小型相對強，外資仍賣；等待。晨報偏空命中，收復前收條件未達。
[ACT] 等，0筆。1/1休市，不新增預測。
[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261231-PM",
  "parent_report_id": "OPEN-20261231-AM",
  "parent_ref": "8cebea033aa530cd9be5dd22368b72eae8e12fc0:predictions/2026-12-31/morning.md",
  "updated_at_taipei": "2026-12-31T23:05:21.381+08:00",
  "candidates": [
    {
      "idea_id": "20261230-breadth",
      "claim": "權值反彈未形成全面修復",
      "evidence": {
        "source": "8cebea033aa530cd9be5dd22368b72eae8e12fc0:reports/2026-12-31/evening.json",
        "time": "2026-12-31T22:53:43.276891+08:00",
        "observed": "554/412; foreign -23302492330; TAIEX -0.62%; OTC 302.22"
      },
      "status": "expired_partial",
      "next_check": "1/4 廣度及外資是否同步改善",
      "falsifier": "廣度轉負且中小型股同步轉弱，否定擴散",
      "change_reason": "12/31原假說到期；新一輪條件觀察，非原假說追溯修改",
      "expiry": "2027-01-04"
    },
    {
      "idea_id": "20261230-credit",
      "claim": "正二信用壓力增加",
      "evidence": {
        "source": "8cebea033aa530cd9be5dd22368b72eae8e12fc0:reports/2026-12-31/evening.json",
        "time": "2026-12-31T22:53:43.276891+08:00",
        "observed": "24.22; margin -11763"
      },
      "status": "expired_partial",
      "next_check": "1/4 正二是否守24.22且融資不增",
      "falsifier": "跌破24.22且價跌資增，否定去槓桿改善",
      "change_reason": "12/31原假說到期；新一輪條件觀察，非原假說追溯修改",
      "expiry": "2027-01-04"
    },
    {
      "idea_id": "20261230-divergence",
      "claim": "5483爆量收低，承接待確認",
      "evidence": {
        "source": "8cebea033aa530cd9be5dd22368b72eae8e12fc0:reports/2026-12-31/evening.json",
        "time": "2026-12-31T22:53:43.276891+08:00",
        "observed": "167.5; institutional +1023685 shares; margin +207"
      },
      "status": "expired_partial",
      "next_check": "1/4 5483是否收復175.5且法人續買",
      "falsifier": "跌破161.5且法人轉賣，否定承接",
      "change_reason": "12/31原假說到期；新一輪條件觀察，非原假說追溯修改",
      "expiry": "2027-01-04"
    }
  ],
  "pending_checks": [
    "1/1休市不預測；1/4核實海外收盤、同契約夜盤、日韓時效"
  ],
  "corrections_applied": [
    "晨報偏空方向命中，收復前收條件未達；廣度正向但外資仍賣；正二資減但失守24.69；5483未收復175.5"
  ]
}
```
晨報引用（非新預測）：8cebea033aa530cd9be5dd22368b72eae8e12fc0:reports/2026-12-31/morning.json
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
[ROLLING_ERROR_LOG]
```json
{
  "source": "8cebea033aa530cd9be5dd22368b72eae8e12fc0:ledger/model_scoreboard.json",
  "formal": {
    "5": {
      "n": 5,
      "models": {
        "V0-CARRY": {
          "n": 5,
          "mae": 170.30200000000187,
          "bias": -49.43400000000256,
          "direction_rate": 0,
          "mae_vs_v0": 0
        },
        "V1-TX-ZERO-BASIS": {
          "n": 5,
          "mae": 393.7375946076412,
          "bias": -38.23103942302696,
          "direction_rate": 1,
          "mae_vs_v0": 223.43559460763936
        },
        "V2-CROSS-BLEND": {
          "n": 5,
          "mae": 312.93161084662717,
          "bias": -105.56748413863534,
          "direction_rate": 1,
          "mae_vs_v0": 142.6296108466253
        },
        "V3-SHRINK-075": {
          "n": 5,
          "mae": 201.5416568088578,
          "bias": -91.53411310397787,
          "direction_rate": 1,
          "mae_vs_v0": 31.239656808855944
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
          "mae": 353.8345000000005,
          "bias": -12.628500000000713,
          "direction_rate": 0,
          "mae_vs_v0": 0
        },
        "V1-TX-ZERO-BASIS": {
          "n": 19,
          "mae": 324.4576186688975,
          "bias": 137.33609819319406,
          "direction_rate": 0.8947368421052632,
          "mae_vs_v0": -36.412907646892755
        },
        "V2-CROSS-BLEND": {
          "n": 20,
          "mae": 331.25359552321095,
          "bias": 31.044294592960796,
          "direction_rate": 1,
          "mae_vs_v0": -22.58090447678951
        },
        "V3-SHRINK-075": {
          "n": 20,
          "mae": 188.83597963341708,
          "bias": 20.12609594472051,
          "direction_rate": 1,
          "mae_vs_v0": -164.9985203665834
        }
      },
      "leading_model": "INSUFFICIENT_SAMPLE",
      "leading_model_paired_n": 19
    },
    "all": {
      "n": 21,
      "models": {
        "V0-CARRY": {
          "n": 21,
          "mae": 371.38238095238125,
          "bias": -46.42428571428623,
          "direction_rate": 0,
          "mae_vs_v0": 0
        },
        "V1-TX-ZERO-BASIS": {
          "n": 19,
          "mae": 324.4576186688975,
          "bias": 137.33609819319406,
          "direction_rate": 0.8947368421052632,
          "mae_vs_v0": -36.412907646892755
        },
        "V2-CROSS-BLEND": {
          "n": 21,
          "mae": 341.5531112464672,
          "bias": 55.63949131289562,
          "direction_rate": 1,
          "mae_vs_v0": -29.829269705914026
        },
        "V3-SHRINK-075": {
          "n": 21,
          "mae": 190.7996267596207,
          "bias": 30.123547056100158,
          "direction_rate": 1,
          "mae_vs_v0": -180.58275419276055
        }
      },
      "leading_model": "INSUFFICIENT_SAMPLE",
      "leading_model_paired_n": 19
    }
  }
}
```
