# Red-team review (S3* audit), P6 draft revision 1

Paper: "Sound but Costly: A Pre-Registered Test of an Adaptive-Conformal Reserve Certificate for Learned Minigrid Dispatch on Measured Data"
Commit: c68b19a. Lens: IEEE L-CSS / CDC / e-Energy. Date: 2027-01-02. Reviewer: red-team-reviewer (read-only outside `audit/`).
Pre-checks: `.lab/STATE.md`, `.lab/TASKS.md`, `.lab/ALERTS.md` read; no open RED. The five `[?]` citations are out of scope.

## Summary verdict
**Major revision** as a reviewer; as a lab gate: **not ready for G3** until the 6 MUST items below are fixed. They are all cheap (wording, one licence line, one missing input file).
The core result stands. Q1 supported, Q2 refuted on cost and the Q3 labels all trace to `analysis/RESULTS.md` and `paper/numbers.tex`. Every decision label in the paper matches RESULTS.md. I found no fabrication and no leakage. Every result number in the PDF is a macro.
Where it fails: (i) two pages-1-to-4 claims go beyond the evidence: the causal "why" in Q4 and "the rollout shield exceeded α". (ii) Protocol §9 wording rules are broken, because fuel numbers lack "simulated". (iii) The Data and Code Availability statement is false for a fresh clone. (iv) Several threats that a hostile reviewer will find are not disclosed: all Q1 shortfalls at one site, the α_{d1} carry-over, the forced-step sites being the most-reconstructed-PV sites, and the omitted full-window-shield contrast.

Evidence tags: MEASURED = I recomputed or ran it (commands in this session, outputs in /tmp); SOURCED = quoted from a repo file; UNVERIFIED = not checked.

---

## 1. Claim-by-claim check

