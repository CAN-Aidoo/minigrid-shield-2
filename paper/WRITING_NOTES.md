# Writing notes: claim -> source (paper-writer, draft 1, 2027-01-02)
Strength: CONF = pre-registered confirmatory (held-out); SEC = pre-registered secondary; EXPL = exploratory; DESC = descriptive/method.
This file also serves as paper/CLAIMS.md for draft 1.

## Abstract / teaser
- Q1 supported in every confirmatory cell; 0 covered-day shortfalls -> \qOne*HeldDec, \qOneHeldCoveredShortfalls; RESULTS.md:41-59 (CONF)
- certified fuel \qTwoHeldCertOverLFMin-\qTwoHeldCertOverLFMax x LF -> numbers.tex:258-259; RESULTS.md:154 (CONF)
- question refuted on cost -> \heldVerdict; RESULTS.md:10,18 (CONF)
- Q3 trade-off κ<1, no advantage within margin κ≥1 -> \qThree*HeldDec; RESULTS.md:174-177 (CONF)
- forced generator-on on most steps -> \forcedShareHeld*; EXPLORATORY.md:9-40 (EXPL, labelled)
- validation level sentence: brief wording "simulation on measured field data only" + charter wording "simulation on measured data" (G0 charter cond. 10, PROTOCOL.md:553-554)
- Fig. 1 -> figures/scripts/fig_teaser.py <- tables/q4_heldout_arms.csv (EXPL descriptive), q3_heldout_rates.csv (SEC)

## Introduction / related work
- learned dispatch can beat rules / not reliably -> nekoei2025shielded, guo2025autogrid, sage2025economic, costa2026study; lit/landscape.md Angle 5
- predecessor: fixed bound, synthetic, no fuel saving -> .lab/QUESTION.md "Context" (TODO-predecessor)
- Nekoei shield forecast-free, short-window, no PV -> lit/landscape.md Angle 1; sources.csv nekoei2025shielded quote
- salazar review names comparability + field validation -> landscape.md Angle 1
- Hussain cut, R* generalises it, not new -> PROTOCOL.md:511; theory/hussain_compare.md
- Looney/Vemula/Costilla/Stratigakos/Zhou/Huriot/Mandiwana/Angelopoulos descriptions -> landscape.md Angles 2-4, Closest works
- "adaptive-conformal reserves not new" -> PROTOCOL.md:512 (forbidden-claim list)

## Method
- plant constants -> design.tex (PROTOCOL.md:160-163); operating day, τ_A -> PROTOCOL.md:60-69
- bound, score, covered, ACI update, R5/R7 -> PROTOCOL.md:70-75, 284-289, 254-257; theory/P1_P2_sketch.md:23-29
- R* recursion -> theory/P1_P2_sketch.md:24-26; candidate ladder and C -> predecessor paper (/home/claude/minigrid-shield/paper/main.tex:135-157)
- P1(i) covered ⇒ no AS; AS ⇒ err -> theory/P1_P2_sketch.md:48-72; Prop 4.1 long-run only; Q1 rests on CP -> PROTOCOL.md:508-509
- rollout shield definition, W=d+1, c tuning -> PROTOCOL.md:295-302, 582-591
- "O(P) per step" -> inference from Eq. (3) window to day end (predecessor states O(H))

## Setup
- commits 8a4c5c1 (freeze), d7f7f62 (code), f8c8a76 (held-out code) -> PROTOCOL.md:666,675,678
- data pipeline, sites, splits -> PROTOCOL.md:148-176; n held-out -> \qOneHeldNPrimary, \qOneHeldNPool
- C1-C3 disclosure, 4 h battery not run -> PROTOCOL.md:162, 183-189, 614-623; G2 charter cond. 9 and line 131
- κ_low -> \heldKappaLow; rule PROTOCOL.md:197-203
- decision rules -> PROTOCOL.md:108-110, 118-124, 369-409
- validation suite passed except V9 at unused site -> PROTOCOL.md:675

