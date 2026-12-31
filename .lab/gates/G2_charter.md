# G2 charter verdict: open the held-out set once?
Charter Steward (S5), CANLABS Research OS. Date: 2026-12-31 (UTC). Repository at commit 43b68b8 (packet committed; working tree clean).
Read: CLAUDE.md, `.lab/STATE.md`, `.lab/ALERTS.md`, `.lab/OWNERS.md`, `.lab/QUESTION.md`, `.lab/GATE_LOG.md`, `.lab/gates.json`,
`.lab/BUDGET.md`, `.lab/DEVIATIONS.md`, `.lab/TASKS.md`, `G0_charter.md` §7, `G1_charter.md` §8, `PROTOCOL.md` §§2.2-2.4, 5, 8, 9,
"Decisions recorded at G1", Deviations, `G2_packet.md`, `analysis/RESULTS.md`, `audit/P4_reproducibility.md`, and the analysis tables
and run records named below. I did not read `heldout/` or any held-out row. This is not a scientific review (that is S3*).

## Summary
The evidence is clean and the gate can go to the author, but the packet must be corrected first. It misstates two facts it takes
from the results and the audit (M1, M2). Neither changes a pre-registered decision, but M1 changes how the cost result reads, and
the author should decide on the right text. No Charter item is broken and no RED is warranted. D1 and D2 are allowed after G1 as
dated deviations only under the conditions below. D3 is consistent with the no-cut rule. A likely pre-registered negative result is
no reason to stop: Charter item 9 says negative results are published.

---

## Q1. Is the packet faithful to RESULTS.md and the audit?
I checked every number and decision in the packet against its source.

**Matches (PASS):**
| Packet (line) | Source | Status |
|---|---|---|
| SAC k/n 4/262 (κ 1.2, 1.0, 0.8), 0/262 (κ 0.4); eff-n UB 0.049 / 0.024 (:12) | RESULTS.md:32-38 (0.0491, 0.0243) | match |
| MPC inconclusive by design, UB 0.1037 at k = 0 (:12) | RESULTS.md:33,49 | match |
| covered-day shortfalls 0 of 104,240 (:12) | RESULTS.md:45 | match |
| pool α 0.05 supported at all κ (:12) | RESULTS.md:40-43 | match |
| certified SAC +9.2 to +15.2, MPC +10.2 to +19.7 L/site-day, 235-289% of LF (:13) | RESULTS.md:82-89 (9.171-15.207; 10.212-19.664; 234.7-288.5%) | match (rounded) |
| Q3 decisions; κ 0.4 0 vs 753; +5.8 to +8.8 L; m 0.20-0.31 L (:14) | RESULTS.md:122-125 (5.756-8.828; m 0.195-0.313) | match |
| clause statuses 1-4 and "only where" (:16) | RESULTS.md:139-143 | match |
| 3,232 manifests at 694be8ff; commits hash to it; artefacts bit-identical (:21) | audit :29-48 | match |
| G1 → freeze → first scored run (:22) | audit :54-64 | match |
| held-out closed; latest record 2024-08-30 12:00 (:23) | audit :67-82 | match |
| analysis re-run byte-identical; recomputation matches (:25) | audit :101-140 | match |
| MAJOR `make all` issue, no number affected (:27) | audit Issue 1 | match |
| D1 quote "that loader is P4b work and is not implemented before G2" (:31) | `experiments/run.py:267-268` | verbatim |
| D2 day-totals-only records (:32) | `experiments/mgs/sim.py:154-161` (`rec.update(...)` holds day totals) | match |
| 1,520 vs 448 MPC site-days (:33) | PROTOCOL.md §8 table, CE-MPC row | match |
| 7 alert lines (:36-42) | `.lab/ALERTS.md` | verbatim (checked line by line with `grep -xF`) |

**Mismatches:**
- **M1 (material to the reading; packet line 13).** "unshielded SAC and MPC are below LF, so the classifier says 'certificate costly'".
  The source says otherwise for SAC. RESULTS.md:91-94 gives "certificate costly (SAC, MPC)" only at κ 1.2; at κ 1.0, 0.8 and 0.4 it
  gives "certificate costly (MPC)". In `analysis/tables/q2_eval_classifier.csv`, unshielded SAC Δ^LF is −0.16 L at κ 1.0
  (CI upper bound +0.004, so not below LF), **+0.24 L at κ 0.8 and +1.66 L at κ 0.4 (both CIs entirely above 0)**. So unshielded
  SAC burns *more* fuel than LF at κ 0.8 and κ 0.4. The cost story is "the certificate is costly" for MPC at every κ. For SAC it
  holds only at κ 1.2: below that, SAC itself does not beat LF. Fix: state the classifier per κ and class, as RESULTS.md:91-94 does.
