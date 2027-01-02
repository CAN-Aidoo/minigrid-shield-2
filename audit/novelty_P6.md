# P6 novelty re-check before G3 (novelty-analyst, 2027-01-02)

Scope: searches for work posted since the P0 scan (2026-12-24) and for older work the scan missed, that already makes one of the
four contributions in `paper/sec/intro.tex:24-34`. Draft read: `paper/main.tex`, `paper/sec/intro.tex`, `related.tex`,
`conclusion.tex`; `lit/landscape.md`, `lit/sources.csv`, `.lab/QUESTION.md`.

## Verdicts per contribution bullet

| Bullet (intro.tex) | Verdict | Basis |
|---|---|---|
| Q1: held-out test of a closed-form reserve certificate with an hour-varying window-level ACI bound on measured data (l.25-27) | NEAR-NEIGHBOUR | Mudaheranwa et al. (preprints 202610.1717) propose adaptive-conformal forecasts + an MPC shield + a battery critical-load reserve for SSA microgrids, but as a methodology proposal with no results and no closed-form certificate. Not cited: AMBER. Cited neighbours (costilla, vemula, looney, zhou2026finite) unchanged. |
| Q2: pre-registered fuel test, certified SAC/MPC never below LF; refuted on cost (l.28-29) | NOVEL | No opened work reports a pre-registered (or any) negative cost result for a safety shield/certificate in energy dispatch. Mudaheranwa states hypotheses in advance but has no results. |
| Q3: matched comparison with a Nekoei-style rollout shield across κ (l.30-31) | NOVEL | Nekoei et al. is now published (RLJ 2026); no opened work compares against it. Mudaheranwa cites Nekoei but runs no comparison. |
| Q4: exploratory evidence on where the cost comes from (l.32-33) | NOVEL (as stated; exploratory, no priority claim) | Nothing found that analyses fallback frequency of a reserve certificate. |
| Area: shielded RL/MPC dispatcher evaluated on measured microgrid data | NEAR-NEIGHBOUR (already cited) | Nekoei et al. (RLJ 2026) use real data from remote microgrids over one year. The draft claims only the combination (related.tex, last paragraph), which still holds; do not claim "first shielded dispatcher on measured data". |

No SCOOPED finding; no RED alert.

## Works opened this session

1. **Mudaheranwa, Gali, Masengo, "Safe Reinforcement Learning for Energy Management of EV-Integrated Renewable Microgrids in
   Sub-Saharan Africa: A Methodology Proposal"**, Preprints.org, DOI 10.20944/preprints202610.1717.v1, posted 2026-10-19
   (missed by P0). Opened via WebFetch (landing page).
   Quotes: "This paper proposes a methodology, not a set of results, for a safe and data-efficient RL energy management system";
   "Quantile outputs are wrapped with an adaptive conformal procedure so that empirical coverage stays near its nominal level";
   "Layer 3 is an MPC shield that checks the proposal against a short-horizon, chance-constrained model".
   Difference: no results or data ("No data were generated"); SAC-Lag with a short-horizon chance-constrained MPC projection, not a
   closed-form whole-day reserve certificate; no held-out coverage test, no rollout-shield comparison (cites Nekoei, reports their
   24% fuel figure, baselines B1-B7 exclude it); EV-integrated system; no pre-registration of experiments (only a review protocol).
   Closest new neighbour: shows the same design space (ACI forecasts + shield + reserve, SSA minigrids) is being proposed; our paper
   is the first with a tested result among opened works.
2. **Nekoei, Blondin-Massé, Hassani, Chandar, Mai, "Shielded Controller Units for RL with Operational Constraints Applied to Remote
   Microgrids"**, Reinforcement Learning Journal 2026, https://rlj.cs.umass.edu/2026/papers/Paper88.pdf (published version of
   arXiv:2512.01046, already cited). Opened via WebFetch.
   Quote: "We demonstrate the effectiveness of SCUs on a remote microgrid optimization task with strict operational requirements."
   Data: "use real data gathered from remote microgrids over one year".
   Difference: no conformal or forecast-error bound, wind-genset system without PV, no whole-day reserve, no pre-registered cost test.
   Action: cite the RLJ version (same work).