| # | Claim (location, as worded) | Evidence | Verdict |
|---|---|---|---|
| A1 | Abstract: "kept the day-level avoidable-shortfall rate at or below its target α: the coverage question was *supported* in every pre-registered cell" (main.tex:44-45) | RESULTS.md:41-48, 8/8 confirmatory cells "supported"; pool rows 49-52 supported. MEASURED: eff-n CP UB recomputed: 4/263, DEFF 2.151 gives 0.0489; 0/263 gives 0.0242 (identical). | Supported. "Every pre-registered cell" is also true of the secondary pool cells. The claim is pooled; see T8 (all SAC shortfalls at S15). |
| A2 | Abstract: "with \qOneHeldCoveredShortfalls{}=0 shortfalls on days inside the issued bounds" | RESULTS.md:56 "0 covered site-days with A_δ > τ_A over every certified arm (105956 certified run-days checked". | Supported. |
| A3 | Abstract: "neither certified policy burned less fuel than load-following at any κ: certified fuel was 3.14–3.95× load-following's, so … *refuted* on cost" | RESULTS.md:145-152 (ratio 3.14-3.95, all lower CI > 0, Holm p 1.0); numbers.tex:258-259. | Supported. **Fuel number lacks "simulated"** (PROTOCOL.md §9 forbids "any fuel number without 'simulated'"): MUST-3. |
| A4 | Abstract: "the certificate had far fewer shortfall days but burned more fuel: a trade-off below κ=1, and no advantage within the fuel margin at κ≥1" | RESULTS.md:174-177; Q3 labels match. | Supported. |
| A5 | Abstract: "In an exploratory analysis, the certificate forced the generator-on fallback on most steps of most days" | EXPLORATORY.md:26-40 (held-out SAC share 0.648-0.920, median 270-273). Evaluation κ 1.2: share 0.448, **median 0** (EXPLORATORY.md:12). | True for the held-out stage only; false at evaluation κ=1.2. Add "on the held-out stage" (SHOULD-1). |
| A6 | Abstract: "Validation level: simulation on measured field data only, that is, simulation on measured data with no field test." | PROTOCOL §9 requires "simulation on measured data". | Wording is redundant and uses "field", which §9 restricts. SHOULD-2. |
| C1 | Contribution Q1 (intro.tex:25-27) | As A1/A2. | Supported. |
| C2 | Contribution Q2 (intro.tex:28-29) | As A3. | Supported. |
| C3 | Contribution Q3: "fewer shortfall days for the certificate everywhere, but never within the fuel margin" (intro.tex:30-31) | RESULTS.md:174-182: LB Δr > 0 and UB ΔF > m in all 4 cells. | Supported. |
| C4 | Contribution Q4: "the certificate **forces** the generator-on fallback on most steps, and what that implies for certificate design" (intro.tex:32-33) | EXPLORATORY only. | Stated as a general present-tense property; the bullet does say "exploratory". Change "forces" to "forced, on the held-out stage,". Part of MUST-1. |
| I1 | Intro: "to guarantee this it kept the generator running for most of each day, so certified fuel was several times LF's" (intro.tex:16-18) | Causal link from exploratory data; no "In an exploratory analysis" prefix (PROTOCOL §9: "Secondary and exploratory: always prefixed"). | **Overclaim / label mismatch.** MUST-1. |
| B1 | Bold Q1: "Yes: Q1 was *supported* in all eight confirmatory cells, with 0 avoidable shortfalls on covered days." (results.tex:8-9) | RESULTS.md:59. | Supported. |
| B2 | Bold Q2: "No: neither certified SAC nor certified MPC burned less fuel than load-following at any κ; Q2 is *refuted*." (results.tex:44) | RESULTS.md:156-161. | Supported. See S5 for separating "refuted" from "demonstrably above LF". |
| B3 | Bold Q3: "the certificate had significantly fewer shortfall days at every κ but always burned more fuel, a trade-off at κ<1, and 'only where' stands at κ≥1" (results.tex:100-101) | RESULTS.md:174-182 (Bonferroni 1−0.05/4 bounds). | Supported. |
| B4 | Bold Q4: "In an exploratory analysis, the certificate forced the generator-on fallback on most steps of most days; **the cost comes from the reserve being held all day, not from the policy**." (results.tex:139-140) | The body (results.tex:153) says "our inference; none was varied in the study". No arm varies the horizon. SAC≈MPC under the certificate and costly constant/split bounds (RESULTS.md:187-192) fit "not from the policy" and "not ACI-specific". They do not show "held all day". | **Overclaim.** The bold answer states an untested cause as a finding. MUST-1. |
| K1 | Conclusion: "did what it promised for safety … no shortfall on a covered day" (conclusion.tex:2-3) | As A1/A2. | Supported. |
| K2 | Conclusion: "certified fuel was 3.14–3.95 times LF's, so the approved question is refuted on cost" | As A3. | Supported. Needs "simulated" (MUST-3). |
| K3 | Conclusion: "The exploratory evidence points at a reserve held for the whole day …; … an open question that this study did not test." | Hedged correctly. | Supported as worded. |
| R1 | Q3 text and Fig. 1b caption: "The rollout shield, tuned to α on calibration days, exceeded α on held-out days at every κ" (results.tex:112-114); "the rollout shield does not" (main.tex:58) | RESULTS labels these rates SECONDARY (EXPLORATORY.md:62-70); they use a **union over 20 runs**. c was tuned on a **union over 5 policies (seeds 101-105) on the last 31 calibration days** (PROTOCOL.md:298). MEASURED per-run shortfall shares from numbers.tex:766,794 (and κ 0.8/κ_low macros): 553/5260 = 0.105, 346/5260 = **0.066**, 581/5260 = 0.110, 1744/5260 = 0.332. | **Overclaim against the comparator.** "Tuned to α" and "exceeded α" compare different statistics. Per run, the rollout shield is at or near α for κ ≥ 0.8 and below α at κ = 1.0. The sentence also lacks the "In a secondary analysis" prefix. MUST-2. |
| R2 | Q2 text: "The fuel gap is therefore the price of that safety, not waste against an equally safe rule" (results.tex:61-62) | No equally safe cheaper rule was tested, so "not waste" cannot be shown. CC is both cheaper and safer than LF (Table II: κ 1.2 CC 6.922 L, 75/526 AS vs LF 7.622 L, 199/526). The full-window forecast-free shield (ffref) is as safe as the certificate at κ 1.0/0.8 and costs about the same (EXPLORATORY.md:54,57). | Unsupported inference. SHOULD-3. |
| R3 | Fig. 1a caption and results.tex:150-151: "the certified arms sit near the always-on fallback" | q4_heldout_arms.csv: κ 1.2 cert SAC 30.10 L, F 43.69 L, LF 7.62 L; κ 0.4 cert 14.02, F 14.53. | True only at κ_low. At κ ≥ 0.8 the certified arms lie between LF and F (e.g. 69% of F at κ 1.2). SHOULD-4. |
| R4 | results.tex:47-48 "so no bootstrap or multiplicity choice could change the decision" | Every lower CI > 0 (RESULTS.md:145-152). | Defensible, but reads as a general claim. COULD-1. |

