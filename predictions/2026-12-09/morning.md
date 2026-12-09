# OPEN-20261209-AM
Target session: 2026-12-09
Source ref fb9d19975e6f4ac7ed5f6a518d39194256cf1616

DATA_PARTIAL; generated 2026-12-09T08:28:14.808905+08:00; publication check 2026-12-09T08:28:19.495314+08:00; actual publication timing not independently verified. V1 unavailable: completed night observation missing; stale TXFR1 excluded. V2 available-factor fallback, V3 shrink candidate; uncalibrated. Wait; no ACT. US broad indices rebounded but SOX and TSM ADR negative; Asian equipment and memory weak. Prior session breadth improved but institutional selling persists.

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

[RESEARCH_STATE]
Parent predictions/2026-12-08/evening.md unavailable at source ref (404); no reconstruction. Hypothesis: fragile stabilization, not confirmed reversal. From 09:05 observe TAIEX reclaim 38976.81 and 2330 reclaim 2150 with improving breadth; failure below 38243.98 or 2105 respectively invalidates stabilization. If rebound fails, avoid chasing leveraged exposure; recovery of prior close with breadth improvement is counterevidence. Expires 2026-12-09 close. No ACT. Source clocks: market 2026-12-09T08:20:36.703868+08:00; cross 2026-12-09T08:28:00.541053+08:00. Formal eligibility pending independent verification.