3. **Nekoei et al., "Safe Reinforcement Learning for Remote Microgrid Optimization with Industrial Constraints"**, NeurIPS 2024
   workshop Tackling Climate Change with ML, https://neurips.cc/virtual/2024/100546. Opened via WebFetch (abstract page only).
   Quote: "shielded microgrid environment designed to ensure safe control". Difference: earlier workshop version of the same SCU
   line; superseded by item 2. Optional citation only.
4. **Beylunioğlu, Farrokhabadi, Kahou, "A Case for Forecast-Free Energy Management in Campus and AI Data Center Microgrids Using
   Online Convex Learning"**, arXiv:2612.40346, 2026-12-24. Opened via alphaXiv get_paper_content.
   Quote: "This study examines online convex learning (OCL), a lightweight feedback-based approach that does not require forecasts".
   Difference: grid-exchange minimisation (grid-connected), no shield, reserve certificate or safety guarantee. Distant; no citation needed.
5. **Saleheen, Wagner, Wang, "Ensuring reliability in 100% renewable microgrids: a scenario-based joint planning and operational
   design framework"**, arXiv:2605.17047. Opened via WebFetch. Quote: "co-optimizes the investment and operation of photovoltaic
   generation and battery energy storage". Difference: planning MILP, no conformal bound, no learned policy, synthetic PV. Distant.

UNVERIFIED: Rousse et al. 2026 (ÉTS Montréal repository), https://espace2.etsmtl.ca/33544/1/Rousse-D-2026-33544.pdf — bot-check page
blocked the fetch; topic unknown. A human should check it.

## Search log (2027-01-02)

| Tool | Query | Result |
|---|---|---|
| alphaXiv discover (recency) | conformal/ACI bounds for battery reserve certificate, minigrid/diesel, safe RL | 11, all known or distant |
| alphaXiv discover (after 2026-10-01) | safety shield for RL/MPC microgrid dispatch on measured data | 15, none relevant beyond salazar (cited) |
| alphaXiv discover (after 2026-09-01) | RL dispatch of diesel + battery in off-grid microgrid with safety layer | 15; opened 2612.40346 |
| alphaXiv discover (after 2026-06-01) | SCU / digital-twin rollout recovery shield comparisons | 12, none compares against Nekoei |
| alphaXiv discover | pre-registered negative result, cost of safety filters in energy dispatch | 15, none |
| alphaXiv discover (historical) | robust/probabilistic reserve in stand-alone PV-diesel-battery MPC | 14, none with conformal bound + shield |
| WebSearch | conformal battery reserve diesel off-grid microgrid RL safety | 10; opened RLJ Paper88, preprints 202610.1717, NeurIPS 2024 workshop |
| WebSearch | "adaptive conformal" reserve mini-grid/isolated microgrid diesel battery 2026 | 10; opened 2605.17047; Rousse 2026 blocked |

## References for related work (opened this session only)

```bibtex
@misc{mudaheranwa2026safe,
  author = {Emmanuel Mudaheranwa and Vijayakumar Gali and Gilbert Masengo},
  title = {Safe Reinforcement Learning for Energy Management of {EV}-Integrated Renewable Microgrids in {Sub-Saharan Africa}: A Methodology Proposal},
  year = {2026},
  howpublished = {Preprints.org, posted 19 October 2026},
  doi = {10.20944/preprints202610.1717.v1},
  url = {https://www.preprints.org/manuscript/202610.1717}
}
@article{nekoei2026shielded,
  author = {Hadi Nekoei and Alexandre Blondin-Massé and Rachid Hassani and Sarath Chandar and Vincent Mai},
  title = {Shielded Controller Units for {RL} with Operational Constraints Applied to Remote Microgrids},
  journal = {Reinforcement Learning Journal},
  year = {2026},
  url = {https://rlj.cs.umass.edu/2026/papers/Paper88.pdf}
}
```
(Volume/pages of the RLJ entry were not shown on the opened PDF page: UNVERIFIED; leave them out.)

Suggested wording for the paper-writer (related.tex, first paragraph): a methodology proposal pairs adaptive-conformal forecasts
with an MPC shield and a battery critical-load reserve for Sub-Saharan microgrids but reports no results \cite{mudaheranwa2026safe};
and replace or supplement `nekoei2025shielded` with the RLJ version.