Label check: every `\dec{}` label and table decision equals RESULTS.md (Q1 8×supported; Q2 4×refuted; Q3 2×"only where" stands, 2×inconclusive/trade-off; verdict REFUTED). **No label mismatch.** Table IV hard-codes "only where stands" for κ ≥ 1, not the macro `\qThreeHeldKappaOneTwoDec` (results.tex:123-124). The meaning matches, but the wording is not verbatim (COULD-2).

---

## 2. Threats the paper does not address or understates

**T1. Reconstructed-PV error (understated; SHOULD-5).** The limitation says only that PV is reconstructed (limitations.tex:3). The data are far worse than that suggests at the two sites that drive the headline cost. `results/pilot/data_prep.md:77-80` (SOURCED): S06 curtail_share 0.693, recon_uplift 0.684, 11 unflagged days; S08 0.59 / 0.727 / 15. S06 and S08 are also the sites with 94–95% forced steps at every κ (numbers.tex:1057-1076). S12 has the least reconstruction (uplift 0.196) and 6.5% forced at κ 1.2. This is a confound the paper never names: larger model-output PV error inflates σ and the scores, so q_δ and R* grow. The cost finding may be partly a data-quality artefact. The paper also never gives the out-of-sample reconstruction error (data_prep.md:101-105: median power nMAE 0.34–0.42; error on truly curtailed intervals "cannot be measured", data_prep.md:177).

**T2. Censoring approximation (partly addressed; SHOULD-6).** It is disclosed as an approximation (limitations.tex:27-29). Not disclosed: rule (a) removes **3 of the 4** SAC held-out shortfall days (k 4 → 1/203, RESULTS.md:105 vs 41). So the safety failures sit on outage-affected (imputed) days. This cuts both ways: imputation may create or hide stress. It is also not said that rule (a) drops **all 19 S13 days**, so the 8-site pool loses a site (RESULTS.md:101).

**T3. Simulation on measured data, not a field test (addressed).** This is stated in the abstract, the intro and limitations. One gap: fuel depends on an assumed idle term (method.tex:10, fuel per rated kW while running). F fuel scales with κ: 43.7 L at κ 1.2 vs 14.5 L at κ 0.4 (q4_heldout_arms.csv). So the *size* of the certificate's cost rests on an assumed fuel curve that no sensitivity analysis varies. Also, unshielded SAC starts the generator 6.1–14.6 times per day (q4_heldout_arms.csv `mean_starts`), and the fuel model has no start cost. That flatters unshielded SAC and hence the "certificate costly" classifier (SHOULD-7).

**T4. MPC time-limit flags (partly addressed; SHOULD-8).** Disclosed in the text (limitations.tex:29-31). But PROTOCOL.md:424 requires: "that cell's MPC results are flagged in every table". Tables I and III and Figs. 3–4 carry no flag for κ 1.2/1.0 MPC (S12 17.7%, 18.8%). S12 is also the one site where the inner policy acts (low forced share). So the flagged solves fall exactly where MPC matters.

**T5. Held-out analysis code written after the data (addressed).** This is disclosed (limitations.tex:25-27) and the auditor confirms it (audit/heldout_reproducibility.md Issue 2). Nothing more is needed. COULD move one clause into the Setup "Pre-registration" paragraph, which now reads as if nothing postdated the data (setup.tex:2-4).

**T6. Deviations and re-validation (addressed, minor gaps).** DV1–DV4, V9 and V4 are all listed. Setup says "the scored code was frozen at d7f7f62" (setup.tex:3). The held-out stage ran on f8c8a76 (code sha cc2cca5d…, PROTOCOL Deviations 2026-12-31). The limitations paragraph says so, but the Setup sentence should name both (COULD-3).

