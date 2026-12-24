# G1 Charter ruling: Does the reserve certificate pay for itself on real mini-grid data? (protocol freeze)
Charter steward (S5), 2026-12-24. This ruling advises the author. Only the author approves G1.
Packet reviewed: `.lab/gates/G1_packet.md` at HEAD 9041a1d. Protocol reviewed: `PROTOCOL.md` at 59060ed. `git diff 59060ed HEAD` touches only
`.lab/BUDGET.md` and `.lab/gates/G1_packet.md`, so the protocol at HEAD is the protocol at 59060ed.

Files read: `.lab/gates/G1_packet.md`, `PROTOCOL.md` (all 637 lines), `analysis/POWER.md` (§§0-3, 2.5, Appendix, sign-off lines),
`analysis/power.py` (held-out counting, lines 130-200), `.lab/gates/G0_charter.md`, `.lab/GATE_LOG.md`, `.lab/gates.json`, `.lab/ALERTS.md`,
`.lab/QUESTION.md`, `.lab/gates/G0_novelty.md` (lines 104-120), `.lab/TASKS.md`, `.lab/BUDGET.md`, `.lab/OWNERS.md`, `.lab/STATE.md`,
`theory/P1_P2_sketch.md` §§6-7 (headings and verdicts), `theory/REVIEW_P1P2.md` (all three passes and the protocol text check),
`results/pilot/feasibility.md`, `results/pilot/fuel_variance.md` (§§1, 2, 4, 6b), `results/pilot/data_prep.md` (§§1, 5-7),
`results/datacheck/DATACHECK.md`, `theory/hussain_compare.md`, `lit/sources.csv` (rows renewvia2026licence, zhou2026finite,
hussain2018proactive, costilla2026adaptive), `.lab/gates/venue.md` (header), `experiments/data_prep.py`, `experiments/data_check.py`,
`experiments/pilot/fuel_variance.py` (held-out guards).

Commands run (MEASURED): `python3 -I .../tools/labcheck.py .` gives "0 error(s), 0 warning(s)", budget "15/35 instances", timeline "ok".
`git branch -r --contains 59060ed` gives `origin/main`. `git log -- heldout` lists only 3e39995 (README). `ls heldout` lists only `README.md`.
`grep` for parquet readers without a `HELDOUT` guard finds only `experiments/data_check.py`.
`gh api .../events` returned no push events, so the push *time* is UNVERIFIED. 19:40:46Z is the commit time, not a push time.

## 1. Verbatim check (Python exact string comparison, today)
| Text | Copy | Source | Result |
|---|---|---|---|
| Approved question (1,330 characters) | packet line 28; PROTOCOL line 27 | `.lab/QUESTION.md` line 25; `G0_novelty.md` line 120 | **identical** in both copies. PASS |
| Refutation clauses | PROTOCOL line 113 ("Verbatim: ...") | the "it is refuted if ..." tail of `QUESTION.md` line 25 | **identical**. PASS |
| G0 approval note | PROTOCOL line 29 | `.lab/GATE_LOG.md` line 2 | **identical**. PASS |
| G0 conditions 2, 7, 8, 10, 11, 13 | PROTOCOL lines 13, 371, 547, 548, 550, 555 | `G0_charter.md` lines 74-85 | **identical**. PASS |
| Open alerts (18 lines) | packet lines 7-24 | `.lab/ALERTS.md` | **identical**, same order. PASS |
| POWER decision table | PROTOCOL lines 400-406 | `analysis/POWER.md` §5 | wording matches (labelled "verbatim ... with M as the margin m"). PASS |

No clause has been dropped and no number has changed. The margin m is still a marked placeholder (PROTOCOL lines 89 and 115). That is correct before the decision, and it must be filled before the freeze commit (condition G1-1).

