# v9 summary (docs/PREREG_v9.md)

| cond | setup | n | success | 27B tokens median | 27B tokens total | agent time median (s) | final goal ok | escalated msgs |
|---|---|---|---|---|---|---|---|---|
| concat | a | 88 | 86 | 2462 | 204758 | 15.4 | — | — |
| sharded | a | 88 | 77 | 8186 | 717143 | 49.6 | — | — |
| sharded | b | 88 | 74 | 5212 | 445558 | 29.2 | 63 | — |
| sharded | c | 88 | 23 | 796 | 100588 | 11.9 | 36 | — |
| sharded | cplus | 88 | 23 | 796 | 104519 | 12.0 | 36 | 0/538 |
| sharded | call | 88 | 83 | 2628 | 211584 | 21.2 | 52 | — |
| sharded | cfilt | 88 | 75 | 1988 | 199485 | 20.6 | 52 | — |
| sharded | aend | 88 | 87 | 2596 | 210319 | 13.9 | 0 | — |
| sharded | ball | 88 | 85 | 5586 | 476585 | 31.2 | 64 | — |
| sharded | bready | 88 | 81 | 4652 | 432636 | 26.5 | 0 | — |
| sharded | cready | 88 | 45 | 767 | 112487 | 7.4 | 0 | — |
| sharded | cpready | 88 | 75 | 3349 | 337797 | 23.7 | 0 | — |
| sharded | aturn | 88 | 77 | 8068 | 695412 | 51.3 | 0 | — |
| sharded | cturn | 88 | 69 | 5370 | 475428 | 38.1 | 51 | — |
| sharded | bturn | 88 | 83 | 10746 | 909538 | 58.9 | 72 | — |
| sharded | cturn2 | 11 | 11 | 7457 | 78432 | 52.9 | 11 | — |
| sharded | cturn3 | 88 | 78 | 7412 | 652126 | 52.3 | 55 | — |
| noisy | a | 88 | 80 | 13418 | 1144454 | 80.2 | — | — |
| noisy | b | 88 | 53 | 6372 | 580018 | 68.0 | 51 | — |
| noisy | c | 88 | 23 | 795 | 105601 | 25.9 | 35 | — |
| noisy | cplus | 88 | 23 | 796 | 107044 | 25.7 | 35 | 0/890 |
| noisy | call | 88 | 83 | 2818 | 234059 | 24.6 | 51 | — |
| noisy | cfilt | 88 | 76 | 2422 | 213350 | 24.4 | 51 | — |
| noisy | aend | 88 | 86 | 2698 | 218453 | 14.0 | 0 | — |
| noisy | ball | 88 | 81 | 7580 | 656417 | 39.7 | 51 | — |
| noisy | bready | 88 | 73 | 5658 | 511171 | 26.2 | 0 | — |
| noisy | cready | 88 | 43 | 802 | 124702 | 7.5 | 0 | — |
| noisy | cpready | 88 | 62 | 3645 | 364455 | 20.8 | 0 | — |
| noisy | aturn | 88 | 80 | 12266 | 1090240 | 85.3 | 0 | — |
| noisy | cturn | 88 | 71 | 6162 | 524344 | 43.1 | 50 | — |
| noisy | bturn | 88 | 80 | 16264 | 1343480 | 86.6 | 72 | — |
| noisy | cturn2 | 88 | 74 | 11376 | 946201 | 85.1 | 54 | — |
| noisy | cturn3 | 88 | 77 | 11415 | 994874 | 83.9 | 54 | — |

## Pre-registered tests (paired, McNemar exact two-sided)

- **H9-1** a CONCAT vs a NOISY: n=88, CONCAT-only wins 7, NOISY-only wins 1, p=0.0703 → not passed
- **H9-2** b NOISY vs a NOISY: n=88, b-only 6, a-only 33, p=0.0000 → not passed
- **H9-3** c+ NOISY vs a NOISY: success 23 vs 80; median 27B tokens 796 vs 13418 (ratio 0.06) → not passed

## Secondary (not criteria)