**T7. α_{d1} carry-over (not addressed; SHOULD-9).** ACI is not reset at the held-out start (PROTOCOL.md:287-290). The held-out block opened with α_{d1} = 0.190 (S06) and 0.185 (S15) against α = 0.10 (RESULTS.md:67,70), which means looser bounds. S15 then had a held-out err rate of 0.150. The paper never mentions α_{d1}, the block bound, or that the "confirmatory" Q1 block inherits the evaluation-stage state. PROTOCOL §9 lists "α_{d1} per site" as a planned macro. There is **no α_{d1} macro** in numbers.tex (grep count 0, MEASURED).

**T8. Site heterogeneity (not addressed; SHOULD-10).** All SAC held-out shortfall days are at **S15** (4/60 at κ 1.2 and 1.0; 2/60 at κ 0.8; 0 elsewhere; `analysis/tables/q1_heldout_sites.csv`). MEASURED: one-sided 95% CP UB for 4/60 = 0.146 > α. So at S15 alone "≤ α" could not be claimed. The pooled result rests on the three other sites with k = 0. Two of those three have ~94% forced steps, so k = 0 there is close to mechanical. LOSO "no flip" (results.tex:18) is true but hides this. Add one sentence with the per-site k_s/n_s. S13 dropped under rule (a): see T2.

**T9. "Forced steps" explanation: correlational, not causal (MUST-1 plus SHOULD-11).** Nothing in the design varies the reserve horizon, bound granularity or battery. The site-level pattern (S06/S08 ~94% forced, S12 6.5%) is confounded with reconstruction quality (T1). No per-site fuel table exists to check whether low-forced S12 is also cheap: that is UNVERIFIED, since q2 tables are pooled. The modal value 273 = 288 − 15 at every κ, site set and stage (EXPLORATORY.md:10-40) is a structural ceiling. The paper should say what fixes the 15 unforced steps (e.g. the last steps of the day, where R* relaxes to s_min) so that readers do not read it as a code artefact. Finally, the certificate arms are roughly bimodal: at evaluation κ 1.2, SAC has median 0 and p90 273. "Most steps of most days" hides that bimodality.

**T10. LF/CC baseline fairness (understated; SHOULD-3, SHOULD-12).** (a) Q2's comparator LF is dominated by CC, which is cheaper and safer at κ ≥ 0.8 (Table II). The paper should say that the pre-registered comparator is not the strongest unshielded rule; the conclusion is unaffected. (b) The Q3 comparator is tuned asymmetrically. c is fixed, tuned on 31 May days with in-sample SAC seeds and a 5-run union. The certificate gets online ACI adaptation and full-calibration out-of-fold levels. This is disclosed only as "in-sample vs out-of-fold" (limitations.tex:10-11). The intro calls it "a fair re-implementation … calibrated on the same days" (intro.tex:12-13). It was calibrated on a 31-day subset, so "fair" and "same days" overstate. (c) The predecessor's full-window forecast-free shield (ffref), a pre-registered secondary arm (setup.tex:26), is **never reported**. Held-out, it matches the certificate's safety at κ 1.0/0.8 (Δr −0.0015, −0.0008) at similar fuel (ΔF = F_cert − F_ffref = −2.88, −2.06 L), and costs 8.8 L less at κ 1.2 (EXPLORATORY.md:51-57). At evaluation κ 1.2 it gave "'only where' refuted" (EXPLORATORY.md:113). Readers will ask exactly this: what do the forecast and ACI add over a forecast-free full-window shield? (SHOULD-12.)

**T11. Q1 partly mechanical (SHOULD-11).** With F forced on 65–92% of steps, Q1 support and the Q2 failure are two faces of one conservatism. The informative soundness evidence is the never-on/random stress arms with 0 covered-day shortfalls (RESULTS.md:56). That evidence should be stated as the core of "sound". Also, MPC Q1 uses one run per day (runs_in_union = 1, `q1_eval.csv`) while SAC uses a union of 20, so the two classes are not equally strict (COULD-4).

---

## 3. Statistical soundness