## Results
- Q1 table -> numbers.tex:174-229 ; RESULTS.md:41-48 (CONF); figure fig_q1.py <- q1_eval.csv, q1_heldout.csv
- stress policies included in clause 2 -> RESULTS.md:56
- ACI err = miss rate -> \heldAciErrRate*, \heldMissRate*; RESULTS.md:83-84 (SEC)
- pool α 0.05 supported, UB range -> \qOneHeldPool*; RESULTS.md:49-52 (SEC)
- no LOSO flip -> RESULTS.md:41-52 column "LOSO flip" (SEC)
- "shortfall days rarer than err days" -> k (≤4) vs err rate \heldAciErrRateAlphaTen (inference from both; DESC)
- Q2 table -> numbers.tex:265-308; RESULTS.md:145-152 (CONF); all Holm p 1.0000; all CIs > 0 -> audit/heldout_reproducibility.md §6
- classifier labels -> RESULTS.md:156-159 (held-out), 325-328 (evaluation) (DESC)
- Q3 table -> numbers.tex:309-332; RESULTS.md:174-182 (CONF); decisions typed as words at κ≥1 ("only where stands") for width; macro \qThreeHeldKappaOneTwoDec etc. = '"only where" stands (no advantage detected)'
- rollout exceeded α held-out at every κ -> EXPLORATORY.md held-out rates (SEC)
- W=3d and α 0.05 contrasts same outcome -> EXPLORATORY.md:47-58 (SEC)
- label hides reason -> RESULTS.md:366; audit/P4_reproducibility.md Issue 7
- forced share/median -> numbers.tex:334-349 (EXPL); per-site pattern -> forced_steps_by_stage.csv (EXPL, no macro: NEEDED)
- certified arms near F; SAC≈MPC -> q4_heldout_arms.csv (EXPL), Q2 table
- three design features (i)-(iii) -> INFERENCE, marked as such; (ii) 15-min logging -> PROTOCOL.md:497 (C4)
- other bound types also costly, split misses > α -> tables/q4_heldout_bounds.csv (SEC; numbers NEEDED)
- stage comparison, MPC eval inconclusive by design -> RESULTS.md:195-224, 281; \qOneEvalKappaOneTwoMPCEffUB, \qOneEvalNMPC
- eval ratio -> \qTwoEvalCertOverLFMin/Max
- censoring (a) changes no decision -> RESULTS.md:138

## Limitations / deviations / audit notes
- threats -> PROTOCOL.md:491-512; D7 cross-day -> theory/P1_P2_sketch.md:315-324
- DV1-DV4, V9, held-out prep -> PROTOCOL.md:668-687
- held-out analysis code after data; R-g, R-h -> audit/heldout_reproducibility.md §6, Issue 2; RESULTS.md:226-229
- censoring approximation caveats -> RESULTS.md:90; audit §7, Issue 3
- MPC timeouts S12 κ 1.2, 1.0 flagged; not bit-reproducible -> RESULTS.md:162, 331; audit/P4_reproducibility.md Issue 4
- family-wise disclosure -> PROTOCOL.md:120 (numbers NEEDED)

## Kept typed numbers (grep check)
`grep -nE '[0-9]+\.[0-9]+' paper/sec/*.tex` hits only: "Sec.~2.3" (protocol section), "Prop.~4.1" (cited proposition), TikZ and
\tabcolsep lengths, and "CC BY-SA 4.0" (licence version). main.tex: "CC BY-SA 4.0" only. No result number is typed.
Typed integers that are protocol design facts are listed in NEEDED_NUMBERS.md.

## Spot checks (done 2027-01-02)
1. Q2 κ 0.8 SAC: paper \qTwoHeldKappaZeroEightSACDelta = 17.573 [15.677, 19.492]; RESULTS.md:149 same; audit recomputed Q2 means. PASS
2. Q1 κ 0.8 SAC: 2/263, eff UB 0.037; RESULTS.md:45 (0.0373); audit §5 recomputed 2/263, 0.0373. PASS
3. Forced share κ 1.2 held-out 64.8%; EXPLORATORY.md held-out row share 0.648; S12 held-out share 0.065/0.131 at κ 1.2/1.0 supports "few steps forced at κ ≥ 1". PASS

## Revision round 1 (2027-01-02, repo bab0090)
- design.tex removed from the build and deleted; every d* macro -> des* macro in numbers.tex (statistician status in NEEDED_NUMBERS.md).
- Typed protocol integers replaced with des* macros: desStepMin, desStepsPerDay, desDayStartH, desVintageStepH, desHorizonH, desDLow/High,
  desNSeeds, desNSACRuns, desBattH, desCensorH, desMPCStepMin, desMPCTimeLimit, desHolmTests, desBootBlock, desMPCEvalDays,
  desNValChecks, desConfPct.
- Kept typed (not computable per statistician): 4 h battery -> PROTOCOL.md:186-189, 618-620; 30-day clock-fix window ->
  PROTOCOL.md:461, 671; 5% SAC power target -> analysis/POWER.md §4. Also typed: 15-min logging (PROTOCOL.md:497, C4), dates,
  commit hashes, section numbers, "CC BY-SA 4.0".
