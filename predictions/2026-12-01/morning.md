# 2026-12-01 morning
OPEN-20261201-AM
Source ref 76459483fb84288c90dfebab7908d524556a479a
DATA_PARTIAL; generated 2026-12-01T08:28:18.035061+08:00; cutoff 08:38 Asia/Taipei. Nikkei delayed; confidence uncalibrated. Formal eligibility not certified.

[PREDICTION_LEDGER]
{
    "warnings": [],
    "status": "UNCALIBRATED",
    "previous_session": "2026-11-30",
    "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
    "previous_close": 41119.55,
    "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
    "models": {
      "V0-CARRY": {
        "center": 41119.55,
        "delta": 0,
        "return_pct": 0,
        "formula": "previous_close"
      },
      "V1-TX-ZERO-BASIS": {
        "center": 40999.9294909091,
        "delta": -119.62050909090613,
        "return_pct": -0.2909090909090861,
        "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
        "night_last": 41130.0,
        "settlement_reference": {
          "status": "PASS",
          "price": 41250.0,
          "source": "TAIFEX DailyMarketReportFut",
          "source_date": "2026-11-30",
          "delivery_month": "202612",
          "night_price": 41130.0,
          "contract_match": "broker_delivery_month"
        },
        "source": "Shioaji_futures_snapshot",
        "trade_time": "2026-12-01T04:59:58.089000+08:00",
        "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
      },
      "V2-CROSS-BLEND": {
        "center": 41437.37459764271,
        "delta": 317.82459764270607,
        "return_pct": 0.7729281999504094,
        "inputs": {
          "SP500": 0.6473423680819268,
          "SOX": 2.7430823930331583,
          "TOPIX": -0.14,
          "KOSPI": 0.32,
          "TX": -0.2909090909090861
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
        "center": 41357.918448232034,
        "delta": 238.36844823203145,
        "return_pct": 0.579696149962807,
        "formula": "0.75 * V2 return",
        "limitation": "Post-replay candidate; prospective evaluation required."
      }
    },
    "interval": null,
    "confidence": null,
    "formal_sample_eligible": false,
    "note": "Experimental models; consumer must verify target trading day, publication cutoff and original ledger timing."
  }

[RESEARCH_STATE]
Parent 2026-11-30 evening.md unavailable (404); no reconstruction. Main decision WAIT. US SOX +2.74%, TSM ADR +3.40%, TX -0.29%, TOPIX -0.14%, KOSPI +0.32%. Hypothesis: divergence after prior TAIEX +4.61% increases reversal risk. Observe from 09:05: high open then loss of 41119.55 supports fade; sustained recovery above prior close and 2330 above 2280 contradicts fade. Low open then reclaim prior close supports recovery; renewed loss invalidates. Expires today close. No ACT. Prior session stock closes: 2313 202.5; 2330 2280; 2367 37.5; 3491 1625; 3707 49.65; 5483 149; 0050 96.9; 006208 217.35; 00631L 27.73. No private data.