## 2. G0 conditions 1-14
| # | Subject | Status | Evidence |
|---|---|---|---|
| 1 | Real-data go/no-go; licence and no DUA quoted | **MET, with two caveats** | Six items were run on the downloaded file (`DATACHECK.md` lines 7-14, SHA-256 recorded). The licence quote "Creative Commons Attribution Share Alike 4.0 International" is in `lit/sources.csv` row renewvia2026licence (commit df2a81d). Caveat (a): the quote came from a stored copy of the record page "retrieved 2026-12-19", not a live read, and "no DUA" rests on absence on the page. Caveat (b): the thresholds were not "fixed in PROTOCOL first", because the check ran in P0 before PROTOCOL existed. The reconstruction floor (V7) was then set with the pilot values in view. Both points are disclosed (PROTOCOL lines 183, 456-459). PROTOCOL line 17 is **stale**: it still says the licence is "not yet re-read ... with a quote" (fix D2) |
| 2 | Numbers in PROTOCOL | **MET except m** | Avoidable-shortfall definition (lines 65-68). Three-way CP rule (lines 371-376). n sized for support and refutation (lines 327-332). Dependence handling (lines 383-390). Q2 test (lines 391-395). α levels (line 208). m is a placeholder (lines 89, 115) until decision 3 |
| 3 | Refutation completed ((a) "only where", (b) "both") | **MET** | Both edits are in the approved question (`QUESTION.md` line 25). Each is operationalised in PROTOCOL lines 123-125 |
| 4 | Theory before G1 | **MET** | `REVIEW_P1P2.md` second-pass final line and third pass. "Proved (in the simulation model, under the stated assumptions)": P1(i), P1(ii), P2(a), P2(b) under the intersection rule, P2-T. Closed form kept. These results are about `theory/check_p1p2.py`; the `experiments/` shield is checked by V6(d) |
| 5 | Hussain, Costilla C-c, Zhou | **MET (C-c confirmed today by me)** | Hussain opened, no trigger (`theory/hussain_compare.md` lines 3, 55-58). zhou2026finite is in `lit/sources.csv` row 46 and `paper/refs.bib` line 406. **Costilla C-c had no re-verification record in the repo** (TASKS T8 says "done", but no file holds the re-opened quote). I opened arXiv:2610.16075v1 today via alphaXiv `answer_pdf_queries` (pages 1-4 and 9-11 returned). It contains, verbatim: "The method controls the selected reliability metrics, not production cost or security sufficiency." Record it (fix D6) |
| 6 | Compute pilot; grid fits | **MET, one caveat** | `results/pilot/sac_timing.md`. Budget 33.3 h accepted by the Director (PROTOCOL lines 527-529). Caveat: SAC rates come from the synthetic environment, so real-environment timing is UNVERIFIED (`feasibility.md` row 11). V20 re-projects before any scored run |
| 7 | Data and privacy | **MET** | Verbatim in PROTOCOL line 547. The file has no customer columns (`DATACHECK.md` line 9). The name map is `data/raw/site_codes_PRIVATE.json`, which `.gitignore` line 1 ignores. Held-out defined by date (PROTOCOL lines 171-175) |
| 8 | Licences (BY-SA exception) | **MET for G1**; the G3/G4 parts are pending | Verbatim in PROTOCOL line 548. The Hussain PDF is not committed (line 549). The BY-SA figure check is due before G3 |
| 9 | Overlap with the letter | **CARRIED to G3** | No paper text exists yet. PROTOCOL line 512 keeps "R* is not a new formula" |
| 10 | Claim wording | **MET in plan** | PROTOCOL lines 554-555 (verbatim) and the forbidden list, lines 574-576 |
| 11 | Frugal fit | **MET** | The only forecaster is telemetry-only (PROTOCOL lines 275-282, 550-551) |
| 12 | Authorship and AI use | **MET so far; continues** | GATE_LOG records the author's G0 words verbatim. The seven G1 decisions must be recorded the same way (condition G1-9) |
| 13 | G1 only after 1-6 are met | **MET** | Conditions 1-6 are met as above (1 and 6 with caveats that are disclosed, not open) |
| 14 | Venue re-screen | **MET** | `venue.md` line 7: "at most 10 pages ... replaces the earlier '10-14 pages likely'". TASKS T9 is done |

