# Daily Log

## Bankroll

- Starting bankroll: 100u = $10,000 MXN.
- Unit size: 1u = $100 MXN.

## Index

- 2026-05-20: Scaffold initialized.
- 2026-05-20: First Bovada model close. Record 1-2-0, -4.570u, -$1,642.86 MXN.
- 2026-05-21: Fresh-morning rerun close. Best bets 2-1-0, +1.147u, +$254.19 MXN. Watchlist 3-3-0, $0 risk.
- 2026-06-06: Full tracker close 9-6-1, -$531.62 MXN on $7,700 risked. Conversational 11-pick card: 7-3-1, +$764.68 MXN.
- 2026-06-07: Executed 5-pick card close 1-4-0, -$2,100.00 MXN on $2,600 risked.

## Rolling Metrics

- Graded bets: 43
- W/L/P: 19-21-3
- Profit u: -38.876
- Profit MXN: -$5,418.39
- ROI: -23.46%
- Graded-only bankroll: $4,581.61 MXN
- Open executed bets: 5
- Average CLV:

## Lessons

- Record recurring errors, source gaps, model misses and rule changes here.
- 2026-05-20: Do not upgrade hits allowed to PRIME from H/9, WHIP and ERA alone. Need contact-quality/opponent profile or apply a volatility cap.
- 2026-05-20: K overs need opponent K%, recent CSW/SwStr and pitch-count confirmation. Pitcher season K/9 alone overstated Carmen Mlodzinski.
- 2026-05-20: Add game-level exposure review. Two PRIME positions in PIT@STL created concentrated risk.
- 2026-05-20: Ohtani under hits allowed validated elite contact-suppression unders as STRONG when EV is moderate, not automatic PRIME.
- 2026-05-21: Do not lock overnight or early slate as final. Bovada coverage expanded from 759 parsed props to 1417 after the fresh morning rerun, and the optimal card changed materially.
- 2026-05-21: Fresh rerun avoided a K-heavy card. The final 3-bet card went 2-1 (+1.147u), while the displaced early K/watch group was mixed and included misses from Casey Mize and Dustin May.
- 2026-05-21: Pitcher K props need a stricter confirmation layer before PRIME sizing. David Peterson projected 7.43 vs 4.5 with strong EV but finished with 3 Ks; season K/9 plus projection edge is not enough by itself.
- 2026-05-21: Hits allowed unders showed better payout quality when projection gap was large: Carlos Rodon under 4.5 H and Spencer Strider under 4.5 H both cashed at real stake. Keep them eligible for PRIME/STRONG, but require contact suppression plus role confirmation.
- 2026-05-21: Keep displaced signals as WATCH with 0u. They produced useful calibration data without polluting P&L: watchlist went 3-3 with no bankroll exposure.
- 2026-06-06: The 11-pick conversational card closed 7-3-1 for +$764.68 MXN, but five additional tracked bets went 2-3 for -$1,296.30 MXN and turned the full day negative. Reconcile the final card once before execution and do not combine successive model runs without a fresh exposure check.
- 2026-06-06: Total risk reached $7,700 MXN, above the configured combined pitcher and batter caps of $4,500 MXN. Card versioning and execution-level cap enforcement are required when multiple snapshots are played.
- 2026-06-06: Pitcher props finished 8-3 for +$1,083.76 MXN while batter total bases finished 1-3-1 for -$1,615.38 MXN. Treat this as an audit signal, not a one-day reason to retune the model.
- 2026-06-06: Ben Rice was voided after BOS@NYY was postponed; the tracker records DNP-VOID with zero profit.
- 2026-06-07: The executed card was Yordan Alvarez, Jameson Taillon, Ben Rice, Shane Drohan and Sandy Alcantara. Reconcile the tracker to the final played card before grading so unplayed recommendations do not enter P&L.
- 2026-06-07: Do not auto-grade until every game is final. An early SF@CHC boxscore contained zero-value placeholders for Taillon before the final line was available.
- 2026-06-07: Batter core went 0-2 and pitcher core 1-2. Keep this as calibration evidence; one slate does not justify retuning matchup multipliers.
