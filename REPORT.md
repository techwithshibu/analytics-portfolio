# PhonePe Pulse | India payments review
**Q4 2022 compared with Q4 2021** · Source period 2018 Q1 to 2022 Q4

## Payment counts grew faster than payment value

| National indicator | Q4 2021 | Q4 2022 | Annual change |
|---|---:|---:|---:|
| Transactions | 6.63 billion | 12.03 billion | +81.6% |
| Payment value | ₹11.62 trillion | ₹18.91 trillion | +62.8% |
| Registered users | 351.16 million | 433.95 million | +23.6% |
| Average payment | ₹1,754 | ₹1,572 | −10.4% |

Quarterly payments per registered user rose from 18.9 to 27.7. This suggests more activity relative to the size of the registered base. The files do not identify individual payers, so the ratio cannot establish retention or how often active users paid.

## Where payment activity concentrated

**Telangana** led with 1.82 billion transactions. Hyderabad contributed 1.13 billion, roughly 62% of the state total. Maharashtra ranked second by transactions at 1.69 billion and first by registrations at 55.95 million. Karnataka recorded 1.38 billion transactions. Together these three states accounted for about 40.6% of national volume.

For capacity planning, examine Hyderabad and Bengaluru Urban first. Compare peak-hour traffic and failure rates before choosing where to increase capacity. Quarterly totals alone cannot identify service bottlenecks.

## Different payment types led on count and value

Merchant payments contributed 6.57 billion transactions, about 54.6% of volume, and 19.4% of value. Peer-to-peer payments accounted for 37.1% of volume and 77.1% of value. Track merchant checkout completion separately from peer-to-peer transfer reliability. A single average payment measure can obscure changes in this mix.

## How the numbers were built

The six supplied PhonePe Pulse CSVs are historical extracts. The project covers 36 states and union territories across 20 quarters. The unnamed export index is ignored. State names are standardized and the district suffix is removed. Delhi's Central and Central Delhi labels are aligned.

- map_transaction and map_user join one-to-one on state, district and quarter. Four registration-only rows in Arunachal Pradesh retain missing payment fields. Counts and rupee totals roll up from districts.
- top_transaction and top_user add two membership flags. Both supplied shortlists match the respective district counts. Summing them into the full records would duplicate activity.
- aggregated_transaction supplies the category breakdown. The 720 state-quarter counts reconcile exactly. Value differences from floating-point aggregation are under ₹0.03 per state-quarter.
- aggregated_user supplies the brand split through 2022 Q1. Its counts reconcile to registrations in covered quarters. National brand shares are recalculated from counts. Adding state percentages would distort the result.

Registration counts are snapshots and are never summed over time. Average payment equals total value divided by transaction count. Shares use the same-quarter national total for geographic comparisons and the selected geography for categories and brands. Annual change equals 100 × (current quarter / same quarter last year − 1). No comparison is shown when the baseline is unavailable. Payment value measures money processed. Revenue, fees and profitability cannot be calculated from these files.