- **M2 (packet line 24).** "13 interrupted cells re-ran whole". The audit says the opposite (audit :99-103): "The unit of restart is
  the arm" and "Different arms of one cell come from different invocations of the same frozen code"; six arms were re-simulated
  bit-identical to show this is harmless. Fix: "13 interrupted cells were resumed arm by arm (atomic arm files); six re-simulated
  arms are bit-identical."
- **M3 (packet line 18, citation).** "pilot 2.4-9.5× LF, `results/pilot/feasibility.md:55`". The figure is at `feasibility.md:33`
  ("i.e. 2.4-9.5× LF's fuel"), not :55. Fix the line reference.
- **M4 (packet line 18, unscripted number).** "273 of 288 steps on an S06 day" has no source in `analysis/`. I checked the raw
  records: 273 is the most common `forced` value on S06 SAC certified ACI 0.10 run-days (4,720 of 7,040; my own count from
  `results/raw/E_evaluation_S06_*/SAC*__cert_aci_0.10.json`). The claim is true, but it must come from an analysis script, not a
  hand count, before it appears in the paper (Charter item 4). In the packet, cite the field and arm set.
- **M5 (omission; packet line 27).** "MINOR items are listed in the audit" hides one item that falls due *before the held-out
  stage*: audit Issue 2, "Before the held-out stage, add artefact and model sha256 to manifests". This is a code change (provenance
  code is inside the hashed `experiments/**/*.py`), so it belongs with D1 as a dated deviation (condition 4).

The packet does not copy the refutation criteria verbatim. It points to RESULTS.md:137, which matches PROTOCOL.md:114 character for
character. I accept the pointer, because the packet's clause table is labelled as a status and is not a restatement.

## Q2. Are the G1 charter conditions honoured? What is still owed before the held-out set opens?
| G1 condition | Status | Evidence |
|---|---|---|
| 1 Freeze diff | MET | GATE_LOG G1 entry posts `git diff --stat 59060ed 8a4c5c1` |
| 2 Window wording | MET so far | RESULTS/EXPLORATORY/packet never say "9-minute" (grep); owed in the paper |
| 3 Code freeze entry | MET | PROTOCOL Deviations "2026-12-25 CODE FREEZE", sha 694be8ff…, V20 28.98 h ≤ 36.6 h |
| 4 Held-out guard | MET | audit :73-74 (`data_check.py` filtered since dab2870); `heldout/` holds only README.md (one commit, 3e39995) |
| 5 Familywise disclosure | OWED at G3 | numbers in PROTOCOL 2.3; the paper must carry them |
| 6 No hidden refutation | MET at evaluation | `q1_eval.csv`: 32 rows, decisions only {supported, inconclusive}; clause-2 count 0 |
| 7 C1-C3 in paper | OWED at G3 | the 4 h κ_low run had no headroom (eval runs overran, AMBER 2026-12-26), so it must be a **named limitation** |
| 8 Baseline honesty | OWED at G3 | `q2_eval.csv` has no unserved-energy or AS-day columns for LF and CC. They exist elsewhere (`q4_eval_arms.csv`, `mean_U_minus_U_Frun_kWh`) but must sit beside LF/CC fuel in every Q2 table |
| 9 Authorship record | MET | GATE_LOG G0, G1 verbatim; DV1-DV4 and V9 choices verbatim in PROTOCOL Deviations |
| 10 Licence re-read | OWED before G4 | — |

**Still owed before the held-out set opens:** D1 (the loader), and D2 if option A is chosen. Then the audit Issue 2 hashes, the
freeze-scope note and the bookkeeping items in conditions 4-6 below. Housekeeping, not blocking: `.lab/DEVIATIONS.md` is empty
although PROTOCOL has DV1-DV4 and the code-freeze entry, and `.lab/STATE.md` / `.lab/TASKS.md` are stale (T11, T12 "running").
Owner: project-coordinator.

## Q3. Integrity: has a rule been broken? Is a RED warranted?
- **Held-out closure: PASS.** Reads filter at the parquet read (`data_prep.py:53`, asserts); the cache ends 2024-08-31 23:55; there
  are 0 records outside the evaluation window (audit Check 3). `git log -- heldout/` shows only the scaffold commit.
- **Results after protocol: PASS.** 8a4c5c1 (G1) < daaf815 (freeze) < first scored manifest 2026-12-25T13:42:30 (audit Check 2).
- **PROTOCOL append-only: PASS.** `git diff 8a4c5c1 HEAD -- PROTOCOL.md` has no removed lines. Additions are dated Deviations only.
- **gates.json: PASS.** Last changed at 3317bfa (the G1 approval); G2 "open".
- **No cuts: PASS.** 192/192 cells; every 4.1 arm on the full day list (audit Check 4). The overrun slipped the schedule (AMBER
  2026-12-26). The fitted-artefact cache predates the code commit but postdates G1, and it rebuilds bit-identically (audit Issue 2).
  That is disclosed and harmless.
