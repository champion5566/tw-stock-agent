# OPEN-20261210-PM
Source ref b7eb77b6cb94a83d1e5e3db163e69583caede7eb
資料22:58截止。官方審計開盤39108.59，收38880.12；廣度853漲145跌，權值開高走低，信用擴張。主判等待，不建立ACT。晨報原稿404，不重建。

[PREDICTION_LEDGER]
晨報引用，非新預測。來源 b7eb77b6cb94a83d1e5e3db163e69583caede7eb:reports/2026-12-10/morning.json；formal_sample_eligible=false。
```json
{
  "warnings": [],
  "status": "UNCALIBRATED",
  "previous_session": "2026-12-09",
  "source": "TWSE MI_5MINS_HIST + dated MI_INDEX market totals",
  "previous_close": 38633.29,
  "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
  "models": {
    "V0-CARRY": {
      "center": 38633.29,
      "delta": 0,
      "return_pct": 0,
      "formula": "previous_close"
    },
    "V1-TX-ZERO-BASIS": {
      "center": 39704.54760123239,
      "delta": 1071.2576012323916,
      "return_pct": 2.7728873239436513,
      "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
      "night_last": 39695,
      "settlement_reference": {
        "status": "PASS",
        "price": 38624,
        "source": "TAIFEX futDataDown",
        "source_date": "2026-12-09",
        "delivery_month": "202612",
        "night_price": 39695,
        "contract_match": "broker_delivery_month"
      },
      "source": "Shioaji_futures_snapshot",
      "trade_time": "2026-12-10T04:59:59.217000+08:00",
      "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."
    },
    "V2-CROSS-BLEND": {
      "center": 39609.81795239354,
      "delta": 976.5279523935387,
      "return_pct": 2.527685196869169,
      "inputs": {
        "SP500": 0.013638351555922412,
        "SOX": 3.2944944990463743,
        "TOPIX": 0.98,
        "KOSPI": 2.21,
        "TX": 2.7728873239436513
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
      "center": 39365.68596429515,
      "delta": 732.3959642951527,
      "return_pct": 1.8957638976518767,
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
來源 b7eb77b6cb94a83d1e5e3db163e69583caede7eb:ledger/model_scoreboard.json；照錄現成分類，未重算。
```json
{
  "formal": {
    "n": 7,
    "dates": [
      "2026-12-02",
      "2026-12-03",
      "2026-12-04",
      "2026-12-07",
      "2026-12-08",
      "2026-12-09",
      "2026-12-10"
    ],
    "windows": {
      "5": {
        "n": 5,
        "models": {
          "V0-CARRY": {
            "n": 5,
            "mae": 346.14399999999875,
            "bias": 33.80399999999936,
            "direction_rate": 0,
            "mae_vs_v0": 0
          },
          "V1-TX-ZERO-BASIS": {
            "n": 4,
            "mae": 334.779710494111,
            "bias": 224.64943843338006,
            "direction_rate": 0.75,
            "mae_vs_v0": -42.86278950588894
          },
          "V2-CROSS-BLEND": {
            "n": 5,
            "mae": 327.91960834626224,
            "bias": 38.776646501244976,
            "direction_rate": 1,
            "mae_vs_v0": -18.22439165373653
          },
          "V3-SHRINK-075": {
            "n": 5,
            "mae": 181.41870625969895,
            "bias": 37.53348487593466,
            "direction_rate": 1,
            "mae_vs_v0": -164.72529374029983
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE",
        "leading_model_paired_n": 4
      },
      "20": {
        "n": 7,
        "models": {
          "V0-CARRY": {
            "n": 7,
            "mae": 356.1314285714273,
            "bias": -73.35142857142844,
            "direction_rate": 0,
            "mae_vs_v0": 0
          },
          "V1-TX-ZERO-BASIS": {
            "n": 5,
            "mae": 331.37767743534494,
            "bias": 243.2734597867602,
            "direction_rate": 0.6,
            "mae_vs_v0": 21.2916774353449
          },
          "V2-CROSS-BLEND": {
            "n": 7,
            "mae": 320.97343815953457,
            "bias": 97.39343693485405,
            "direction_rate": 1,
            "mae_vs_v0": -35.1579904118927
          },
          "V3-SHRINK-075": {
            "n": 7,
            "mae": 167.42222147679527,
            "bias": 54.70722055828394,
            "direction_rate": 1,
            "mae_vs_v0": -188.70920709463203
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE",
        "leading_model_paired_n": 5
      },
      "all": {
        "n": 7,
        "models": {
          "V0-CARRY": {
            "n": 7,
            "mae": 356.1314285714273,
            "bias": -73.35142857142844,
            "direction_rate": 0,
            "mae_vs_v0": 0
          },
          "V1-TX-ZERO-BASIS": {
            "n": 5,
            "mae": 331.37767743534494,
            "bias": 243.2734597867602,
            "direction_rate": 0.6,
            "mae_vs_v0": 21.2916774353449
          },
          "V2-CROSS-BLEND": {
            "n": 7,
            "mae": 320.97343815953457,
            "bias": 97.39343693485405,
            "direction_rate": 1,
            "mae_vs_v0": -35.1579904118927
          },
          "V3-SHRINK-075": {
            "n": 7,
            "mae": 167.42222147679527,
            "bias": 54.70722055828394,
            "direction_rate": 1,
            "mae_vs_v0": -188.70920709463203
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE",
        "leading_model_paired_n": 5
      }
    },
    "leading_model": "INSUFFICIENT_SAMPLE",
    "active_model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
    "by_model_revision": {
      "legacy-unversioned": {
        "n": 2,
        "dates": [
          "2026-11-25",
          "2026-12-01"
        ],
        "windows": {
          "5": {
            "n": 2,
            "models": {
              "V0-CARRY": {
                "n": 2,
                "mae": 69.70999999999913,
                "bias": 69.70999999999913,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 2,
                "mae": 810.2752545454532,
                "bias": -810.2752545454532,
                "direction_rate": 1,
                "mae_vs_v0": 740.5652545454541
              },
              "V2-CROSS-BLEND": {
                "n": 2,
                "mae": 967.3085984523968,
                "bias": -648.5040008096876,
                "direction_rate": 0.5,
                "mae_vs_v0": 897.5985984523977
              },
              "V3-SHRINK-075": {
                "n": 2,
                "mae": 708.2989488393032,
                "bias": -468.9505006072686,
                "direction_rate": 0.5,
                "mae_vs_v0": 638.5889488393041
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 2
          },
          "20": {
            "n": 2,
            "models": {
              "V0-CARRY": {
                "n": 2,
                "mae": 69.70999999999913,
                "bias": 69.70999999999913,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 2,
                "mae": 810.2752545454532,
                "bias": -810.2752545454532,
                "direction_rate": 1,
                "mae_vs_v0": 740.5652545454541
              },
              "V2-CROSS-BLEND": {
                "n": 2,
                "mae": 967.3085984523968,
                "bias": -648.5040008096876,
                "direction_rate": 0.5,
                "mae_vs_v0": 897.5985984523977
              },
              "V3-SHRINK-075": {
                "n": 2,
                "mae": 708.2989488393032,
                "bias": -468.9505006072686,
                "direction_rate": 0.5,
                "mae_vs_v0": 638.5889488393041
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 2
          },
          "all": {
            "n": 2,
            "models": {
              "V0-CARRY": {
                "n": 2,
                "mae": 69.70999999999913,
                "bias": 69.70999999999913,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 2,
                "mae": 810.2752545454532,
                "bias": -810.2752545454532,
                "direction_rate": 1,
                "mae_vs_v0": 740.5652545454541
              },
              "V2-CROSS-BLEND": {
                "n": 2,
                "mae": 967.3085984523968,
                "bias": -648.5040008096876,
                "direction_rate": 0.5,
                "mae_vs_v0": 897.5985984523977
              },
              "V3-SHRINK-075": {
                "n": 2,
                "mae": 708.2989488393032,
                "bias": -468.9505006072686,
                "direction_rate": 0.5,
                "mae_vs_v0": 638.5889488393041
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 2
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE"
      },
      "tx-day-settlement-sp500-40-30-15-10-5": {
        "n": 7,
        "dates": [
          "2026-12-02",
          "2026-12-03",
          "2026-12-04",
          "2026-12-07",
          "2026-12-08",
          "2026-12-09",
          "2026-12-10"
        ],
        "windows": {
          "5": {
            "n": 5,
            "models": {
              "V0-CARRY": {
                "n": 5,
                "mae": 346.14399999999875,
                "bias": 33.80399999999936,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 4,
                "mae": 334.779710494111,
                "bias": 224.64943843338006,
                "direction_rate": 0.75,
                "mae_vs_v0": -42.86278950588894
              },
              "V2-CROSS-BLEND": {
                "n": 5,
                "mae": 327.91960834626224,
                "bias": 38.776646501244976,
                "direction_rate": 1,
                "mae_vs_v0": -18.22439165373653
              },
              "V3-SHRINK-075": {
                "n": 5,
                "mae": 181.41870625969895,
                "bias": 37.53348487593466,
                "direction_rate": 1,
                "mae_vs_v0": -164.72529374029983
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 4
          },
          "20": {
            "n": 7,
            "models": {
              "V0-CARRY": {
                "n": 7,
                "mae": 356.1314285714273,
                "bias": -73.35142857142844,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 5,
                "mae": 331.37767743534494,
                "bias": 243.2734597867602,
                "direction_rate": 0.6,
                "mae_vs_v0": 21.2916774353449
              },
              "V2-CROSS-BLEND": {
                "n": 7,
                "mae": 320.97343815953457,
                "bias": 97.39343693485405,
                "direction_rate": 1,
                "mae_vs_v0": -35.1579904118927
              },
              "V3-SHRINK-075": {
                "n": 7,
                "mae": 167.42222147679527,
                "bias": 54.70722055828394,
                "direction_rate": 1,
                "mae_vs_v0": -188.70920709463203
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 5
          },
          "all": {
            "n": 7,
            "models": {
              "V0-CARRY": {
                "n": 7,
                "mae": 356.1314285714273,
                "bias": -73.35142857142844,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 5,
                "mae": 331.37767743534494,
                "bias": 243.2734597867602,
                "direction_rate": 0.6,
                "mae_vs_v0": 21.2916774353449
              },
              "V2-CROSS-BLEND": {
                "n": 7,
                "mae": 320.97343815953457,
                "bias": 97.39343693485405,
                "direction_rate": 1,
                "mae_vs_v0": -35.1579904118927
              },
              "V3-SHRINK-075": {
                "n": 7,
                "mae": 167.42222147679527,
                "bias": 54.70722055828394,
                "direction_rate": 1,
                "mae_vs_v0": -188.70920709463203
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 5
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE"
      }
    },
    "total_n": 9,
    "pending_dates": [],
    "rows": [
      {
        "date": "2026-11-25",
        "actual": 39983.91,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261101&response=json#session=2026-11-25",
        "original_ref": "700198886f73dcd68dfcdf28cd4463ef696cd441:predictions/2026-11-25/morning.md",
        "model_revision": "legacy-unversioned",
        "scores": {
          "V0-CARRY": {
            "signed_error": 138.43999999999505,
            "absolute_error": 138.43999999999505,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": -1501.9100000000035,
            "absolute_error": 1501.9100000000035,
            "direction_match": true
          },
          "V2-CROSS-BLEND": {
            "signed_error": -1615.8125992620844,
            "absolute_error": 1615.8125992620844,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": -1177.2494494465718,
            "absolute_error": 1177.2494494465718,
            "direction_match": true
          }
        }
      },
      {
        "date": "2026-12-01",
        "actual": 41118.57,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-01",
        "original_ref": "00f2a54db87f09499d0d916d6e02fd18c7475100:ledger/opening/2026-12-01.json",
        "model_revision": "legacy-unversioned",
        "scores": {
          "V0-CARRY": {
            "signed_error": 0.9800000000032014,
            "absolute_error": 0.9800000000032014,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": -118.64050909090292,
            "absolute_error": 118.64050909090292,
            "direction_match": true
          },
          "V2-CROSS-BLEND": {
            "signed_error": 318.80459764270927,
            "absolute_error": 318.80459764270927,
            "direction_match": false
          },
          "V3-SHRINK-075": {
            "signed_error": 239.34844823203457,
            "absolute_error": 239.34844823203457,
            "direction_match": false
          }
        }
      },
      {
        "date": "2026-12-02",
        "actual": 42262.38,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-02",
        "original_ref": "0540db8387b2ad79a47e09fd0c5716b8aa4c49bd:predictions/2026-12-02/morning.md",
        "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
        "scores": {
          "V0-CARRY": {
            "signed_error": -722.3399999999965,
            "absolute_error": 722.3399999999965,
            "direction_match": false
          },
          "V2-CROSS-BLEND": {
            "signed_error": 547.5434257115921,
            "absolute_error": 547.5434257115921,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": 230.07256928369316,
            "absolute_error": 230.07256928369316,
            "direction_match": true
          }
        }
      },
      {
        "date": "2026-12-03",
        "actual": 41212.15,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-03",
        "original_ref": "2b56cb24d08e1365962070cee9347adcb20b8b21:ledger/opening/2026-12-03.json",
        "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
        "scores": {
          "V0-CARRY": {
            "signed_error": 39.86000000000058,
            "absolute_error": 39.86000000000058,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": 317.76954520028085,
            "absolute_error": 317.76954520028085,
            "direction_match": false
          },
          "V2-CROSS-BLEND": {
            "signed_error": -59.672599673838704,
            "absolute_error": 59.672599673838704,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": -34.78944975537888,
            "absolute_error": 34.78944975537888,
            "direction_match": true
          }
        }
      },
      {
        "date": "2026-12-04",
        "actual": 42348.64,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-04",
        "original_ref": "8e933b09a43c93665f8b940a319a2565d7836895:ledger/opening/2026-12-04.json",
        "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
        "scores": {
          "V0-CARRY": {
            "signed_error": -305.5500000000029,
            "absolute_error": 305.5500000000029,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": -66.43005068773346,
            "absolute_error": 66.43005068773346,
            "direction_match": true
          },
          "V2-CROSS-BLEND": {
            "signed_error": 384.5205621019413,
            "absolute_error": 384.5205621019413,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": 212.0029215764589,
            "absolute_error": 212.0029215764589,
            "direction_match": true
          }
        }
      },
      {
        "date": "2026-12-07",
        "actual": 40456.67,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-07",
        "original_ref": "4b23a2c7d0ce0fc11f5c5e4dd112136df178e639:ledger/opening/2026-12-07.json",
        "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
        "scores": {
          "V0-CARRY": {
            "signed_error": 506.7900000000009,
            "absolute_error": 506.7900000000009,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": 522.9006966225861,
            "absolute_error": 522.9006966225861,
            "direction_match": false
          },
          "V2-CROSS-BLEND": {
            "signed_error": -271.0184461540048,
            "absolute_error": 271.0184461540048,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": -76.56633461550518,
            "absolute_error": 76.56633461550518,
            "direction_match": true
          }
        }
      },
      {
        "date": "2026-12-08",
        "actual": 38663.35,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-08",
        "original_ref": "de7ae896f9ac73c157007ad93f6a0f10e6bf097c:ledger/opening/2026-12-08.json",
        "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
        "scores": {
          "V0-CARRY": {
            "signed_error": 222.9300000000003,
            "absolute_error": 222.9300000000003,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": -153.8304934337284,
            "absolute_error": 153.8304934337284,
            "direction_match": true
          },
          "V2-CROSS-BLEND": {
            "signed_error": -451.8389584585384,
            "absolute_error": 451.8389584585384,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": -283.14671884390555,
            "absolute_error": 283.14671884390555,
            "direction_match": true
          }
        }
      },
      {
        "date": "2026-12-09",
        "actual": 38756.66,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json#session=2026-12-09",
        "original_ref": "e3f5235556ae41c5e77fe60ae022faee426c76a7:predictions/2026-12-09/morning.md",
        "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
        "scores": {
          "V0-CARRY": {
            "signed_error": 220.14999999999418,
            "absolute_error": 220.14999999999418,
            "direction_match": false
          },
          "V2-CROSS-BLEND": {
            "signed_error": 30.99212262328365,
            "absolute_error": 30.99212262328365,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": 78.28159196746856,
            "absolute_error": 78.28159196746856,
            "direction_match": true
          }
        }
      },
      {
        "date": "2026-12-10",
        "actual": 39108.59,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201&response=json",
        "original_ref": "b9a4997b124095adf89e1ef0fc7b9c1e8cc095cc:ledger/opening/2026-12-10.json",
        "model_revision": "tx-day-settlement-sp500-40-30-15-10-5",
        "scores": {
          "V0-CARRY": {
            "signed_error": -475.29999999999563,
            "absolute_error": 475.29999999999563,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": 595.957601232396,
            "absolute_error": 595.957601232396,
            "direction_match": true
          },
          "V2-CROSS-BLEND": {
            "signed_error": 501.2279523935431,
            "absolute_error": 501.2279523935431,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": 257.0959642951566,
            "absolute_error": 257.0959642951566,
            "direction_match": true
          }
        }
      }
    ]
  },
  "replay": {
    "n": 1,
    "dates": [
      "2026-11-24"
    ],
    "windows": {
      "5": {
        "n": 1,
        "models": {
          "V0-CARRY": {
            "n": 1,
            "mae": 2337.020000000004,
            "bias": -2337.020000000004,
            "direction_rate": 0,
            "mae_vs_v0": 0
          },
          "V1-TX-ZERO-BASIS": {
            "n": 1,
            "mae": 680.0899999999965,
            "bias": 680.0899999999965,
            "direction_rate": 1,
            "mae_vs_v0": -1656.9300000000076
          },
          "V2-CROSS-BLEND": {
            "n": 1,
            "mae": 1211.862820018694,
            "bias": 1211.862820018694,
            "direction_rate": 1,
            "mae_vs_v0": -1125.15717998131
          },
          "V3-SHRINK-075": {
            "n": 1,
            "mae": 324.64211501402315,
            "bias": 324.64211501402315,
            "direction_rate": 1,
            "mae_vs_v0": -2012.377884985981
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE",
        "leading_model_paired_n": 1
      },
      "20": {
        "n": 1,
        "models": {
          "V0-CARRY": {
            "n": 1,
            "mae": 2337.020000000004,
            "bias": -2337.020000000004,
            "direction_rate": 0,
            "mae_vs_v0": 0
          },
          "V1-TX-ZERO-BASIS": {
            "n": 1,
            "mae": 680.0899999999965,
            "bias": 680.0899999999965,
            "direction_rate": 1,
            "mae_vs_v0": -1656.9300000000076
          },
          "V2-CROSS-BLEND": {
            "n": 1,
            "mae": 1211.862820018694,
            "bias": 1211.862820018694,
            "direction_rate": 1,
            "mae_vs_v0": -1125.15717998131
          },
          "V3-SHRINK-075": {
            "n": 1,
            "mae": 324.64211501402315,
            "bias": 324.64211501402315,
            "direction_rate": 1,
            "mae_vs_v0": -2012.377884985981
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE",
        "leading_model_paired_n": 1
      },
      "all": {
        "n": 1,
        "models": {
          "V0-CARRY": {
            "n": 1,
            "mae": 2337.020000000004,
            "bias": -2337.020000000004,
            "direction_rate": 0,
            "mae_vs_v0": 0
          },
          "V1-TX-ZERO-BASIS": {
            "n": 1,
            "mae": 680.0899999999965,
            "bias": 680.0899999999965,
            "direction_rate": 1,
            "mae_vs_v0": -1656.9300000000076
          },
          "V2-CROSS-BLEND": {
            "n": 1,
            "mae": 1211.862820018694,
            "bias": 1211.862820018694,
            "direction_rate": 1,
            "mae_vs_v0": -1125.15717998131
          },
          "V3-SHRINK-075": {
            "n": 1,
            "mae": 324.64211501402315,
            "bias": 324.64211501402315,
            "direction_rate": 1,
            "mae_vs_v0": -2012.377884985981
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE",
        "leading_model_paired_n": 1
      }
    },
    "leading_model": "INSUFFICIENT_SAMPLE",
    "active_model_revision": "legacy-unversioned",
    "by_model_revision": {
      "legacy-unversioned": {
        "n": 1,
        "dates": [
          "2026-11-24"
        ],
        "windows": {
          "5": {
            "n": 1,
            "models": {
              "V0-CARRY": {
                "n": 1,
                "mae": 2337.020000000004,
                "bias": -2337.020000000004,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 1,
                "mae": 680.0899999999965,
                "bias": 680.0899999999965,
                "direction_rate": 1,
                "mae_vs_v0": -1656.9300000000076
              },
              "V2-CROSS-BLEND": {
                "n": 1,
                "mae": 1211.862820018694,
                "bias": 1211.862820018694,
                "direction_rate": 1,
                "mae_vs_v0": -1125.15717998131
              },
              "V3-SHRINK-075": {
                "n": 1,
                "mae": 324.64211501402315,
                "bias": 324.64211501402315,
                "direction_rate": 1,
                "mae_vs_v0": -2012.377884985981
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 1
          },
          "20": {
            "n": 1,
            "models": {
              "V0-CARRY": {
                "n": 1,
                "mae": 2337.020000000004,
                "bias": -2337.020000000004,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 1,
                "mae": 680.0899999999965,
                "bias": 680.0899999999965,
                "direction_rate": 1,
                "mae_vs_v0": -1656.9300000000076
              },
              "V2-CROSS-BLEND": {
                "n": 1,
                "mae": 1211.862820018694,
                "bias": 1211.862820018694,
                "direction_rate": 1,
                "mae_vs_v0": -1125.15717998131
              },
              "V3-SHRINK-075": {
                "n": 1,
                "mae": 324.64211501402315,
                "bias": 324.64211501402315,
                "direction_rate": 1,
                "mae_vs_v0": -2012.377884985981
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 1
          },
          "all": {
            "n": 1,
            "models": {
              "V0-CARRY": {
                "n": 1,
                "mae": 2337.020000000004,
                "bias": -2337.020000000004,
                "direction_rate": 0,
                "mae_vs_v0": 0
              },
              "V1-TX-ZERO-BASIS": {
                "n": 1,
                "mae": 680.0899999999965,
                "bias": 680.0899999999965,
                "direction_rate": 1,
                "mae_vs_v0": -1656.9300000000076
              },
              "V2-CROSS-BLEND": {
                "n": 1,
                "mae": 1211.862820018694,
                "bias": 1211.862820018694,
                "direction_rate": 1,
                "mae_vs_v0": -1125.15717998131
              },
              "V3-SHRINK-075": {
                "n": 1,
                "mae": 324.64211501402315,
                "bias": 324.64211501402315,
                "direction_rate": 1,
                "mae_vs_v0": -2012.377884985981
              }
            },
            "leading_model": "INSUFFICIENT_SAMPLE",
            "leading_model_paired_n": 1
          }
        },
        "leading_model": "INSUFFICIENT_SAMPLE"
      }
    },
    "total_n": 1,
    "pending_dates": [],
    "rows": [
      {
        "date": "2026-11-24",
        "actual": 39148.91,
        "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261101&response=json",
        "original_ref": "64eb11a8ac5416f44927eb9e2727a093dfb202b4:ledger/replay/2026-11-24.json",
        "model_revision": "legacy-unversioned",
        "scores": {
          "V0-CARRY": {
            "signed_error": -2337.020000000004,
            "absolute_error": 2337.020000000004,
            "direction_match": false
          },
          "V1-TX-ZERO-BASIS": {
            "signed_error": 680.0899999999965,
            "absolute_error": 680.0899999999965,
            "direction_match": true
          },
          "V2-CROSS-BLEND": {
            "signed_error": 1211.862820018694,
            "absolute_error": 1211.862820018694,
            "direction_match": true
          },
          "V3-SHRINK-075": {
            "signed_error": 324.64211501402315,
            "absolute_error": 324.64211501402315,
            "direction_match": true
          }
        }
      }
    ]
  }
}
```

[RESEARCH_STATE]
```json
{
  "version": "research-state-v1",
  "report_id": "OPEN-20261210-PM",
  "parent_report_id": null,
  "updated_at_taipei": "2026-12-10T23:02:30+08:00",
  "state_initialised_now": true,
  "candidates": [
    {
      "idea_id": "20261210-breadth",
      "claim": "廣度改善但權值開高走低",
      "evidence": [
        {
          "source": "b7eb77b6cb94a83d1e5e3db163e69583caede7eb:reports/2026-12-10/evening.json",
          "time": "2026-12-10T22:52:30+08:00",
          "detail": "853漲145跌；收38880.12"
        }
      ],
      "status": "WATCH",
      "next_check": "09:05後收復39108.59且廣度正向",
      "falsifier": "跌破38738.29或廣度轉負",
      "change_reason": "state_initialised_now",
      "expiry": "2026-12-11 close"
    },
    {
      "idea_id": "20261210-credit",
      "claim": "正二信用擴張風險",
      "evidence": [
        {
          "source": "b7eb77b6cb94a83d1e5e3db163e69583caede7eb:reports/2026-12-10/evening.json",
          "time": "2026-12-10T22:52:30+08:00",
          "detail": "00631L法人淨賣45543471股，融資+5556"
        }
      ],
      "status": "WATCH",
      "next_check": "08:40核夜盤；盤後核融資",
      "falsifier": "價格修復且融資收縮",
      "change_reason": "state_initialised_now",
      "expiry": "2026-12-11 close"
    },
    {
      "idea_id": "20261210-smallsemi",
      "claim": "中小半導體修復待量能確認",
      "evidence": [
        {
          "source": "b7eb77b6cb94a83d1e5e3db163e69583caede7eb:reports/2026-12-10/evening.json",
          "time": "2026-12-10T22:52:30+08:00",
          "detail": "3707收48.15、5483收146，法人買超"
        }
      ],
      "status": "WATCH",
      "next_check": "09:05後突破49.1及149.5且量能改善",
      "falsifier": "分別跌破47.8及144",
      "change_reason": "state_initialised_now",
      "expiry": "2026-12-11 close"
    }
  ],
  "pending_checks": [
    "晨報原稿404；教師訂正未核實",
    "正式樣本資格待核",
    "夜盤合約基準缺失"
  ],
  "corrections_applied": []
}
```
