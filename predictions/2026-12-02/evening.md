# 2026-12-02 evening
OPEN-20261202-PM
Source ref 664397af545fe70c324aac87e4a3933e88600dbe
Evening source: reports/2026-12-02/evening.json; published 22:52:35 Taipei per daily audit. DATA_PARTIAL. Report prepared after 23:00; no backdating.
Morning source ref 664397af545fe70c324aac87e4a3933e88600dbe:reports/2026-12-02/morning.json; original source a7e38d52ecd02a02f182cd55d0c2360369190c84. Original morning ledger 0540db8387b2ad79a47e09fd0c5716b8aa4c49bd:predictions/2026-12-02/morning.md.
Official open 42262.38; close 41252.01. Scoreboard V0 absolute error 722.34, V2 547.54, V3 230.07; V1 unavailable due to matched settlement missing. Active revision n=1 per scoreboard; original eligibility flag false, discrepancy not resolved. No ACT. Broad recovery failed at close; semiconductor relative strength persisted, components weakened. TWSE stock breadth 207/819; TX foreign net -108075 contracts; 00631L margin change -10492. Wait.

[RESEARCH_STATE]
H1 WATCH: semiconductor relative resilience, 2330 close 2310; check SOX/TSM ADR and fresh Asia inputs at 08:40, then 2330 reclaim 2350 with breadth improvement; invalidated by loss of 2280 or renewed breadth weakness. H2 WATCH: leverage contraction persists (00631L five-day margin -69428); check matched TX settlement and completed night return at 08:40; after close check margin, invalidated by falling price with renewed margin expansion. H3 WATCH: component rebound not confirmed; 3707 50.8 and 5483 148.5; check recovery above 53 and 154 respectively after open, invalidated by loss of 50.5/147.5 respectively. All expire 2026-12-03 close. No new ACT. Next morning read this state; wait for evidence.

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