- a CONCAT vs a SHARDED: n=88, first-only 10, second-only 1, p=0.012
- b SHARDED vs a SHARDED: n=88, first-only 9, second-only 12, p=0.664
- cplus SHARDED vs a SHARDED: n=88, first-only 1, second-only 55, p=0.000
- c NOISY vs a NOISY: n=88, first-only 2, second-only 59, p=0.000
- cplus NOISY vs b NOISY: n=88, first-only 7, second-only 37, p=0.000
- cplus NOISY vs c NOISY: n=88, first-only 0, second-only 0, p=1.000
- a SHARDED vs a NOISY: n=88, first-only 3, second-only 6, p=0.508

## Subsets (success count)

| cond | setup | goal-change stories | no change | S set | H set |
|---|---|---|---|---|---|
| concat | a | 39/40 | 47/48 | 47/49 | 39/39 |
| sharded | a | 34/40 | 43/48 | 41/49 | 36/39 |
| sharded | b | 33/40 | 41/48 | 41/49 | 33/39 |
| sharded | c | 6/40 | 17/48 | 18/49 | 5/39 |
| sharded | cplus | 6/40 | 17/48 | 18/49 | 5/39 |
| sharded | call | 37/40 | 46/48 | 48/49 | 35/39 |
| sharded | cfilt | 33/40 | 42/48 | 46/49 | 29/39 |
| sharded | aend | 40/40 | 47/48 | 48/49 | 39/39 |
| sharded | ball | 38/40 | 47/48 | 47/49 | 38/39 |
| sharded | bready | 38/40 | 43/48 | 45/49 | 36/39 |
| sharded | cready | 21/40 | 24/48 | 28/49 | 17/39 |
| sharded | cpready | 33/40 | 42/48 | 42/49 | 33/39 |
| sharded | aturn | 35/40 | 42/48 | 43/49 | 34/39 |
| sharded | cturn | 30/40 | 39/48 | 42/49 | 27/39 |
| sharded | bturn | 38/40 | 45/48 | 47/49 | 36/39 |
| sharded | cturn2 | 2/2 | 9/9 | 11/11 | 0/0 |
| sharded | cturn3 | 35/40 | 43/48 | 46/49 | 32/39 |
| noisy | a | 36/40 | 44/48 | 45/49 | 35/39 |
| noisy | b | 23/40 | 30/48 | 28/49 | 25/39 |
| noisy | c | 6/40 | 17/48 | 18/49 | 5/39 |
| noisy | cplus | 6/40 | 17/48 | 18/49 | 5/39 |
| noisy | call | 37/40 | 46/48 | 48/49 | 35/39 |
| noisy | cfilt | 33/40 | 43/48 | 46/49 | 30/39 |
| noisy | aend | 39/40 | 47/48 | 47/49 | 39/39 |
| noisy | ball | 36/40 | 45/48 | 44/49 | 37/39 |
| noisy | bready | 34/40 | 39/48 | 42/49 | 31/39 |
| noisy | cready | 17/40 | 26/48 | 30/49 | 13/39 |
| noisy | cpready | 28/40 | 34/48 | 37/49 | 25/39 |
| noisy | aturn | 35/40 | 45/48 | 44/49 | 36/39 |
| noisy | cturn | 30/40 | 41/48 | 44/49 | 27/39 |
| noisy | bturn | 34/40 | 46/48 | 46/49 | 34/39 |
| noisy | cturn2 | 30/40 | 44/48 | 45/49 | 29/39 |
| noisy | cturn3 | 33/40 | 44/48 | 46/49 | 31/39 |

## v9b tests (decided after v9, locked before the v9b run)

- **H9b-1** c-all vs a NOISY: c-all-only 8, a-only 5, p=0.5811; median tokens 2818 vs 13418 (ratio 0.21) → PASS
- **H9b-2** c-all vs a-end NOISY: c-all-only 1, a-end-only 4, p=0.3750 → not passed
- H9b-3 (noisy) c-filter vs c-all: success 76 vs 83; median tokens 2422 vs 2818
- H9b-1 (SHARDED, secondary) c-all vs a SHARDED: c-all-only 10, a-only 4, p=0.1796; median tokens 2628 vs 8186 (ratio 0.32) → PASS
- H9b-2 (SHARDED, secondary) c-all vs a-end SHARDED: c-all-only 1, a-end-only 5, p=0.2188 → not passed
- H9b-3 (sharded) c-filter vs c-all: success 75 vs 83; median tokens 1988 vs 2628
- side messages dropped by c-filter: 302/352

