# G3 Charter verdict (charter-steward, S5), 2027-01-02
Packet: `.lab/gates/G3_packet.md` at 114f02c. Manuscript: `paper/main.pdf` at f7d169e, 8 pages. I rendered it with pdftoppm and pdftotext and read every page.
Also read: `paper/sec/*.tex`, `paper/REVISION_P6.md`, `audit/{redteam,citations,novelty}_P6.md`, `audit/heldout_reproducibility.md`, the HELD-OUT section of `analysis/RESULTS.md`, `.lab/QUESTION.md`, G0/G1/G2 charters and `.lab/ALERTS.md` (no RED).

**My own checks (MEASURED):**
- **Fresh export.** `git archive HEAD` with no held-out cache, then `python3 analysis/analyse.py`: exit 0, "verdict REFUTED".
  - `numbers.tex` is identical apart from its header line.
  - All `analysis/tables/*.csv` are byte-identical.
- **Privacy.** I checked the 16 names in the untracked `data/raw/site_codes_PRIVATE.json` against every tracked file and the PDF text: 0 hits.
- **Commits.** 140/140 are authored by Clement Aidoo, with 0 "Claude"/Co-Authored-By trailers.

## 1. Is the packet faithful to the paper and the audits?
**Verified against the source (PASS):**

| Packet line | Claim | Source |
|---|---|---|
| :2 | 8 pages | the PDF has 8 pages |
| :8 | REFUTED on clause 3; 3.14–3.95× | RESULTS.md:10-22; PDF abstract and Sec. V-B |
| :9 | 105,956 run-days, 0 covered-day shortfalls; S15 caveat | RESULTS.md:56; results.tex:22 |
| :10-12 | Q3 reading, Q4 label, validation level | PDF Table IV; Sec. V-D; main.tex:50 |
| :19 | de7eb60 exists | "excess % of LF relabelled" |
| :20 | 23 opened, 19 supported / 4 partial | citations_P6.md:5 |
| :23 | 1,457 macros | grep count |
| :24 | fresh clone reproduces | my run above |
| :29 | L2 licences | PDF Data & Code Availability (main.tex:73-76) and README.md:21-22 agree |

**Mismatches:**
- **M1 (line 22).** The packet says "3 partly (S2, S11, S15)". REVISION_P6.md also records partial action on three more items:
  - S7: "Number of starts not quoted";
  - S8: "Figures themselves not marked";
  - S9: "Block bound macros not quoted".

  So six SHOULD items are partly done, not three.
- **M2 (line 34).** The packet lists "G1 conditions 5, 7, 8" as owed before **G4**. G2 charter condition 9 made them due "**Before G3**". Their actual state:
  - G1-8 is met: Table III sits beside Table II.
  - G1-5 is only partly in the paper (§6).
  - G1-7 is only partly in the paper (§6).
- **M3 (line 22 points to REVISION_P6.md as the record).** REVISION_P6.md:12 (MUST-5) says "paper and figures CC BY 4.0". The PDF, README and packet L2 all say figures and tables are CC BY-SA 4.0. The PDF is right; the revision log is stale.

## 2. Does the paper report the pre-registered verdict honestly?
- **Verdict: PASS.**
  - results.tex opening: "The verdict on the approved question, by the pre-registered rule, is REFUTED: refutation clause 3 … is met at every κ".
  - The statuses of clauses 1, 2, 4 and "only where" match RESULTS.md.
  - The abstract and the conclusion both say "refuted on cost". This satisfies G2-8.
  - The SAC classifier is reported per κ: "certificate costly" at 1.2 and 1.0, "unclassified" at 0.8 and κ_low.
  - The 273 figures come from macros (numbers.tex:347-349, 1038-1050), which satisfies M4.
- **Labels: PASS with one exception.**
  - Q1, Q2 and Table IV use the pre-registered labels.
  - The exception is the abstract (main.tex:48), which shortens "inconclusive / trade-off" to "a trade-off below κ = 1".
- **Exploratory and secondary material is labelled: PASS with one gap.**
  - Pool test, rollout union rate, W = 3d, α 0.05 and ffref are all prefixed "In a secondary analysis".
  - Q4 and Fig. 6 are labelled EXPLORATORY.
  - Gap: results.tex:15, in the confirmatory Q1 section, says "Because the certificate forced F on most steps … partly mechanical". That uses the exploratory finding without its label.
