# 2026-12-02 morning
OPEN-20261202-AM
Source ref a7e38d52ecd02a02f182cd55d0c2360369190c84
DATA_PARTIAL; generated 08:28:14 Taipei; source commit 08:28:19. V1 unavailable: matched day settlement missing. WAIT; V2/V3 conditional alternatives, uncalibrated.

[PREDICTION_LEDGER]
{
  "warnings": [
    "TX_SAME_CONTRACT_DAY_SETTLEMENT_UNAVAILABLE"
  ],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-01",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 41540.04,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 41540.04,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V2-CROSS-BLEND": {
      "center": 42809.92342571159,
      "delta": 1269.8834257115886,
      "return_pct": 3.0570105991992147,
      "inputs": {
        "SP500": 0.8096991312396051,
        "SOX": 4.7090713431918285,
        "TOPIX": 0.63,
        "KOSPI": 2.12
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
      "center": 42492.45256928369,
      "delta": 952.412569283695,
      "return_pct": 2.292757949399411,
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
Parent 3a2763312a63cbd81271ee50a1300a8763d8ae63:predictions/2026-12-01/evening.md
H1: overseas semiconductor strength (SOX +4.71%, TSM ADR +3.54%, TOPIX +0.63%, KOSPI +2.12%) supports recovery; after 09:05 observe 2330 above 2335 and index above 42291.2 with breadth confirmation; invalidated by loss of 41540.04 and 2330 2270. H2: leverage contraction remains historical evidence only; TX matched settlement missing, no return inference. H3: components relative strength remains watch only; 3707 53.8/49.85, 5483 161/150; reversal invalidates. All expire 2026-12-02 close. No ACT. No private data.
