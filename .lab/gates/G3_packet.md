# G3 Manuscript: approve the paper for release preparation?
Date: 2027-01-02 · Paper class: standard · Manuscript: paper/main.pdf at f7d169e (8 pp incl. references, IEEEtran)
Decision requested: **approve G3** (manuscript content final; P7 release kit and outside reader follow) **or reject** with requested changes.
Read first: paper/main.pdf, then this file, audit/redteam_P6.md, paper/REVISION_P6.md, `.lab/gates/G3_charter.md` (charter verdict, written after this packet).

## What the paper says
Title: "Sound but Costly: A Pre-Registered Test of an Adaptive-Conformal Reserve Certificate for Learned Minigrid Dispatch on Measured Data". Framing: pre-registered negative result on cost with the safety result in full (director's default after the author was asked; author may change at this gate).
- Verdict on the approved question (held-out, confirmatory): **REFUTED on clause 3** — neither certified inner policy burns less simulated fuel than load-following at any κ (certified fuel 3.14–3.95× LF held-out; `\qTwoHeldCertOverLFMin/Max`).
- Q1 supported in all 8 held-out cells; 0 covered-day shortfalls in 105,956 certified run-days. Exploratory caveat reported: all SAC held-out shortfall days are at S15 (per-site bound above α).
- Q3: far fewer shortfall days than the rollout shield at much higher fuel: trade-off at κ < 1; "only where" stands at κ ≥ 1.
- Q4 and the forced-step explanation are labelled exploratory and correlational.
- Validation level in the abstract: simulation on measured field data only.

## Checks done (all committed)
| Check | File | Result |
|---|---|---|
| Evaluation-stage audit | audit/P4_reproducibility.md | PASS WITH ISSUES |
| Held-out prep audit | audit/G2_heldout_prep.md | READY after deviation text fixed |
| Held-out audit | audit/heldout_reproducibility.md | PASS WITH ISSUES (percentage wording fixed: de7eb60) |
| Citations | audit/citations_P6.md | 23 opened: 19 supported, 4 partial (reworded); 5 new verified keys; 0 unsupported |
| Novelty | audit/novelty_P6.md | no contribution scooped; 2 near neighbours now cited |
| Red team | audit/redteam_P6.md → paper/REVISION_P6.md | major revision: 6/6 MUST done; 9/15 SHOULD fully done, 6 partly (S2, S7, S8, S9, S11, S15 — reasons in REVISION_P6.md) |
| Numbers | paper/numbers.tex (1457 macros, clean header) | every result number is a macro; 3 design choices typed with PROTOCOL line (4 h, 30 d, 5%) |
| Reproduction | Makefile | `make all` on a fresh clone rebuilds everything (derived outage CSV replaces the 1.7 GB held-out cache; byte-identical) |

## Decisions for the author
- **G3:** approve or reject.
- **L1 framing/title:** keep "Sound but Costly…" and the negative-result framing, or change.
- **L2 licences (director's conservative default, changeable):** code MIT; paper text CC BY 4.0; derived data and the figures/tables plotting them CC BY-SA 4.0 (Renewvia data are BY-SA). Set in README.md and the paper's Data and Code Availability.
- **L3 Hussain et al. 2018 Eq. (13):** the claim "without crediting generators" could not be verified (IEEE page not readable here) and was softened; the author may restore it after checking Eq. (13) himself.
- **L4 paper 1 commit d6f1d1a** (minigrid-shield, 2026-12-24, author "Claude <noreply@anthropic.com>", pushed; 1 of 931 commits): leave, or rewrite to the author's name and force-push (the Zenodo archive keeps its own copy either way). No action taken.

## Still owed before G4 (release)
G1-5 (per-cell false-refutation rate and P(Q1 overall supported)) and G1-7 (pilot counts behind the κ_low sizing) were due before G3 (G2 charter condition 9): being added to the paper now (G3 charter R1-R2); G1-8 is met. Before G4: outside expert reader (charter item 10); release kit (README placeholders, CITATION.cff, Zenodo DOI); `.lab/STATE.md` and `TASKS.md` are stale (coordinator); the remaining COULD items; G1-10 licence re-read (see G3 charter).

## Open alerts
No RED. AMBER lines since G2 are in `.lab/ALERTS.md` (all cross-referenced above).