- **Deviations disclosed: PASS.**
  - The Limitations cover DV1-DV4, V9, the held-out code f8c8a76 with V4, and the held-out analysis paths and readings R-g and R-h written after the data (the reproducibility-auditor's AMBER).
  - They also cover the rule-(a) approximation, the MPC time-limit flags and the stage disagreement in the MPC Q1 cells (5.7).
- **Validation level in the abstract: PASS.** main.tex:50 reads "simulation on measured field data only (no field test)". It is not verbatim the G0-10 wording, "simulation on measured data" (PROTOCOL.md:553). Aligning it costs nothing.
- **G2-7, no method change: PASS.**
  - The held-out stage ran on frozen artefacts, and only the ACI state moved (RESULTS.md integrity block; audit §6).
  - "No cheaper certificate was tested" (Sec. V-D).
  - The 4 h battery was not run.
- **G2-8, honest cost report: PASS.**
  - "demonstrably above LF" is reported beside "refuted".
  - Baseline unsafety (Table III) and "CC cheaper and safer at κ ≥ 1" are reported, and neither is used to soften Q2.

## 3. Red-team MUST items, checked in the PDF
| MUST | Status | Evidence |
|---|---|---|
| 1 | FIXED | V-D: "In an exploratory analysis … this is an inference, and no arm varied it". Intro: "in an exploratory analysis the certificate forced". Q4 bullet: "forced, on the held-out stage". Residual: results.tex:15 (see §2) |
| 2 | FIXED | V-C: "In a secondary analysis … as a union over the 20 runs … not the statistic its coefficient was tuned on". Fig. 1: "union rate does not (secondary; per run it is lower)". The per-run rate is argued from counts (553, 346, 581, 1744 of 5,260), not from a rate macro |
| 3 | FIXED | "simulated" appears on every fuel number: abstract, intro, V-B, Tables II-IV, Figs 1a/4/5, V-E and the conclusion. Non-numeric "burned more fuel" (main.tex:48) and the Q2 bullet lack it (nit) |
| 4 | FIXED | Verified myself: a fresh export with no `heldout/*.pkl` reproduces numbers and tables exactly (derived CSV, analyse.py:57, 1850-1860) |
| 5 | FIXED | README.md:21-22 matches the PDF. LICENSE reads "2026-2027 Clement Aidoo, CANLABS". Placeholders remain elsewhere in README (see §6) |
| 6 | FIXED | "In a secondary analysis" at the pool test, the rollout rate, the W = 3d/α 0.05 contrasts and ffref |

## 4. Is anything stronger than the evidence?
- **T1, title.** "…on Measured Data" (main.tex:29) does not say that the plant, the fuel and the shortfalls are simulated. Charter item 2 requires simulation results to be labelled as simulation. Suggested fix: "…in Simulation on Measured Data". This falls under the author's L1 decision.
- **T2, "a trade-off" (abstract).** It drops "inconclusive" from the pre-registered label (see §2).
- **T3, results.tex:15.** An exploratory causal point is used as support in the confirmatory section (see §2).
- **T4, Table III caption.** It cites "G2 charter condition 9" (results.tex:90). That is an internal lab reference and does not belong in a paper.
- **Not overclaims (checked):**
  - "Sound" in the title is read with the S15 per-site UB 0.202 > α, which is disclosed in Q1 and in the Limitations.
  - ffref (results.tex:136) says plainly that the certificate was less safe than that shield at κ 1.0 and 0.8.
  - The novelty claims match novelty_P6.md: combination only, no "first".

## 5. AI use, authorship, privacy, licences
- **AI-use statement: PASS.** main.tex:80-83 uses the author's standard wording. It names literature search, protocol, power, code, audits, figures and text, and ends "It is not an author". Suggestion: add "citation checking and internal review" so the agent roles are fully covered (Charter 6).
- **Authorship: PASS.** The human is the only author (main.tex:31), and all commits are his.
- **Privacy: PASS.** Only site codes appear, with 0 private-name hits, and the map file is untracked.
- **Licences (L2): PASS as a default.**
  - The split is code MIT, text CC BY 4.0, figures/tables/derived data CC BY-SA 4.0.
  - It is consistent across the PDF and README.
  - It answers the 2026-12-24 charter-steward AMBER on share-alike, once the author confirms L2.
- **Citation caveat (Charter 4).** The method still cites "[13, Eq. (13)]" for specific content (method.tex:42), which the P6 verifier could not open (citations_P6.md:25). `lit/sources.csv:45` records a full read on 2026-12-24. The author checks Eq. (13) in his own copy before G4 (L3).

## 6. Conditions still owed
**Due before G3, not yet met. Cheap text fixes that the REVISE covers:**
- **R1 (G1-5).** The Limitations (limitations.tex:19-20) give only the 8-cell union and independent figures. Add:
  - the per-cell rate under the adopted rule: 0.0392 (PROTOCOL.md:120, 630);
  - P(Q1 overall supported) at α/2: 0.0206–0.6155.

  Both go in as macros.
- **R2 (G1-7).** Add the pilot counts, 4/846 vs 294/846, as macros to setup.tex:18-19, and state that Q3 at κ_low is conditional on this sizing.
- **R3.** Fix T2, T3 and T4 above.
- **R4.** Regenerate the PDF.
- **R5 (Director).** Correct packet mismatches M1-M3 and update REVISION_P6.md MUST-5.
- **R6 (coordinator, G2-9).** `.lab/DEVIATIONS.md` is still empty (3 lines), and `STATE.md` still says "Next gate: G2". Update both.

**Before G4:**
- G1-10: the author re-reads the Zenodo licence.
- Outside expert reader (Charter 5).
- Release kit: README placeholders at README.md:1-9 and a stale `make all` comment at :12; CITATION.cff; Zenodo DOI. Licence metadata must agree across LICENSE, CITATION.cff, Zenodo and the preprint server. If the server allows only one licence for the whole PDF, it must allow the BY-SA figures.
- L3: the Hussain Eq. (13) check.
- L4: the author's decision.
- Dual-use screen and venue re-screen, including overlap with doi:10.31224/9162 (venue.md:21).
- COULD items.

## Conditions for the author's approval note
1. R1-R6 are done. The Director posts `git diff f7d169e <new> -- paper/ .lab/gates/G3_packet.md`. I check that it changes only those items, and no number, label or decision.
2. The author decides L1 with T1 in view, and records the title choice verbatim in GATE_LOG.
3. The author confirms L2 (licence split) in his own words. That closes the 2026-12-24 share-alike AMBER.
4. Before G4, the author checks Hussain Eq. (13) and either keeps method.tex:42 as is or rewords it (L3).
5. The G4 items above are done, with evidence links, before any preprint is posted.

## Alerts raised
`AMBER 2027-01-02 charter-steward G2-9 items due before G3 only partly in paper (G1-5 per-cell rate and P(overall support); G1-7 pilot counts); packet defers them to G4 .lab/gates/G3_packet.md:34`

## VERDICT: REVISE (bounded), then APPROVE-FOR-HUMAN with conditions 1-5
No Charter item is broken:
- The verdict is honest and pre-registered (item 3).
- Every number is scripted and reproduces from a fresh export (item 4).
- The negative result is published with its limitations (item 9).
- Authorship and AI disclosure are correct (item 6).

The paper and packet still need R1-R6, which are disclosure duties set for this gate (G2-9) plus three wording fixes. Once the condition 1 diff shows only those changes, this verdict becomes APPROVE-FOR-HUMAN, and no re-review is needed. Only the author approves G3.

## Condition 1 check (2027-01-02, charter-steward)
Diff checked: `git diff 114f02c HEAD -- paper .lab analysis/power.py` (commits 406a126, 89ba93d, 7fdd760, 2ff1f3a). I also read the rebuilt `paper/main.pdf` (8 pages, via pdftotext).

**R1 resolved.**
- limitations.tex adds the per-cell false-refutation rate "0.0392 under the protocol's dependence model".
- It also adds that at α/2 all eight cells are supported "with probability between 0.0206 … and 0.6155".
- Both come from new macros generated by power.py 3b. They match PROTOCOL.md:120 and 630.

**R2 resolved.**
- setup.tex gives the pilot counts from macros: "4 of 846 calibration site-days with a 4 h battery … 294 of 846" with 2 h.
- It adds "The Q3 result at κ_low is therefore conditional on this sizing".

**R3 resolved.**
- The abstract now reads "inconclusive / trade-off below κ = 1", and adds "simulated" to the fuel.
- results.tex: "In an exploratory analysis … may be partly mechanical".
- The Table III caption no longer cites a charter item.

**R4 resolved.** The PDF is rebuilt and is still 8 pages.

**R5 resolved.**
- Packet line 22 now says "9/15 … 6 partly (S2, S7, S8, S9, S11, S15)" (M1).
- Line 34 now dates G1-5 and G1-7 to before G3 and calls G1-8 met (M2).
- REVISION_P6.md MUST-5 now gives the final CC BY-SA split (M3).

**R6 resolved.**
- DEVIATIONS.md now indexes DV1-DV4, the code freeze and the held-out prep, with PROTOCOL line numbers.
- STATE.md now says "Next gate: G3".

**Scope: PASS.**
- In `numbers.tex` the only line removed is the header. Every other change is an added macro, so no existing number changed.
- No decision label and no rule changed.
- The other changes are all acceptable:
  - the power.py change is an added, output-only function;
  - `paper/WRITING_NOTES.md` is a log;
  - LaTeX build files;
  - this file and my ALERTS line.
- The title is unchanged, as condition 2 requires: it is the author's decision.

**Verdict now: APPROVE-FOR-HUMAN with conditions 2-5.** Condition 1 is met, and the AMBER of 2027-01-02 on G2-9 is resolved by this diff. Only the author approves G3.