- **Effective-n CP (MEASURED, correct).** I reproduced every Q1 bound with scipy beta quantiles on (k/DEFF, n/DEFF): 4/263 gives [0.0025, 0.0489]; 2/263 gives 0.0373; 0/263 gives 0.0242; pool 2, 3, 1/496 give 0.0199, 0.0231, 0.0165; evaluation MPC 0/56 gives 0.1037 > α, so inconclusive by design. All identical to RESULTS.md:41-52.
- **DEFF floor (correct, conservative).** DEFF(m = 263/4, φ = 0.371) = 2.1511 (MEASURED, AR(1) block formula). φ̂_dev of err is 0.08–0.09 (`phi_dev_eval.csv`), so the 0.371 floor binds and is conservative. The paper should say the floor binds (COULD-5). Independence across sites and across the 20-run union is assumed; this is not stated.
- **Bootstrap over SAC seeds.** This is a two-way bootstrap over 10 seeds × 7-day blocks. With 10 seed clusters the seed component is coarse, but irrelevant for Q2: every interval lies 9–25 L above 0. It matters for the descriptive classifier. At κ 1.0, unshielded SAC ΔLF −0.286 [−0.470, −0.091] sits near 0, and with 10 seeds and no start cost (T3) "certificate costly" there is fragile. Say "descriptive" next to the classifier labels (COULD-6). Whether blocks are site-stratified is UNVERIFIED.
- **Holm (Q2) and Bonferroni (Q3).** Applied as pre-registered (Holm over 8; 1 − 0.05/4). All Holm p = 1.0000, so Holm is moot. The Q3 LB of Δr ≥ 0.036 at every κ is robust. OK.
- **Refuted Q2 vs "demonstrably above LF".** RESULTS.md:141 defines *refuted* as "neither class Holm-significant below LF" and reports "demonstrably above LF (lower bound > 0)" beside it. The paper merges the two in one sentence (results.tex:46-48), and the bold answer ("burned less fuel … refuted") is the refutation reading. Both hold, so nothing is wrong. Still, the text should name the two readings separately: "refuted (no class significantly below LF); in addition every 95% interval lies above 0 (demonstrably above LF, reported beside the decision)" (SHOULD-13). The family-wise rates in limitations.tex:12-15 come from power.py at the *planned* n = 287 (numbers.tex:405-406 comments), not the realised 263. Say so (COULD-7).
- **ACI err above α.** The primary pooled err rate is 0.106 at α = 0.10, CP 0.072–0.150 (RESULTS.md:83), and S15 is 0.150. This is consistent with the long-run guarantee, but it should be noted once beside α_{d1} (T7).

---

## 4. Figures and tables (rendered with pdftoppm at 110 dpi, /tmp/rt/p-1..7.png; read visually)

- All 5 figures and 4 tables are legible at print size. Fig. 6 is hatched and Fig. 1 uses distinct markers, so both read in grayscale. Captions carry source files and the Renewvia CC BY-SA 4.0 attribution (condition 8).
- Consistency: every plotted value I spot-checked matches the macros and CSVs. Fig. 1a ratios: cert 3.95/3.76/3.75/3.16, F 43.69/7.62 = 5.73. Fig. 1b: cert UB ≈ 0.035, rollout 0.395/0.236/0.441/0.460. Fig. 5: Δr/ΔF held-out points match Table IV. Figure PNGs were regenerated by `make all` in a clean copy and are **byte-identical** (MEASURED).
- Fig. 1a caption "near the always-on fallback": see R3 (SHOULD-4).
- Fig. 2 (pipeline, p-3): the edge labels "action" and "state" overlap the box borders (COULD-8).
- Fig. 5: the margin m is drawn as short thick bars at ΔF ≈ 0.2–0.4 on the floor of the plot. They are hard to relate to the points at ΔF 6–17. Consider a shaded band or an inset (COULD-9).
- Protocol §9 planned a teaser site-day trace, a Q1 err-by-month panel and a Q4 q_δ-over-time figure. None is present. This is not binding, but the changes are undisclosed (COULD-10).
- Table IV: the κ ≥ 1 decision text is hard-coded (COULD-2).
- References: every bib entry prints internal provenance such as ", opened: full." / "opened: abstract." (p-7, refs [1]–[23]). Remove these from refs.bib or the .bst output (SHOULD-14).
- Hard-coded design numerals that are not macros: 4 h (limitations.tex:10; setup.tex:16-17), 5% (limitations.tex:11), 24 h (limitations.tex:17), 30 days (limitations.tex:18-19), 9-minute (method.tex:56), 15-min-logged (results.tex:156), "eight"/8-site. These are protocol and design constants, each traceable to PROTOCOL.md or POWER.md (several cite the line), not result numbers. **No RED raised.** Main.tex:3 says design constants are `des*` macros, so convert them (SHOULD-15).

