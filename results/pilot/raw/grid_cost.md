Aggregate rate with 2 parallel jobs (SAC 2x128): tf1 = 177 env steps/s, tf4 = 652 env steps/s.
Wall hours = runs x N / aggregate rate / 3600. Training only.

| design | runs | tf1 N=2e5 | tf1 N=5e5 | tf4 N=2e5 | tf4 N=5e5 |
|---|---|---|---|---|---|
| A. one policy, no retraining per kappa/d, 5 seeds | 5 | 1.6 | 3.9 | 0.4 | 1.1 |
| A. one policy, no retraining per kappa/d, 10 seeds | 10 | 3.1 | 7.8 | 0.9 | 2.1 |
| B. retrain per kappa x d (3x2), trained unshielded, 5 seeds | 30 | 9.4 | 23.5 | 2.6 | 6.4 |
| B. retrain per kappa x d (3x2), trained unshielded, 10 seeds | 60 | 18.8 | 47.1 | 5.1 | 12.8 |
| C. as B with d at 3 levels (3x3), 5 seeds | 45 | 14.1 | 35.3 | 3.8 | 9.6 |
| C. as B with d at 3 levels (3x3), 10 seeds | 90 | 28.2 | 70.6 | 7.7 | 19.2 |
| D. as B, trained shielded per bound(3) x alpha(2), 5 seeds | 180 | 56.5 | 141.2 | 15.3 | 38.4 |
| D. as B, trained shielded per bound(3) x alpha(2), 10 seeds | 360 | 113.0 | 282.5 | 30.7 | 76.7 |

CE-MPC wall hours on 2 cores for 100 evaluation days per arm (ASSUMED D) = arms x D x s_per_day / 2 / 3600.

| MPC config | mip gap | s/day | 6 arms (kappa x d, one bound, one alpha) | 36 arms (full) |
|---|---|---|---|---|
| 15 min, 24 h | 0.01 | 186 | 15.5 | 93.0 |
| 15 min, 24 h | 0.001 | 340 | 28.3 | 170.0 |
| 30 min, 24 h | 0.001 | 75 | 6.2 | 37.5 |
| 5 min, 6 h | 0.01 | 880 | 73.3 | 440.0 |
| 5 min, 24 h (20 s limit) | 0.001 | 5764 | 480.3 | 2882.0 |