## 3. G1 checklist
| Item | Verdict | Evidence / fix |
|---|---|---|
| Nine sections present | PASS | PROTOCOL headings §1-§9 at lines 24, 56, 138, 196, 366, 433, 492, 515, 553, plus an append-only Deviations section (line 636) |
| Committed and pushed before any scored result | PASS (draft); the freeze commit is still to come | 59060ed is on `origin/main`. `results/` holds only `README.md`, `datacheck/` and `pilot/`, and every pilot file is labelled PILOT. Labcheck timeline "ok". 59060ed is **not** the freeze: it still says "Status: DRAFT" (line 3), has two m placeholders (lines 89, 115) and three "[PENDING AUTHOR DECISION]" markers (lines 163, 202). The freeze is the post-decision commit. The packet should not call 19:40:46Z a "push time" (fix D3) |
| Held-out defined, absent, untouched | PASS | Defined by date: every timestamp ≥ 2024-09-01 00:00 local after the clock fix (PROTOCOL lines 171-175). The filter is applied at the parquet read and asserted three times (`data_prep.py` lines 22, 53-54, 83, 284; `fuel_variance.py` line 72). `heldout/` has held only `README.md` since 3e39995. Post-G0 reads: **I found none.** `site_summary.csv` and `data_check.py` are unchanged since 65c3689, the commit approved at G0 (d70d975 added only disclosure text to `DATACHECK.md`). `power.py` counts held-out *calendar dates* from the P0 first/last dates and reads no held-out value (`POWER.md` lines 26-27). The P0 pre-rule read (counts, zero shares, maxima) is disclosed in PROTOCOL line 182. Residual risk: `experiments/data_check.py` is the one reader with no held-out guard (condition G1-4) |
| Thresholds and tests fixed | PASS once m is filled | Q1-Q3 rules (lines 107-109, 121-125, 371-406). Holm over 8 tests (Q2) and Bonferroni over 4 cells (Q3). Bootstrap fully specified (block 7, B 10,000, seed). φ̂_dev rule (line 373). The 3-cell fallback for the corrections is fixed (lines 135-136) |
| Discriminating design sampled | PASS | §4.2 lists seven contrasts, each mapped to cells in §4.1 (line 234). κ ≥ 1 cells test the "only where" part. W = 3d tests a window artefact. Stress policies test soundness independent of the inner policy |
| A stranger could run it | PASS with one gap | Seeds, hyperparameters, splits, sizing, κ_low rule, c ladder and the fitted-quantity list are all fixed (§§3, 4.4). Gap: most scored code (GB forecaster, causal series, CC, real-data SAC wrapper) does not exist yet, but line 146 says "The scored code is the commit frozen at G1 ... plus later dated deviations only". That is unworkable as written (fix D4, condition G1-3) |
| Goalposts cannot move without a dated deviation | PASS with fixes | Rules for no optional stopping, no thinning and no re-run (lines 357-358, 542). Crash and counterexample rules (lines 418-424). Two soft spots: the compute cut trigger "about 33 h" is not a number (lines 529, 537), and nothing says what happens when the scored run overruns (fix D5) |
| Validation checks with numeric tolerances | PASS | V1-V21, every one with a tolerance or an exact count (lines 436-488). V7 is a floor, not a gate, and failing sites are kept and flagged, so no swap is possible |
| Exclusion and crash rules | PASS | §5.6: input-data rules only, never by outcome. Crash, reserve-seed and "insufficient" rules are given |
| Hardware sign-off | N/A | Simulation only (line 545) |
| Privacy and licence | PASS | See G0 conditions 7 and 8 |
| Compute and cut order | PASS with fix D5 | 33.3 h (±50%) accepted. Cut order (1) W = 3d, (2) seeds 10 → 5, (3) α 2 → 1, (4) bound types 3 → 2. Never cut: confirmatory held-out site-days and κ levels |

## 4. Familywise false-refutation bound (0.3664 over 8 Q1 cells)
- **Acceptable, provided the disclosure is accurate.** The 95% level per cell is fixed by the approved wording. Raising refutation risk works *against* the author's claim, so it cannot be used to p-hack. The union bound 8 × 0.0458 holds under any correlation *between* cells.
- **Inaccuracy:** the per-cell 0.0458 is an exact binomial under **independent days** (`POWER.md` Appendix: "exact binomial (independent days)").
  - Refutation uses the *raw* CP bound, and PROTOCOL assumes positive serial dependence (DEFF 2.15). Under that dependence the per-cell false-refutation rate exceeds 0.0458, so "≤ 0.3664" (PROTOCOL line 121) and "at most 0.37" (packet line 66) are not bounds under the protocol's own dependence model.
  - PROTOCOL line 372 concedes "dependence only makes refutation easier".
  - Fix D1: label the figure as an independence figure. Add the per-cell rate at p = α from the existing Markov Monte Carlo (φ = 0.371), and the union bound built from it.