---

## 5. Reproducibility statements

- **`make all` (MEASURED).** I ran it on a `git archive HEAD` copy in /tmp with the local `heldout/` cache: exit 0 in 45 s. `numbers.tex` was identical except its header timestamp/commit line (the commit field is blank outside a git repo). Every `analysis/tables/*.csv` and every figure PNG was byte-identical, and `pdftotext` of the rebuilt PDF was identical. This closes the earlier MAJOR (audit/P4_reproducibility.md). **However, with `heldout/` as it is in git (README only), `analysis/analyse.py` fails:** `FileNotFoundError: … heldout/sites_heldout_v3.pkl` (analyse.py:56; `.gitignore:4` ignores `heldout/*.pkl`). So the statement "raw run records and the analysis that generates every number" (main.tex:73-74) is **false for a reader who clones the repo** (MUST-4). The Makefile `figures` target ends in `; true` (Makefile:16), so a failing figure script would not stop `make all` (COULD-11). The paper never names `make all` (COULD-12).
- **Code link.** `https://github.com/CAN-Aidoo/minigrid-shield-2` returned HTTP 200 from this workspace, and `git ls-remote` shows HEAD = c68b19a (MEASURED). Public visibility from outside the proxy is UNVERIFIED. The URL breaks at a hyphen across columns on p-6/7 ("…/CAN" / "-Aidoo/…"), so readers may drop or double the hyphen (COULD-13).
- **Data licence (CC BY-SA 4.0).** The paper attributes the data correctly (main.tex:72, captions). But `README.md:21` says "Code MIT. Paper, figures and data CC BY 4.0." The Renewvia data are CC BY-SA 4.0 (share-alike), so figures and run records derived from them cannot be relicensed CC BY 4.0. `LICENSE` still has "Copyright (c) <year> <author>" placeholders, and `README.md:15` has a "<hash>" placeholder. The open AMBER (ALERTS 2026-12-24 charter-steward, "CC BY-SA share-alike conflicts with Charter item 1") is unresolved in the release files (MUST-5). Good: `data/raw` and the private site-code map are untracked, so no raw telemetry is redistributed.
- **AI-use statement.** The AI-use statement matches the author's standard form word for word: author responsibility, "assistive tool for [tasks]", "It is not an author". The task list is specific. OK.
- **Archival DOI.** "will be added at release". Fine for G3, required for G4.

---

## 6. Ranked action list

### MUST (block G3)
1. **Exploratory causal claims (B4, I1, C4).** results.tex:139-140: replace the bold with "In an exploratory analysis, the certificate forced the generator-on fallback on most steps of most held-out days. We attribute the cost to the reserve being held until the day's end (an inference; no arm varied it)." intro.tex:16-18: replace "But to guarantee this it kept the generator running for most of each day, so" with "But in an exploratory analysis it forced the always-on fallback on most held-out steps, and". intro.tex:32-33: change "forces" to "forced, on the held-out stage,". Owner: paper-writer.
2. **Rollout "exceeded α" (R1).** results.tex:112-114: rewrite as "In a secondary analysis, the rollout shield's held-out shortfall-day rate, as a union over the 20 SAC runs, was 0.236–0.460 (its c was tuned on a union over 5 calibration policies on 31 calibration days). Per run, the rate was <per-run macros>." Fig. 1 caption (main.tex:58): change "the rollout shield does not" to "the rollout shield's union rate does not (secondary)". The statistician adds the per-run share macros (RollASRunDays / (20·NSiteDays)).
3. **"Simulated" on every fuel number (A3, K2; PROTOCOL §9).** main.tex:47 "certified fuel was" becomes "simulated certified fuel was". Apply the same change at conclusion.tex:3, results.tex:46 and results.tex:172-173, in the Table II caption ("mean simulated fuel") and in the Fig. 1a axis/caption.
4. **Data and Code Availability is false for a fresh clone (§5).** Either release `heldout/sites_heldout_v3.pkl` (CC BY-SA 4.0) and say so, or make `analyse.py` skip only the rule-(a) sensitivity when the cache is absent, with a printed notice. Then reword main.tex:73-74 to "…and the analysis that regenerates every number (`make all`; the censoring sensitivity also needs the held-out cache, rebuilt by `make experiments` from the Renewvia download)". Owner: statistician, release-manager.
5. **Licence conflict (§5).** README.md:21 should read "Code MIT. Paper text CC BY 4.0. Figures, run records and any derived data CC BY-SA 4.0 (Renewvia share-alike)." Fill the LICENSE year/author and the README hash. Add "Run records: CC BY-SA 4.0" at main.tex:73. The charter-steward rules on the open AMBER. Owner: release-manager.
6. **Secondary prefix (PROTOCOL §9).** Prefix with "In a secondary analysis": the pool test (results.tex:16), the rollout-rate sentence (covered in item 2) and the Q3 secondary contrasts (results.tex:114-115).