## v9b addendum: b-all (asked by the owner during the v9b run, locked before it ran)

- b-all vs b NOISY: b-all-only 28, b-only 0, p=0.0000
- b-all vs a NOISY: b-all-only 8, a-only 7, p=1.0000
- b-all vs call NOISY: b-all-only 4, call-only 6, p=0.7539
- b-all vs b SHARDED: b-all-only 12, b-only 1, p=0.0034
- b-all vs a SHARDED: b-all-only 10, a-only 2, p=0.0386
- b-all vs call SHARDED: b-all-only 4, call-only 2, p=0.6875

## v9c tests (decided after v9b, locked before the v9c run)

- **H9c-1** c-ready vs a NOISY: success 43 vs 80; median tokens 802 vs 13418 → not passed
- **H9c-2** c-ready vs b-ready NOISY: c-only 7, b-only 37, p=0.0000; median tokens 802 vs 5658 → not passed
- cpready noisy: success 62, median tokens 3645
- aend noisy: success 86, median tokens 2698
- bready noisy: never acted 7/88, mean acts 1.80
- cready noisy: never acted 37/88, mean acts 0.75
- cpready noisy: never acted 17/88, mean acts 1.39
- H9c-1 (SHARDED, secondary) c-ready vs a SHARDED: success 45 vs 77; median tokens 767 vs 8186 → not passed
- H9c-2 (SHARDED, secondary) c-ready vs b-ready SHARDED: c-only 3, b-only 39, p=0.0000; median tokens 767 vs 4652 → not passed
- cpready sharded: success 75, median tokens 3349
- aend sharded: success 87, median tokens 2596
- bready sharded: never acted 4/88, mean acts 1.86
- cready sharded: never acted 39/88, mean acts 0.68
- cpready sharded: never acted 8/88, mean acts 1.45

## v9d tests (asked by the owner after v9c, locked before the v9d run)

| cond | setup | success | 27B tokens median | final response s (median) | mean wait per message s (median) | model time total s (median) |
|---|---|---|---|---|---|---|
| noisy | a | 80 | 13418 | 3.8 | 8.4 | 80.2 |
| noisy | aturn | 80 | 12266 | 5.0 | 9.2 | 85.3 |
| noisy | cturn | 71 | 6162 | 0.4 | 4.9 | 43.1 |
| noisy | aend | 86 | 2698 | 14.0 | 0.0 | 14.0 |
| noisy | call | 83 | 2818 | 18.6 | 0.5 | 24.6 |
| sharded | a | 77 | 8186 | 3.9 | 9.3 | 49.6 |
| sharded | aturn | 77 | 8068 | 5.4 | 10.2 | 51.3 |
| sharded | cturn | 69 | 5370 | 0.4 | 7.3 | 38.1 |
| sharded | aend | 87 | 2596 | 13.9 | 0.0 | 13.9 |
| sharded | call | 83 | 2628 | 17.5 | 0.4 | 21.2 |

- **H9d-1** c-turn vs a NOISY: c-only 4, a-only 13, p=0.0490; median tokens 6162 vs 13418; mean wait 4.9s vs 8.4s → not passed
- **H9d-2** c-turn vs a-turn NOISY: c-only 3, a-turn-only 12, p=0.0352 → not passed
- a-turn vs a NOISY (secondary): a-turn-only 3, a-only 3, p=1.0000
- c-turn noisy: 27B skipped on 446 of 778 messages
- H9d-1 (SHARDED, secondary) c-turn vs a SHARDED: c-only 6, a-only 14, p=0.1153; median tokens 5370 vs 8186; mean wait 7.3s vs 9.3s → not passed
- H9d-2 (SHARDED, secondary) c-turn vs a-turn SHARDED: c-only 4, a-turn-only 12, p=0.0768 → not passed
- a-turn vs a SHARDED (secondary): a-turn-only 4, a-only 4, p=1.0000
- c-turn sharded: 27B skipped on 180 of 473 messages

## v9e tests (note focuses the 27B at every turn; asked by the owner after v9d, locked before the run)