- **Verbatim decision-critical text: PASS** in RESULTS.md (5.1-5.4 rules and refutation text copied with line references). The
  packet faults are factual copies (M1, M2), not dropped clauses or changed thresholds.
- **RED? No.** There is no fabrication, leakage, irreproducible headline or result before the protocol. `make all` fails as wired
  (MAJOR), but the headline numbers do reproduce via `make analysis`. PROTOCOL §8's RED trigger ("a headline number does not
  reproduce from `make all`") is literally met only because of the wiring. I rule it AMBER (already raised), on condition that the
  Makefile is fixed before G3 (condition 9).

## Q4. Decision items D1-D3
**D1 (held-out loader after freeze): consistent with the protocol and permitted as a dated deviation.** PROTOCOL pre-registers the
operation. C6 (PROTOCOL.md:439) says "The held-out truth is built after G2 by the same pipeline with the held-out filter lifted
(separate unlock flag)", and the freeze entry says "Any later change is a dated deviation". What is new is the code, not the method.
One correction to the proposal: the freeze hash covers *every* `experiments/**/*.py` (audit :22-25), so adding the loader **will
change** 694be8ff. "The frozen files are unchanged" has to be checked per file, not by the old hash. Conditions 2-4.

**D2 (clause-2 trace): option A is consistent with the protocol; option B leaves a pre-registered requirement unmet.** PROTOCOL
5.1 already requires every case to be "listed (site, day, arm, step, trace saved)". Option A implements a requirement that the
frozen code fails, and changes no decision. Option B is itself a deviation from 5.1 and must be dated as one, not only stated as a
limitation. A third route needs no change to scored code: if a case occurs, re-simulate that arm-day with a tracing harness outside
the hashed tree. This is valid for SAC, LF, CC and stress arms (bit-reproducible, audit Check 4), but not for MPC arms, whose
wall-time solver limit makes them non-reproducible (audit Issue 4). Because clause 2 covers MPC|cert, I advise A. The choice is the
author's. Conditions 3 and 5.

**D3 (compute): consistent.** PROTOCOL §8: "Once a scored run has started, no arm, seed, cell or site-day is cut; an overrun slips
the schedule." The 1.5-3 day estimate is labelled ASSUMED. I did not verify it, and it is far above the §8 projection (6.5 h for all
MPC). That needs no decision: it is a schedule fact. The risk is procedural. A held-out stage interrupted by restarts must still be
**one** opening. Condition 6.

**Is any item forbidden after G1?** No, if every condition below is met. Each of the following *would* be forbidden: changing the
certificate, the forecaster, σ, c, κ_low or any fitted artefact; retraining; refitting; adding seeds or days; or changing any
analysis rule (PROTOCOL 5.7: "no retraining, no refit"; §8: "never add seeds or days after seeing results").

## Q5. Any reason not to proceed? Any pressure to change the method?
- **Proceeding is required, not merely allowed.** Charter item 3 says the held-out set is opened once after G2. Charter item 9
  says negative results are published. PROTOCOL 5.7 makes the held-out decision the confirmatory one. Skipping it would leave Q1 MPC
  untested (it is inconclusive by design at n = 56) and leave the paper without a confirmatory result. Stopping because the cost
  outcome looks negative would be stopping for results, which §8 forbids in spirit ("never stop early for good results"). The
  same holds for bad ones.
- **Pressure in the packet: none toward changing the method.** Packet line 18 says plainly "The protocol forbids changing the
  certificate now". That line should stand as written. Watch for **latent** pressure:
  - The κ_low 4 h battery run (G1 condition 7) is now tempting because it might rescue Q3. No headroom exists, so it is a named limitation. If it is ever run, it is labelled exploratory, after the held-out stage, and decides nothing.
  - "Certificate costly" tempts a retune of the bound or the levels before the held-out run. That is forbidden (5.7). A cheaper certificate is future work.
  - M1 shows SAC itself does not beat LF at κ 0.8 and 0.4. That must not lead to retraining SAC or swapping policies before the held-out run.
  - D2 option A must stay record-only. Any logging change that touches a decision path is a method change.

---

## Conditions for the author's approval note (numbered, checkable later)
1. **Packet corrected before the decision.** The Director fixes M1-M5 in `G2_packet.md`. The author decides on the corrected text.
   No re-review is needed: the Director posts the diff, and I check that it is limited to lines 13, 18, 24 and 27.
2. **D1 scope.** The held-out loader changes only the held-out branch of `stage_days` (`experiments/run.py:266-268`), the unlock
   flag and the held-out read filter (C6). `git diff d7f7f62 <new> -- experiments/` lists every changed file. Every other file is
   byte-identical to d7f7f62, and the auditor checks that per file.