### SHOULD (15)
1. Abstract A5: "…on most steps of most held-out days".
2. Abstract A6: "Validation level: simulation on measured data (no field test)."
3. results.tex:61-62: replace "The fuel gap is therefore the price of that safety, not waste against an equally safe rule" with "Part of the fuel gap buys safety; whether an equally safe rule is cheaper was not tested, and cycle charging was both cheaper and safer than LF." (T10a)
4. Fig. 1 caption and results.tex:150-151: "between LF and the always-on fallback, closest to it at κ_low".
5. Limitations: add reconstruction magnitude (recon_uplift S06 0.68, S08 0.73, needing new macros) and note that these are the ~94%-forced sites (T1).
6. Limitations: note that rule (a) removes 3 of the 4 held-out SAC shortfall days and all S13 days (T2).
7. Limitations: the fuel model has no start cost, unshielded SAC makes 6–15 starts per day, and the idle fuel term is assumed (T3).
8. Mark MPC κ 1.2/1.0 entries in Tables I and III and in Fig. 4 with a dagger: "†S12 over 5% time-limit flag (PROTOCOL 5.6)" (T4).
9. Report α_{d1} per site (new macros) and the block bound; state that there is no ACI reset at the held-out start (T7).
10. Q1 text: add per-site k_s/n_s; every SAC shortfall day was at S15 (4/60, UB 0.146), with new macros (T8).
11. Q4 text: report the bimodality (evaluation κ 1.2 median 0) and the 273 = P − 15 ceiling with its cause. State that Q1 soundness rests on the stress arms (T9, T11).
12. Report the ffref contrast (pre-registered secondary) in Q3 or Q4, one sentence plus macros (T10c). Soften "fair … calibrated on the same days" (intro.tex:12-13) to "re-implementation … tuned on the last 31 calibration days".
13. Q2 text: name "refuted" and "demonstrably above LF" as two separate readings (§3).
14. refs.bib: remove the "opened: full/abstract" notes from the printed references.
15. Convert the hard-coded design constants (4 h, 5%, 24 h, 30 days, 15-min, 9-minute) to `des*` macros.

### COULD (13 items)
1. Soften "no bootstrap or multiplicity choice". 2. Use the Q3 decision macro in Table IV. 3. Name the held-out code commit f8c8a76 in Setup. 4. Note that MPC Q1 is one run, not a union of 20. 5. Say that the φ floor binds (φ̂ 0.08–0.09). 6. Mark the classifier labels "descriptive". 7. Family-wise rates are at the planned n = 287. 8. Fix the Fig. 2 label overlap. 9. Make the Fig. 5 margin a band. 10. Note the changes from the planned figure set. 11. Drop `; true` from the Makefile figures target. 12. Name `make all` in the paper. 13. Stop the URL from breaking at the hyphen.

## Alerts
None raised. There is no fabrication, every result number traces to `numbers.tex`, and no claim contradicts RESULTS.md. The un-macroed design constants are protocol-traceable and go in the report (SHOULD-15), not in a RED.
