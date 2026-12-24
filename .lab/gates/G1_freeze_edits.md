# Freeze edits for /home/claude/minigrid-shield-2/PROTOCOL.md (prepared 2026-12-24, NOT applied)
Apply only after the author's G1 decisions are in `.lab/GATE_LOG.md` (verbatim). Line numbers refer to the draft after the D2/D4/D5
revision (backup of the earlier draft: /tmp/pa/PROTOCOL.r5.md). G1 charter §8 condition 1: the freeze commit may differ from 59060ed
only by the seven recorded decisions and fixes D2, D4, D5, D7. Each edit below is an exact-string replacement; check it with
`s.count(old) == 1` before replacing. Notation: [CHOICE k] = the option the author chose for decision k; "rejected at G1" marks the other.

## A. Status lines
1. Line 3: `Status: DRAFT until gate G1 is approved.` → `Status: FROZEN at gate G1 (approved <YYYY-MM-DD>, .lab/GATE_LOG.md).`
   Keep the rest of the line ("Pilot runs ... with a date and reason.").
2. Line 4: leave `Frozen at commit: <filled by gate.py>` for gate.py.
3. Line 18 (cond. 2 row): `except the author decisions (section "Open decisions for G1")` → `; the author's decisions are recorded in section "Decisions recorded at G1"`.

## B. Margin m (decision 3)
4. Line 89: `[PLACEHOLDER m: author decision at G1, Open decision 3; not yet fixed] (Open decision 3)` →
   `<m as chosen, e.g. "5% of the mean LF fuel per site-day of the same κ cell and stage"> (decision 3, recorded at G1)`.
5. Line 115: replace the whole `[PLACEHOLDER m: author decision at G1, Open decision 3; not yet fixed]` with the same value; change
   "Margin placeholder:" → "Margin (fixed at G1):".
6. Line 116: `It is filled only by the\nauthor's decision at G1 (Open decision 3; recommended 5% of mean LF fuel in the κ cell and stage) and is identical in both\nclauses` →
   `It was fixed by the author at G1 (decision 3) and is identical in both clauses`.
   Do NOT touch the verbatim refutation text on line 113 (it keeps "a margin fixed at G1").

## C. PENDING markers (decisions 5-7)
7. Line 163, twice: remove ` **[PENDING AUTHOR DECISION, Open decision 5; recommended path written here]**` and
   ` **[PENDING AUTHOR DECISION, Open decision 6; recommended path written here]**`; insert ` (decision 5, recorded at G1)` /
   ` (decision 6, recorded at G1)`. If the author chose an alternative: replace the C1 / C2 quote with the drafted text
   ("N_L = calibration peak load and N_net = calibration peak net load (max of 5-min means ...)" / "battery 4 h × N_L kWh") and add
   "Q3 at κ_low is expected to be inconclusive"; re-run `analysis/power.py` drafted rows into §4.5 (statistician).
8. Line 202: remove ` **[PENDING AUTHOR DECISION, Open decision 7; recommended path written here]**`; insert ` (decision 7,
   recorded at G1)`. Alternative chosen: ladder `{0.8, 0.7, 0.6, 0.5}`, default `0.5`.
9. Line 190 and 623: "Open decisions 5-7" / "now Open decisions 5-6" → "decisions 5-7 (recorded at G1)" / "decisions 5-6".

## D. Other decision references (wording only)
10. Lines 37, 39, 87, 209, 332, 343, 503: "Open decision k" → "decision k (recorded at G1)". Line 37: "is an author decision (Open
    decision 1). This protocol is written with the recommended option" → "was fixed by the author at G1 (decision 1):" + chosen option.
    Per G1 charter §8 condition 2, add after line 37's bullet: "'9-minute' in the approved question is read as 'Nekoei-style rollout
    window of W = d + 1 steps on the 5-min plant (W = 3d sensitivity)'; the paper never calls the comparator '9-minute'."
11. If decision 2 = alternative (α 0.05 confirmatory on primary sites): swap the roles of α 0.10 and α 0.05 on lines 107 (Q1 row),
    121, 209, 2.3 table and §5.1 ("Confirmatory: α = 0.10, primary sites; secondary: α = 0.05, 8-site pool"). If decision 4 =
    alternative: lines 87 and 124 (clause 4 row) → "the one-sided (1 − 0.05/4) upper bound of Δr ≤ 0".

## E. Section rename and decisions block
12. Line 578: `## Open decisions for G1` → `## Decisions recorded at G1`.
13. Line 579-580: replace "These change approved wording ... must contain no open alternative." with
    "The author's decisions, verbatim from `.lab/GATE_LOG.md` (<date>): \"<note>\". Each item below shows the adopted option; the other
    option is marked 'rejected at G1'. Choices the author made against a recommendation are noted as his (G1 charter §8 condition 9)."
14. In items 1-7: change "**Recommended:**" to "**Adopted at G1:**" for the chosen option and "**Alternative:**" to "**Rejected at G1:**"
    (or the reverse where the author chose the alternative). Same for P1-P5 ("Choices made here that the author may flip at G1" →
    "Choices P1-P5, as confirmed at G1").
15. Line 633 (author row): `PENDING (at G1)` → `DECIDED <date>; decisions 1-7 and P1-P5 recorded verbatim`.

## F. D7 (statistician number)
16. Line 121: replace `**[D7 PENDING: statistician's Markov Monte Carlo per-cell false-refutation rate at p = α, φ = 0.371, n = 287 and 561, and the 8-cell figure, to be inserted here before the freeze]**`
    with the numbers copied exactly from POWER.md, with its section.

## G. Checks after applying
- `grep -n "PLACEHOLDER\|PENDING AUTHOR\|D7 PENDING\|Open decision\|DRAFT" PROTOCOL.md` returns nothing (except the sign-off rows
  that intentionally say PENDING, if any remain).
- Verbatim checks (question, refutation text, charter conditions 2/7/8/10/11/13, alert lines, POWER table, C1-C10 quotes that remain):
  exact-string match.
- `python3 /home/claude/canlabs-research-os/tools/labcheck.py /home/claude/minigrid-shield-2`: 0 errors.
- `git diff --stat 59060ed <freeze>` for GATE_LOG (Director).
