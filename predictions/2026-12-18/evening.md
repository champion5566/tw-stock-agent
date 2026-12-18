# OPEN-20261218-PM
Source ref 91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec
資料發布 2026-12-18T22:55:14+08:00；cutoff PASS。主判：開高走低，等待區間修復。Fact：開39030.44、收38437.38，600漲411跌，外資期貨淨空104631口；0050及正二融資下降。Inference：海外強勢未完全傳導，富時換股干擾成交量（https://www.cna.com.tw/news/afe/202612180162.aspx）。Hypothesis：下個交易日站穩39030.44且廣度正向才支持續強；跌破38131.29失效。無ACT。晨報方向命中，三假說逐項結果見研究狀態。VIX延遲、夜盤契約月份缺失、櫃買廣度缺失。

晨報引用（非新預測）：91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:reports/2026-12-18/morning.json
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
  "report_id": "OPEN-20261218-PM",
  "parent_report_id": "OPEN-20261218-AM",
  "parent_ref": "91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:predictions/2026-12-18/morning.md",
  "updated_at_taipei": "2026-12-18T23:05:27.668+08:00",
  "candidates": [
    {
      "idea_id": "20261217-breadth",
      "claim": "反彈轉區間，需重新站穩39030.44",
      "evidence": [
        {
          "source": "91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:reports/2026-12-18/evening.json",
          "time": "2026-12-18T22:55:10.918153+08:00",
          "fact": "開39030.44，高39409.04，低38131.29，收38437.38；600漲411跌"
        }
      ],
      "status": "wait",
      "next_check": "12/21 08:40 核對海外；09:05後站穩39030.44及廣度",
      "falsifier": "跌破38131.29",
      "change_reason": "原假說收盤守38411.45但盤中失守38267.23，未觸37487.85；續強不完整",
      "expiry": "2026-12-21T13:30:00+08:00"
    },
    {
      "idea_id": "20261217-credit",
      "claim": "正二信用修復延續但價格回吐",
      "evidence": [
        {
          "source": "91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:reports/2026-12-18/evening.json",
          "time": "2026-12-18T22:55:10.918153+08:00",
          "fact": "00631L收23.79，低23.62，融資-20483，法人+126882202股"
        }
      ],
      "status": "wait",
      "next_check": "12/21 08:40核對夜盤，盤中守23.62，盤後核對融資",
      "falsifier": "跌破23.62或價跌融資增加",
      "change_reason": "原22.92未破且融資下降，日線支持",
      "expiry": "2026-12-21T13:30:00+08:00"
    },
    {
      "idea_id": "20261217-divergence",
      "claim": "中美晶籌碼改善但147未守住",
      "evidence": [
        {
          "source": "91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:reports/2026-12-18/evening.json",
          "time": "2026-12-18T22:55:10.918153+08:00",
          "fact": "5483收144.5，高149，低143，法人+2307098股，融資-697"
        }
      ],
      "status": "wait",
      "next_check": "12/21 08:40核對半導體，盤中站穩147及盤後法人",
      "falsifier": "跌破143或法人續賣且融資增加",
      "change_reason": "原147盤中觸及但收盤未守；141未破，籌碼改善",
      "expiry": "2026-12-21T13:30:00+08:00"
    }
  ],
  "pending_checks": [
    "12/21下一交易日海外收盤與同契約夜盤基準",
    "櫃買廣度缺失、VIX延遲、歐洲缺失"
  ],
  "corrections_applied": [
    "承接晨報三個idea_id；原假說到期後以新證據更新",
    "發布稽核PASS 22:55:14；不以生成時間替代",
    "富時換股影響成交量解讀；不重算模型"
  ]
}
```

[ROLLING_ERROR_LOG]
來源 91aa3e0c18af2ecc87d47edef0dabda4df8fa8ec:ledger/model_scoreboard.json；正式近5筆MAE V0 517.0899999999995、V1 277.8971439987319、V2 455.0719368324368、V3 212.03145262432662；INSUFFICIENT_SAMPLE。正式與回放分離，不重算。
