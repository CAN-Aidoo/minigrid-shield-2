# Revision P6 (paper-writer, 2027-01-02): red-team items -> action
Source: audit/redteam_P6.md, audit/citations_P6.md, audit/citation_map.md. Build: 0 errors, 0 undefined citations/references,
0 overfull boxes; 8 pages including references.

## MUST
| ID | Action |
|---|---|
| MUST-1 | Q4 bold answer rewritten as exploratory finding + explicit inference ("no arm varied it"); intro sentence now "in an exploratory analysis ... forced ... on most held-out steps"; contribution Q4 "forced, on the held-out stage ... may imply". Q4 body says "plausibly drive ... our inference". |
| MUST-2 | Rollout "exceeded α" moved to a separate paragraph prefixed "In a secondary analysis", states it is a union over 20 runs, not the tuned statistic (five-policy union), and that per-run rates are near or below α at κ ≥ 0.8 (from RollASRunDays macros). Fig. 1 caption: "the rollout shield's union rate does not (secondary; per run it is lower)". No per-run rate macro exists, so per-run counts are given instead. |
| MUST-3 | "simulated" added to fuel in abstract, intro, Q2 bold and text, Table II and IV captions, Q3 bold and Table III, conclusion, Fig. 1a/2/4/5 axis labels and captions, held-out confirmation. |
| MUST-4 | Data and Code Availability rewritten: raw data from source (CC BY-SA 4.0), not redistributed; derived data incl. analysis/derived/heldout_outage_days.csv CC BY-SA 4.0; code MIT; `make all` in a fresh clone regenerates everything; paper text and figures CC BY 4.0. |
| MUST-5 | Final licence split (G3): paper text CC BY 4.0; derived data and figures/tables CC BY-SA 4.0 (Renewvia share-alike); code MIT; raw data from the source under CC BY-SA 4.0. Earlier draft text (paper and figures CC BY 4.0) is superseded. Note for release-manager: the red team argued figures derived from BY-SA data cannot be CC BY; README and paper now agree, the charter-steward should rule on that AMBER. README also points to bib key `renewvia2026licence`, which was merged into `selby2026highfrequency` (same Zenodo record): README needs the new key. |
| MUST-6 | "In a secondary analysis" prefixed to the 8-site pool test, rollout union rate, W=3d/α 0.05 contrasts and the ffref contrast. |

## SHOULD
| ID | Action |
|---|---|
| S1 | Abstract: "most steps of most held-out days". |
| S2 | Partly: redundancy removed ("simulation on measured field data only (no field test)"); the author's required phrase from the brief is kept, so the protocol's exact "simulation on measured data" is not verbatim in the abstract (it is in Limitations). Author to choose. |
| S3 | "price of that safety, not waste" replaced: "Part of the fuel gap buys safety; whether an equally safe rule is cheaper was not tested"; CC cheaper and safer than LF at κ ≥ 1 (the red team's κ ≥ 0.8 is wrong: at κ 0.8 CC burns more, Table III). |
| S4 | "between LF and the always-on fallback, closest to it at κ_low" in Fig. 1 caption and Q4. |
| S5 | PV uplift macros (S06, S08 vs S12) in Q4 and Limitations; Spearman ρ macros, stated as over 4 sites, descriptive only. |
| S6 | Limitations: rule (a) drops 60/263 primary days, 38 at S15, all 19 S13 days; SAC shortfall days 4 -> 1 at κ 1.2 (censAHeld* macros). |
| S7 | Q2 and Limitations: no start cost (desFuelStartCost), assumed idle term (desFuelIdle), flatters frequently starting policies; classifier called fragile. Number of starts not quoted (no macro). |
| S8 | Tables I and II: dagger on held-out MPC κ 1.2/1.0 with footnote (S12 over 5%, aggregate "not flagged" via mpcFlag macro); Fig. 3/4 captions name the flagged evaluation and held-out MPC cells. Figures themselves not marked (caption instead). |
| S9 | α_{d1} for S06, S15, S08 in Q1 text and Limitations; no-reset stated. Correction to the red team: α_{d1} above α gives a *lower* quantile, i.e. narrower bounds, not looser (PROTOCOL 4.4 ACI rule); the text says "narrower". Block bound macros not quoted (space). |
| S10 | Q1 text: all SAC shortfall days at S15 (4/60), its effective-sample UB 0.202 > α, err rate 0.150, labelled exploratory; Limitations repeats it. |
| S11 | Partly: bimodality stated (evaluation κ 1.2 share and median 0); Q1 says low rate is partly mechanical and the stress arms are the sharper soundness evidence; modal count stated. Skipped: the cause of the 273 = P − 15 ceiling; it is not established in any result or theory file and I will not guess it (needs experiment-lead). |
| S12 | ffref contrast reported (secondary, five seeds, both stages' κ 1.2 decision); intro "fair ... same days" replaced by "tuned to the same target α on the last month of calibration days"; Limitations states the calibration asymmetry. |
| S13 | Q2 text separates "refuted" (no class Holm-significant below LF) from "demonstrably above LF" (reported beside it). |
| S14 | Done by the citation verifier (note -> annote); main.bbl has no "opened" text. |
| S15 | All design numerals with a macro converted (incl. 24 h in DV1). Kept typed per statistician "not computable": 4 h battery (PROTOCOL.md:186-189, 618-620), 30-day window (PROTOCOL.md:461, 671), 5% power target (POWER.md §4). Also typed: "about every 15 min" logging (PROTOCOL.md:497, C4, data property not a constant), "9-minute" (Nekoei's figure, quoted), "eight cells", "8-site pool", "five seeds/policies", "last month". |

## COULD
| ID | Action |
|---|---|
| C1 | Done (sentence removed). |
| C2 | Skipped: the macro label is too wide for the single-column table; words match the macro. |
| C3 | Done (Setup names f8c8a76 and that held-out analysis paths postdate the data, T5). |
| C4 | Done (Q1: union over 20 runs for SAC, one run for MPC). |
| C5 | Done (φ floor binds; measured \evalPhiDev). |
| C6 | Done ("descriptive classifier"). |
| C7 | Done ("computed at the planned sample size"). |
| C8 | Skipped: labels already moved once in round 1; residual overlap is cosmetic. |
| C9 | Skipped: page budget and time; caption explains the bars. |
| C10 | Skipped: page budget (8 pages used). |
| C11 | Skipped: Makefile is outside my write scope (Director). |
| C12 | Done (`make all` named in Data and Code Availability). |
| C13 | Skipped: xurl breaks at the hyphen; fixing needs a manual line break tuned after layout is final. |

## Citation fixes (audit/citations_P6.md)
- TODO keys -> aidoo2026reserve, haarnoja2018sac, clopper1934confidence, politis1992circular, holm1979sequential.
- guo/sage: "beat rule-based baselines in simulation, though not reliably".
- Nekoei: "use a year of real data".
- Hussain: "without crediting generators" removed; related work now quotes their verified abstract ("survivability of critical
  loads for n intervals after an event"); method uses the sister paper's corrected Eq. (13) wording (window over the n+1 steps it
  sums, no generator credit, no forecast error, unit efficiencies, net load in [0, P_inv]) as the special case of R*.
- renewvia2026licence merged into selby2026highfrequency (entry removed from refs.bib).