| cond | setup | success | 27B tokens median | action-turn tokens median | final response s | mean wait s | tool calls | failed tool calls | off-goal writes | loop events |
|---|---|---|---|---|---|---|---|---|---|---|
| noisy | a | 80/88 | 13418 | 5992 | 3.8 | 8.4 | 290 | 11 | 39 | 83 |
| noisy | aturn | 80/88 | 12266 | 3946 | 5.0 | 9.2 | 212 | 6 | 26 | 7 |
| noisy | bturn | 80/88 | 16264 | 4748 | 5.8 | 9.6 | 212 | 1 | 25 | 7 |
| noisy | cturn2 | 74/88 | 11376 | 3552 | 5.6 | 9.4 | 205 | 5 | 30 | 3 |
| noisy | cturn3 | 77/88 | 11415 | 3726 | 5.4 | 9.2 | 215 | 3 | 33 | 12 |
| sharded | a | 77/88 | 8186 | 5220 | 3.9 | 9.3 | 280 | 11 | 34 | 64 |
| sharded | aturn | 77/88 | 8068 | 3300 | 5.4 | 10.2 | 185 | 1 | 17 | 3 |
| sharded | bturn | 83/88 | 10746 | 4594 | 5.8 | 11.2 | 207 | 2 | 21 | 10 |
| sharded | cturn2 | 11/11 | 7457 | 2534 | 5.4 | 8.5 | 22 | 0 | 0 | 0 |
| sharded | cturn3 | 78/88 | 7412 | 3522 | 5.3 | 10.0 | 200 | 3 | 26 | 5 |

- **H9e-1** c-turn2 vs a NOISY: c-only 3, a-only 9, p=0.1460; median tokens 11376 vs 13418; mean wait 9.4s vs 8.4s → not passed
- **H9e-2** c-turn2 vs b-turn NOISY: c-only 1, b-only 7, p=0.0703; median tokens 11376 vs 16264 → PASS
- b-turn vs a NOISY (secondary): b-only 4, a-only 4, p=1.0000
- c-turn2 vs a-turn NOISY (secondary, same every-turn form without note/scope): c-only 2, a-turn-only 8, p=0.1094
- c-turn2 noisy: prompt scope per message: shop 313, flight 166, all 259
- **H9f-1** c-turn3 vs a NOISY: c-only 3, a-only 6, p=0.5078; median tokens 11415 vs 13418; mean wait 9.2s vs 8.4s → not passed
- **H9f-2** c-turn3 vs b-turn NOISY: c-only 2, b-only 5, p=0.4531; median tokens 11415 vs 16264 → PASS
- c-turn3 vs c-turn2 NOISY (secondary): c3-only 3, c2-only 0, p=0.2500; goal hidden on 53 messages
- **H9e-1** (SHARDED, secondary) c-turn2 vs a SHARDED: c-only 2, a-only 0, p=0.5000; median tokens 7457 vs 8504; mean wait 8.5s vs 9.0s → PASS
- **H9e-2** (SHARDED, secondary) c-turn2 vs b-turn SHARDED: c-only 0, b-only 0, p=1.0000; median tokens 7457 vs 9992 → PASS
- b-turn vs a SHARDED (secondary): b-only 9, a-only 3, p=0.1460
- c-turn2 vs a-turn SHARDED (secondary, same every-turn form without note/scope): c-only 0, a-turn-only 0, p=1.0000
- c-turn2 sharded: prompt scope per message: shop 55, flight 11, all 0
- **H9f-1** (SHARDED, secondary) c-turn3 vs a SHARDED: c-only 7, a-only 6, p=1.0000; median tokens 7412 vs 8186; mean wait 10.0s vs 9.3s → not passed
- **H9f-2** (SHARDED, secondary) c-turn3 vs b-turn SHARDED: c-only 0, b-only 5, p=0.0625; median tokens 7412 vs 10746 → PASS
- c-turn3 vs c-turn2 SHARDED (secondary): c3-only 0, c2-only 0, p=1.0000; goal hidden on 43 messages

## Examples (rule in PREREG_v9)

1. a fails, c+ succeeds: S40
2. both succeed, largest token gap: S27 (a 19298 vs c+ 1708)
3. a succeeds, c+ fails: S02
