# OPEN-20261209-PM
Target session: 2026-12-09
Source ref bdba4b6e6d98df9e7a07524c122e0f5b37d469af

DATA_PARTIAL; evening generated 22:53:11; audit reports publication 22:53:16. VIX delayed. Official opening audit 38756.66. Close 38633.29; morning stabilization not confirmed at close; intraday trigger sequence not verified. Wait; no ACT. Six closes: 0050 90.45, 006208 203.10, 00631L 24.15, 2330 2120, 3707 47.05, 5483 142. Official price audit 6/6 PASS. No model change.

Morning forecast quoted from bdba4b6e6d98df9e7a07524c122e0f5b37d469af:reports/2026-12-09/morning.json; not a new prediction.
[PREDICTION_LEDGER]
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-08",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 38976.81,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 38976.81,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V2-CROSS-BLEND": {
      "center": 38787.65212262329,
      "delta": -189.15787737671053,
      "return_pct": -0.4853087704630185,
      "inputs": {
        "SP500": 0.4782256501963733,
        "SOX": -0.6453218159587659,
        "TOPIX": -0.45,
        "KOSPI": -0.51
      },
      "weights": {
        "SP500": 0.08333333333333334,
        "SOX": 0.5,
        "TOPIX": 0.16666666666666669,
        "KOSPI": 0.25
      },
      "formula": "weighted_mean_of_available_returns",
      "limitation": "Heuristic weights; overlapping signals; not calibrated."
    },
    "V3-SHRINK-075": {
      "center": 38834.94159196747,
      "delta": -141.8684080325301,
      "return_pct": -0.36398157784726387,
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
Source bdba4b6e6d98df9e7a07524c122e0f5b37d469af:ledger/model_scoreboard.json; existing scoreboard reports V0 +220.15, V2 +30.99, V3 +78.28 signed points; V1 unavailable. Active revision formal n=6; 5-window MAE V0 259.056, V2 239.6085, V3 136.9574; 20-window MAE V0 336.27, V2 290.9310, V3 152.4766. Replay n=1 separate. Original forecast formal_sample_eligible=false conflicts with scoreboard classification; no independent eligibility assertion.

[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261209-PM",
  "parent_report_id": "OPEN-20261209-AM",
  "updated_at_taipei": "2026-12-09T22:57:49+08:00",
  "state_initialised_now": true,
  "candidates": [
    {
      "idea_id": "20261209-breadth",
      "claim": "Stabilization remains unconfirmed; watch TAIEX and 2330 recovery",
      "evidence": [
        {
          "source": "bdba4b6e6d98df9e7a07524c122e0f5b37d469af:reports/2026-12-09/evening.json",
          "time": "2026-12-09T22:52:02+08:00",
          "fact": "TAIEX 38633.29; breadth 293/702; 2330 close 2120"
        }
      ],
      "status": "WATCH",
      "next_check": "2026-12-10 08:40 overseas; 09:05 TAIEX reclaim 38976.81 and 2330 2150 with positive breadth; expires close",
      "falsifier": "TAIEX below 38323.20 or 2330 below 2100",
      "change_reason": "Prior prose hypothesis expired; no structured idea ID available"
    },
    {
      "idea_id": "20261209-credit",
      "claim": "Credit expansion during price weakness may impede recovery",
      "evidence": [
        {
          "source": "bdba4b6e6d98df9e7a07524c122e0f5b37d469af:reports/2026-12-09/evening.json",
          "time": "2026-12-09T22:52:02+08:00",
          "fact": "TWSE margin +21306; 00631L margin +4023, close 24.15"
        }
      ],
      "status": "WATCH",
      "next_check": "08:40 completed night return; after 09:05 watch 24.65; after close verify credit; expires 2026-12-10 close",
      "falsifier": "Price recovery with credit contraction",
      "change_reason": "New same-day evidence"
    },
    {
      "idea_id": "20261209-smallsemi",
      "claim": "3707 and 5483 repair remains unconfirmed",
      "evidence": [
        {
          "source": "bdba4b6e6d98df9e7a07524c122e0f5b37d469af:reports/2026-12-09/evening.json",
          "time": "2026-12-09T22:51:42+08:00",
          "fact": "3707 47.05, 5483 142; both below prior close"
        }
      ],
      "status": "WATCH",
      "next_check": "09:05 reclaim 48 and 144.5 respectively; expires 2026-12-10 close",
      "falsifier": "Below 46.3 or 140 respectively invalidates repair",
      "change_reason": "New same-day evidence"
    }
  ],
  "pending_checks": [
    "Independent market confirmation",
    "Formal eligibility discrepancy",
    "Completed night same-contract reference",
    "Teacher correction not verified"
  ],
  "corrections_applied": []
}
```
