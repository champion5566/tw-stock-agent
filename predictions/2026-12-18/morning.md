# OPEN-20261218-AM
Source ref 4cf5707c6f5ba1779f31358c31feb207f89622b4
資料發布 2026-12-18T08:28:21+08:00；cutoff PASS；DATA_PARTIAL。
主判：偏多跳空，等待回測，不追價。Fact：費半+8.65%、TSM ADR+7.10%、TOPIX+1.12%、KOSPI+0.23%；昨日841漲189跌。Inference：海外強勢但亞洲漲幅較小，且中美晶籌碼背離。Hypothesis：守住38411.45且廣度正向支持延續，跌回38267.23為警訊，跌破37487.85反證；09:05後觀察，收盤到期。無ACT。日經延遲、櫃買指數缺失，區間未校準。

[PREDICTION_LEDGER]
```json
{
    "warnings": [],
    "status": "UNCALIBRATED",
    "previous_session": "2026-12-17",
    "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
    "previous_close": 38267.23,
    "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
    "v1_status": "PASS",
    "models": {
      "V0-CARRY": {
        "center": 38267.23,
        "delta": 0,
        "return_pct": 0,
        "formula": "previous_close"
      },
      "V1-TX-ZERO-BASIS": {
        "center": 39794.46356099334,
        "delta": 1527.2335609933361,
        "return_pct": 3.9909697174144387,
        "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
        "night_last": 40075.0,
        "settlement_reference": {
          "status": "PASS",
          "price": 38537.0,
          "source": "TAIFEX DailyMarketReportFut",
          "source_date": "2026-12-17",
          "delivery_month": "202701",
          "night_price": 40075.0,
          "contract_match": "broker_delivery_month"
        },
        "source": "Shioaji_futures_snapshot",
        "trade_time": "2026-12-18T04:59:52.174000+08:00",
        "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
      },
      "V2-CROSS-BLEND": {
        "center": 39987.785368285084,
        "delta": 1720.5553682850805,
        "return_pct": 4.496158640918301,
        "inputs": {
          "SP500": 3.1906719888291635,
          "SOX": 8.64579051503689,
          "TOPIX": 1.12,
          "KOSPI": 0.23,
          "TX": 3.9909697174144387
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
        "center": 39557.64652621381,
        "delta": 1290.4165262138104,
        "return_pct": 3.3721189806887257,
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
  "report_id": "OPEN-20261218-AM",
  "parent_report_id": "OPEN-20261217-PM",
  "parent_ref": "4cf5707c6f5ba1779f31358c31feb207f89622b4:predictions/2026-12-17/evening.md",
  "updated_at_taipei": "2026-12-18T08:43:48+08:00",
  "candidates": [
    {
      "idea_id": "20261217-breadth",
      "claim": "廣度修復延續需確認突破38411.45",
      "evidence": [
        {
          "source": "620c5c8a07ebe7ea2065079797efc95911cb1bf4:reports/2026-12-17/evening.json",
          "time": "2026-12-17T22:52:38+08:00",
          "fact": "841漲189跌，收38267.23"
        },
        {
          "source": "4cf5707c6f5ba1779f31358c31feb207f89622b4:reports/2026-12-18/morning.json",
          "time": "2026-12-18T08:28:16.020134+08:00",
          "fact": "SOX +8.64579051503689%, TX +3.9909697174144387%; 尚待現貨廣度"
        }
      ],
      "status": "wait",
      "next_check": "09:05後確認38411.45及廣度；跌回38267.23為短線警訊",
      "falsifier": "跌破37487.85",
      "change_reason": "parent carried forward; new morning evidence",
      "expiry": "2026-12-18T13:30:00+08:00"
    },
    {
      "idea_id": "20261217-credit",
      "claim": "ETF信用修復待延續",
      "evidence": [
        {
          "source": "620c5c8a07ebe7ea2065079797efc95911cb1bf4:reports/2026-12-17/evening.json",
          "time": "2026-12-17T22:52:14+08:00",
          "fact": "00631L融資-12253，法人+63256972股"
        },
        {
          "source": "4cf5707c6f5ba1779f31358c31feb207f89622b4:reports/2026-12-18/morning.json",
          "time": "2026-12-18T08:28:16.020134+08:00",
          "fact": "V1同合約基準PASS，0050與00631L前日法人買超、融資下降"
        }
      ],
      "status": "wait",
      "next_check": "09:05後守22.92，盤後核對融資",
      "falsifier": "跌破22.92或價跌融資增加",
      "change_reason": "parent carried forward; new morning evidence",
      "expiry": "2026-12-18T13:30:00+08:00"
    },
    {
      "idea_id": "20261217-divergence",
      "claim": "中美晶弱勢背離待修復",
      "evidence": [
        {
          "source": "620c5c8a07ebe7ea2065079797efc95911cb1bf4:reports/2026-12-17/evening.json",
          "time": "2026-12-17T22:52:14+08:00",
          "fact": "5483收142，量比3.27，法人-3383798股，融資+941"
        },
        {
          "source": "4cf5707c6f5ba1779f31358c31feb207f89622b4:reports/2026-12-18/morning.json",
          "time": "2026-12-18T08:28:16.020134+08:00",
          "fact": "SOX強漲但5483前日法人賣超、融資增加"
        }
      ],
      "status": "wait",
      "next_check": "09:05後收復147並核對盤後法人",
      "falsifier": "跌破141，或法人續賣且融資增加",
      "change_reason": "parent carried forward; new morning evidence",
      "expiry": "2026-12-18T13:30:00+08:00"
    }
  ],
  "pending_checks": [
    "盤中廣度及ETF信用修復",
    "中美晶147修復",
    "日經延遲、櫃買指數缺失",
    "正式計分資格待驗證"
  ],
  "corrections_applied": [
    "parent_ref verified from fixed snapshot",
    "V1同契約結算基準PASS",
    "V2五因子完整"
  ]
}
```

[ROLLING_ERROR_LOG]
來源 4cf5707c6f5ba1779f31358c31feb207f89622b4:ledger/model_scoreboard.json；近五日MAE V0 588.7020000000005、V1 154.8642620197308、V2 324.70529439031816、V3 116.8268239703917；INSUFFICIENT_SAMPLE，不換模型。
