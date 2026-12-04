# Undervisited Radar

A deterministic Python 3.13 standard-library forecaster for small Roblox games.
It uses only snapshot measurements: names, creators, dates, and identifiers do
not contribute to predictions. Identifiers are returned only to identify picks.

For each game, the model measures the last three active days' traffic, log-linear
trend, deviation from that trend, recent growth, and traffic remaining near its
peak. Favorites per visit and session length act as retention proxies. The base
score is `log(30 * recent_daily_level / (100000 - visits))`.

The hand-tuned additions are 18 times daily log growth, 4 times the favorites
ratio above 0.05, and 0.03 times session minutes above 12. Call their combined
retention contribution `q`. Negative retention contributes `3*q`, while positive
retention contributes `q`: weak favorites and short sessions make observed growth
less likely to persist over the forecast horizon. Penalties are 3 times
trend residual deviation, 3 times peak-shape deficit below 0.7, 2 times excess
log recent growth above 2.8, and 0.004 per day of age beyond 45. Launches blend
their observed slope with a 0.06 prior, reaching full trust at seven days; their
uncertainty penalty is up to 1.8. Growth is capped between -0.12 and 0.24.

Platform drift is the median last-three/first-three traffic ratio of established
games, with a 20-visit smoothing offset. This resists individual viral spikes;
aggregate platform totals were also examined during calibration. Drift adds
`2 * (drift - 1)` to the score. A week returns no picks when drift is below 0.84
and fewer than 20 eligible games have sustained momentum (slope > 0.065,
residual deviation < 0.25, and recent daily level > 200).

Only eligible games with scores at least 0.2 in quiet conditions (drift < 0.98),
0 in normal conditions (drift < 1.15), or -1 in viral conditions are returned.
The list is capped at ten and is never padded. Ties preserve snapshot order.
Missing or malformed inputs degrade to an empty answer. No network, randomness,
clock, external model, or runtime reference data is used.

Run with `python3.13 main.py [input_directory] [output_directory]`.
Defaults are `/input` and `/output`. The program discovers `.in` files and writes
compact JSON to matching `.out` files, creating the output directory as needed.
It does not use stdin or stdout for task I/O.

Local validation used Python 3.13.18 subprocesses and the official kit Node
checker directly on all 13 public cases. Every case ran twice with byte-identical
outputs. These are calibration results on public practice data, not an estimate
of hidden-test performance.

| Case | Score | Picks / breakouts | Result |
| --- | ---: | ---: | --- |
| ex1 | 1.000000 | 1 / 1 | PASS |
| p01 | 0.613147 | 2 / 2 | PASS |
| p02 | 0.613147 | 1 / 2 | PASS |
| p03 | 0.765361 | 2 / 3 | PASS |
| p04 | 0.616434 | 5 / 5 | PASS |
| p05 | 0.636682 | 2 / 4 | PASS |
| p06 | 0.652554 | 6 / 7 | PASS |
| p07 | 0.709740 | 10 / 15 | PASS |
| p08 | 0.936379 | 10 / 14 | PASS |
| p09 | 0.754269 | 10 / 16 | PASS |
| p10 | 1.000000 | 0 / 0 | PASS |
| p11 | 1.000000 | 0 / 0 | PASS |
| p12 | 1.000000 | 0 / 0 | PASS |

Dev points: **100/100**, no failures. Mean over the nine breakout
practice weeks improved from **0.681230 to 0.699746**; the worst improved
from **0.553146 to 0.613147**. No individual case regressed. The three
zero-breakout cases still return empty lists. Worst final measured case runtime
including interpreter startup was **117.28 ms**, below the 2-second cap.

Three candidates were evaluated on the complete suite. The stronger downside
retention penalty was accepted. Faster launch confidence (full trust by day four)
was rejected because it reduced dev points to 92. Slower launch confidence (full
trust by day fourteen) retained 100 points but reduced p06 by more than 0.02, so
it was also rejected. The final launch confidence still reaches full trust at
seven days. Throwaway diagnosis, candidate snapshots, and validation artifacts
live outside the deliverable repository.