- **Fair presentation:** Q1 is "supported" only if all 8 cells are supported. Each cell has P(support | α/2) = 0.652 (α 0.10; `POWER.md` §2.4), so even a certificate running at half its target is likely to come out "inconclusive" overall. The packet does not say this (fix D1).

## 5. Fairness of the seven decisions, and the post-pilot choices C1-C3
1. **Window W.** The recommended W = d + 1 is **more generous** to the comparator than a literal reading. On a 5-min plant, 9 minutes rounds to W = 2 steps, which is shorter than the d = 3 start delay and would make the comparator a strawman. The packet omits this literal option and the reason for rejecting it (fix D1). Anti-strawman measures already in place: W = 3d sensitivity, c tuned per cell on calibration days, the same avoidable-shortfall meter, and a forecast-free full-window reference. The question text stays "9-minute" (verbatim), so the approval note must carry the operational reading (G1-2).
2. **α 0.10 confirmatory.** This was chosen from power alone, before any scored data. That is legitimate. It does loosen G0's conventional target (`G0_novelty.md` line 64), and the paper must say so. The α 0.05 pool test is labelled "secondary" (line 107) and "confirmatory-grade" (line 208); its standing in a refutation must be explicit (G1-6).
3. **m = 5% vs 4%.** The packet does not say which way the margin cuts. A larger m makes κ < 1 support easier and κ < 1 refutation harder (both favour the lab's hypothesis), and makes the κ ≥ 1 "only where" refutation easier. 5% was chosen from power (M_min ≤ 4.06% at cv_c 0.02). The packet's "power 0.94-0.99" also drops the cv_c ≈ 0.08 case, where power is 0.329-0.349 (`PROTOCOL` line 349) (fix D1).
4. **Observed counts.** This is the lenient direction for refutation, so it is a stricter test of the hypothesis. Presented fairly.
5-7. **C1-C3 are the hostile reviewer's best target.**
   - The 2 h battery (C2) was chosen *after* seeing that the never-on rollout arm had 4/846 avoidable-shortfall days with 4 h and 294/846 with 2 h (`fuel_variance.md` lines 151, 191). In plain words: "the battery was shrunk until the comparator failed."
   - Mitigations: calibration days only; the question asks exactly where the window cannot see the deficit; the κ ≥ 1 cells and W = 3d can still refute.
   - The disclosure (PROTOCOL lines 184-190) is adequate for G1. Two facts are missing from the packet: under the recommended sizing at κ 0.4, **load-following itself has avoidable shortfalls on 328-330/846 calibration days** (`fuel_variance.md` lines 190, 195). So the Q2 baseline is cheap partly because it sheds load, and Q2 is harder for the certificate, not easier.
   - The κ_low rule itself reads no controller outcome (only net-load run lengths), but its ladder was extended after the pilot. That is disclosed.
   - Conditions G1-7 and G1-8 cover all of this.

## 6. p-hacking and strawman screen
- *Tuned comparator?* No.
  - c is tuned per (κ, d, W, α) to meet α on calibration days, and the cheapest qualifying c is used.
  - N_max is kept at the maximum, which is conservative for the rollout shield.
  - The c ladder was extended **down** to 0.1, which makes the comparator cheaper.
  - Residual asymmetries, both disclosed: c is tuned on the last 31 calibration days with in-sample SAC, while the certificate uses out-of-fold scores (lines 304, 496).
- *Flexible analysis?* Every test, correction and resampling scheme is fixed. Leave-one-site-out flips are flagged. Y is a union over 20 runs, which is conservative for support.
- *Choices made after seeing outcomes?* Yes: C1-C3 and the site thresholds, on development data. Disclosed; see §5.
- *Unfixed code?* Yes, so far. Condition G1-3 closes it.

## 7. Director fixes before the freeze commit (packet and protocol text; no change of design)
- **D1 (packet).**
  - Fill line 5 with this verdict and the condition numbers.
  - Qualify "at most 0.37" (line 66) as computed under independent days, and give the dependence figure (§4).
  - Add the Q1-overall support caveat (§4).
  - Decision 1: add the literal W = 2 alternative and why it is rejected.
  - Decision 3: state which direction m cuts.
  - Q3: add the cv_c ≈ 0.08 power of 0.33.
  - Decisions 5-7: add LF's 328-330/846 avoidable-shortfall days at κ 0.4 under the recommended sizing.
  - Line 29: say "637 lines".
- **D2 (protocol lines 17-18).** Update the stale status rows: the licence is quoted (`sources.csv` renewvia2026licence), and the fuel-variance re-estimate is done (the statistician's note 1).
- **D3 (packet line 2).** Call 19:40:46Z the commit time. Record the push time of the freeze commit from `git push` output or GitHub.
- **D4 (protocol line 146).** Replace it with: "Scored code = the commit at which V1-V21 pass, recorded with its hash and `results/validation.json` as a dated entry under Deviations before the first scored run; it implements this protocol, and any later change is a dated deviation."
- **D5 (protocol lines 529, 537).** Replace "about 33 h" with a number. Add: "Once a scored run has started, no arm, seed, cell or site-day is cut; an overrun slips the schedule."
- **D6 (literature-scout, at the next touch of `lit/`).** Record the Costilla C-c quote, re-opened 2026-12-24 via alphaXiv (pages 1-4 and 9-11 returned).
- **D7 (statistician, before the freeze).** Add the Markov Monte Carlo per-cell false-refutation rate at p = α, φ = 0.371, n = 287 and 561 (feeds D1 and PROTOCOL line 121). This is a disclosure number, not a rule change.

## 8. Conditions for the author's approval note (numbered, checkable later)
1. **Freeze diff.** The freeze commit differs from 59060ed only by:
   - the seven recorded decisions (m filled at lines 89 and 115; the PENDING markers removed with the chosen text kept; the rejected alternatives marked "rejected at G1"; status no longer DRAFT);
   - fixes D2, D4, D5 and D7.

   The Director posts `git diff --stat 59060ed <freeze>` in GATE_LOG. No scored run before that commit is pushed.
2. **Window wording.** "9-minute" in the approved question is read as "Nekoei-style rollout window of W = d + 1 steps on the 5-min plant (W = 3d sensitivity)". The paper never calls the comparator "9-minute".
3. **Code freeze.** Before the first scored run, the V1-V21 results and the code commit hash are recorded as a dated Deviations entry (D4). V20 re-projects the budget first; any cut follows the pre-set order and is dated.
4. **Held-out guard.** Before any further run, `experiments/data_check.py` gets the same HELDOUT filter as `data_prep.py`, or it is moved out of the runnable tree and marked P0-only. No file under `heldout/` and no row ≥ 2024-09-01 is read until G2.
5. **Familywise disclosure.** The paper reports the Q1 false-refutation rate per cell and across the 8 cells, both under independence and under the protocol's dependence model (D7). It also reports P(overall support) at α/2.
6. **No hidden refutation.** A refutation at any tested α, pool or bound type is reported as a refutation at that α. Only the confirmatory label differs. A clause-2 case in any certified arm refutes.
7. **C1-C3 in the paper.**
   - The method section states that the sizing basis, the 2 h battery and the κ_low ladder were chosen after a calibration-day pilot, with the pilot counts (4/846 vs 294/846).
   - Q3 at κ_low is reported as conditional on this sizing.
   - Either an exploratory Q3 run at 4 h on κ_low (only if V20 leaves headroom under the D5 cap) or a named limitation.
8. **Baseline honesty.** Every Q2 table reports unserved energy and avoidable-shortfall days for LF and CC beside their fuel.
9. **Authorship record.** The author's decisions 1-7 and P1-P5 are recorded verbatim in GATE_LOG. Each choice the author makes against a recommendation is noted as his.
10. **Licence re-read.** Before G4, the author confirms the Zenodo licence and the absence of a DUA in his own browser, and dates it in `lit/sources.csv` (the stored copy is from 2026-12-19).

## VERDICT: APPROVE-FOR-HUMAN with conditions
No Charter item is broken.
- **Charter 3 (pre-registration):** the protocol is complete and pushed before any scored result. The held-out set is defined by date and, as far as the repository shows, untouched since G0. The P0 pre-rule read is disclosed.
- **Charter 4 (checkable numbers):** every planning number traces to a script.
- **Charter 9 (limitations and negatives):** the negative outcomes are pre-written.

The protocol is not frozen yet. Fixes D1-D7 belong in or before the freeze commit, and conditions 1-10 go in the approval note. The two points that matter most are fixed scored code (D4/G1-3) and an honest description of the post-pilot sizing (G1-7).