3. **Equivalence before unlock.** The new code is run on the **evaluation** dates (no held-out row) for the arms the auditor picks.
   It must reproduce the stored arm files bit-identically (non-MPC; `ctl_time_s` and any new trace fields excluded). This covers D1
   and, if chosen, D2-A.
4. **One dated deviation, before any held-out row is read.** One PROTOCOL Deviations entry records D1, the D2 choice, audit Issue 2
   (artefact, model and data-cache sha256 in every held-out manifest), the hash method (`validate.py:35-41`), the new code hash and
   the reason. The D4 guard (`run.py:53-71`) is pointed at the new hash by that entry. `make validate` is **not** re-run, because it
   overwrites `results/validation.json` (audit Issue 1).
5. **D2.** If A: record-only. The trace is buffered per day and written only for covered days with A_δ > τ_A, with the overhead
   measured on the equivalence run. If B: dated as a deviation from 5.1, and any MPC case is stated as untraceable. A case found
   either way refutes clause 2 as frozen (5.6 "Counterexample versus bug").
6. **Opened once.** The held-out stage is one launch of the frozen plan. Restarts resume arm by arm and are logged in
   `results/RUNLOG.md` (audit Issue 5). No held-out output is read, summarised or analysed until every cell has DONE. Then
   `analysis/analyse.py` runs once with the 5.1-5.4 rules unchanged. The ACI state starts from the recorded α_{d1}
   (`tables/aci_eval.csv`). No retraining, refit, extra seed or extra day. Any disagreement between stages is stated (5.7).
7. **No method change.** Nothing listed under Q4 "would be forbidden" happens before the held-out run. Any idea of that kind is
   written down as future work.
8. **Reporting the likely negative result.** If clause 3 is met on the held-out stage, the abstract and conclusion say that the
   approved question is refuted on cost, with the Q2 claim template "Neither certified dispatcher burned less fuel than
   load-following at κ = [κ]". The SAC classifier is reported per κ (M1). Q1 and Q3 are reported with their own decisions, never
   used to soften Q2. The 273/288 figure enters only from a script (M4).
9. **Before G3.** Fix `make all` (audit Issue 1). Add unserved energy and AS days beside LF/CC fuel in every Q2 table (G1-8). Add
   the familywise disclosure (G1-5) and the C1-C3 text with the 4 h limitation (G1-7). Regenerate `numbers.tex` on a clean commit
   (audit Issue 8). The project-coordinator brings `.lab/DEVIATIONS.md`, `STATE.md` and `TASKS.md` up to date.

## Alerts raised
- `AMBER 2026-12-31 charter-steward G2 packet misstates evidence: says unshielded SAC is below LF (it is above LF at κ 0.8, 0.4) and that interrupted cells re-ran whole (audit: resumed by arm); fix before the author decides .lab/gates/G2_packet.md:13`

## VERDICT: REVISE (packet only), then APPROVE-FOR-HUMAN with conditions 1-9
No Charter item is broken: held-out closed (item 3), numbers scripted and reproduced (item 4), negatives pre-written (item 9). The
evidence does not need to change. The packet does, because M1 and M2 misreport the results and the audit to the person who decides.
Once the condition 1 diff is posted and limited to those lines, this verdict stands as APPROVE-FOR-HUMAN with conditions 1-9. Only
the author approves G2.

## Condition 1 check (2026-12-31, charter-steward)
Diff checked: `git diff 43b68b8 39b1ad3 -- .lab/gates/G2_packet.md` (7 lines changed), against the sources.
- **M1 resolved.** Line 13 now gives the classifier per κ and class. Every figure matches `analysis/tables/q2_eval_classifier.csv`: MPC unshielded −2.01 to −0.195; SAC −0.52, −0.16 (CI −0.33 to +0.004), +0.24, +1.66. Line 18 adds that SAC itself does not beat LF at κ ≤ 1.0, which the same table supports.
- **M2 resolved.** Line 24 now says the cells were "resumed arm by arm", as audit :99-103 does. Nit, not blocking: it says "five of them from resumed cells", but `results/RUNLOG.md:406,474,509,546` show that all four source cells of the six re-simulated arms were resumed, so the true count is six. The packet errs on the cautious side.
- **M3 resolved.** The citation is now `feasibility.md:33`.
- **M4 resolved.** The 273/288 figure is labelled as an ad-hoc count and "not a paper number until it is" scripted.
- **M5 resolved.** Line 27 names audit Issue 2 as due before the held-out stage, and D1 folds it in.
- **Scope.** The diff also changes line 5 (the verdict pointer) and the D1 and D2 items. Those edits copy conditions 2-5 and my D2 advice faithfully. They change no number, rule or decision-critical text, so I accept them.

**Verdict now: APPROVE-FOR-HUMAN with conditions 2-9.** Condition 1 is met. Only the author approves G2.
