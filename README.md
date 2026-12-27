# Tech With Shibu · Data analytics portfolio

Four interactive Streamlit projects covering sports forecasting, fund screening, tourism recommendations and digital payments. Open **portfolio.py** to switch projects in the sidebar. Each app also runs independently.

| Project | Question to explore | Evidence |
| --- | --- | --- |
| [Bundesliga](football.py) | With ten rounds left, who was likely to win the league? | 6,120 matches across two divisions, 360 official standings checks, 700 simulation checkpoints |
| [Mutual funds](funds.py) | How does a risk penalty change the shortlist? | 793 records, interactive scoring, side-by-side comparisons and a top-30 export |
| [Tourism](tourism.py) | How do preferences change the suggested itinerary? | 49,208 visits, 30 attractions and 5,400 precomputed scenarios |
| [PhonePe](phonepe.py) | Which states lead on volume, value and registrations? | 20 quarters, 36 states and territories, 13 metrics, 3D map and district drill-down |

## Run the portfolio

Use Python 3.12 or newer. From the repository root run the following in a virtual environment.

```bash
python -m pip install -r requirements.txt
python -m streamlit run portfolio.py
```

To launch an individual project, replace portfolio.py with football.py, funds.py, tourism.py or phonepe.py. For Streamlit Community Cloud choose the main branch and portfolio.py. No database credentials are required.

## What the analysis shows

**Football.** The [Elo and Poisson model](elo.py) trained on 2016/17–2018/19 and was tested on 4,284 subsequent matches through 2025/26. In the Bundesliga, the Brier score fell from 0.652 for the historical baseline to 0.602 for Elo. In the second division it fell from 0.651 to 0.636. Each checkpoint simulates 10,000 finishes. Use the 2022/23 season at round 24 to compare the forecast with the final result. [OpenLigaDB](https://www.openligadb.de/) provided the original fixtures and standings for the PostgreSQL project. This edition runs on portable extracts. Run python rebuild_football.py to regenerate the model tables from fixtures.csv.

**Funds.** The project notebook's historical scoring formula weights three-year return, fees, age and positive one-year return. Set the risk weight to 25% to see how the shortlist changes. The snapshot has 768 unique scheme names. Original ranks distinguish duplicate labels. Returns have no reliable as-of date and the dashboard is for educational comparisons only.

**Tourism.** The hybrid recommender achieved a 76.7% hit rate at five suggestions versus 73.8% for popularity on 859 eligible returning visitors. The public planner uses selected favourites, so its experience differs from that evaluation. A weighted random forest predicts travel group and a separate forest estimates ratings. The public files contain aggregates, similarity scores and precomputed outputs for 15 origin countries. The [training code](prepare_tourism.py) requires the original restricted visit table, excluded here. The public dashboard runs without it.

**Payments.** Q4 2022 volume grew 81.6% year over year while average payment declined 10.4%. [Read the analysis](REPORT.md). Source data comes from six PhonePe Pulse project extracts. The map uses simplified [Vardhan Maps](https://github.com/Vardhan-Systems/vardhan-maps) geometry © OpenStreetMap contributors under ODbL 1.0. See [attribution](ATTRIBUTION.md). Use the flat view when WebGL is unavailable.

## Verification

Run both scripts from the repository root. Tests cover app navigation, model output totals, fund score reconstruction, tourism coverage, PhonePe reconciliation and missing periods.

```bash
python check_apps.py
python check_pulse.py
```

Project implementation and testing included AI assistance. All dashboards use historical extracts.