- New claims -> macros:
  - Q2 unshielded SAC Δ^LF and CIs, give-back G -> qTwoHeld<K>SACUnsh*, qTwoHeld<K>SACG (tables/q2_heldout_classifier.csv) (DESC)
  - Table IV baselines (G2 charter cond. 9) -> qTwoHeld<K>{LF,CC}{Fuel,Unserved,ASRunDays,RunDays} (DESC)
  - LF 199/526 AS run-days at κ 1.2 vs certified SAC 22 run-days over 20 runs × 263 site-days -> qTwoHeldKappaOneTwoLFASRunDays,
    qThreeHeldKappaOneTwoCertASRunDays, qThreeHeldKappaOneTwoNSiteDays (DESC; different run counts stated in the text)
  - Q3 AS run-day counts -> qThreeHeld<K>{Cert,Roll}ASRunDays (CONF inputs)
  - rollout union rate range and CP lower bound -> qThreeHeldKappaOneZeroRollUnionRate (min), qThreeHeldKappaLowRollUnionRate (max),
    qThreeHeldKappaOneZeroRollUnionCPLo (min lower bound) (SEC)
  - forced shares per site, modal 273 -> forcedShareHeld<K>SACSite{Six,Eight,Twelve}, forcedModalHeldKappaOneTwoAll (EXPL; the
    modal value is 273 at every κ in numbers.tex, only κ 1.2 is cited)
  - bound-type err rates -> qFourHeldAlphaTen{Split,Const,Aci}ErrRate (SEC)
  - family-wise -> desFamOptB/AAlphaTenEight{Union,Indep} (PROTOCOL.md:120, 630)
  - censoring (a) drops -> censAHeldDroppedPrimary, censAHeldUsablePrimary, censAHeldDroppedSiteFifteen
  - MPC S12 time-limit shares -> mpcShareHeldKappa{OneTwo,OneZero}CertSiteTwelve
- Novelty (audit/novelty_P6.md): added refs.bib mudaheranwa2026safe and nekoei2026shielded (lit/sources.csv:48-49). All Nekoei
  citations now nekoei2026shielded (arXiv entry left in refs.bib, uncited). Related work cites Mudaheranwa (methodology without data,
  held-out test, closed-form certificate or rollout comparison) and states that shielded dispatch on real microgrid data is not new;
  the claim is the combination. No "first" claim in the text.
- Build: 0 errors, 0 overfull boxes, undefined citations only the five TODO- keys; 7 pages including references.
- Grep `[0-9]+\.[0-9]+` in sec/*.tex and main.tex: only "Sec.~2.3", "Prop.~4.1", TikZ and tabcolsep lengths, "CC BY-SA 4.0".

## Revision round 2 (2027-01-02, P6 red team; details in REVISION_P6.md)
- New claims -> macros: S15 concentration qOneHeld<K>SACSiteFifteen{k,n,EffUB} + aciHeldAlphaTenSiteFifteenErrRate (EXPL);
  α_{d1} aciHeldAlphaTen{SiteSix,SiteFifteen,SiteEight}AlphaDOne (SEC); φ̂ evalPhiDev; PV uplift pvUplift{SiteSix,SiteEight,SiteTwelve}
  and Spearman forcedUpliftRho{Held,Eval}<K> (EXPL, n = 4 sites); ffref contrast qThree{Held,Eval}<K>Ffref* (SEC, RESULTS.md);
  MPC flags mpcFlagHeld<K>Cert, mpcFlagEval*; start cost desFuelStartCost; idle desFuelIdle; censoring (a)
  censAHeldDropped{Primary,SiteFifteen,SiteThirteen}, censAHeldKappaOneTwoSACk; family-wise at planned n (power.py).
- "CC cheaper and safer than LF at κ ≥ 1" -> Table III macros (κ 1.2: 6.922 < 7.622 L, 75 < 199 AS; κ 1.0: 6.853 < 7.117, 103 < 200).
- "per run, rollout rates near or below α at κ ≥ 0.8" -> RollASRunDays / (desNSACRuns × NSiteDays): 553/5260, 346/5260, 581/5260 (inference from macros, no per-run macro).
- "ffref: no safety gain at κ 1.0, 0.8, small fuel saving; κ 1.2 safer at fuel cost" -> qThreeHeld<K>Ffref{CertASRunDays,ASRunDays,DeltaF}.
- α_{d1} > α ⇒ narrower bounds: from the ACI rule q_δ = quantile(1 − α_δ) (PROTOCOL.md:285-287).
- Citation keys swapped per audit/citation_map.md; renewvia2026licence merged into selby2026highfrequency.
- Build: 0 errors, 0 undefined citations or references, 0 overfull; 8 pages including references.
- Grep `[0-9]+\.[0-9]+` in sec/*.tex, main.tex: only "Sec.~2.3", "Prop.~4.1", TikZ/tabcolsep lengths, "CC BY(-SA) 4.0".

## G3 charter fixes (R1-R4, 2027-01-02)
- R1: per-cell false-refutation desFamOptBAlphaTenCellMarkov; P(Q1 overall supported | α/2) desSupportAlphaTenAllEight{Indep,Identical} (PROTOCOL.md:120, 630; power.py 3b, planned n).
- R2: pilot counts pilotRollNeverOnAS{Four,Two}HDThree / pilotRollNeverOnDays*: never-on (ROLL_GENOFF arm) inside the untuned rollout shield, κ 0.4, d 3, AS site-days over 846 calibration site-days, sizing robust_p999 (4 h) vs robust_p999_2h (results/pilot/fuel_variance.csv, section as_summary). Q3 at κ_low stated as conditional on this sizing.
- R3: abstract uses "inconclusive / trade-off"; Q1 "forced" point labelled exploratory and hedged ("may be partly mechanical"); Table III caption no longer cites an internal charter item.
- REVISION_P6.md MUST-5 updated to the final licence split. Title unchanged (author deciding).
