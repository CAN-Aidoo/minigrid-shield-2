# Citation audit, paper P6 (citation-verifier, 2027-01-02)

Verdict: FIXES NEEDED. No non-existent work and no unsupported citation found. arXiv text was read through alphaXiv; other pages through WebFetch (some are stored copies).

- 23 cited keys: metadata matches or is now fixed for all. Support: 19 full, 4 partial (guo2025autogrid, sage2025economic, hussain2018proactive, nekoei2026shielded).
- The tree had moved past commit 80484bc (now 23ea89e); this table follows the current files. `nekoei2025shielded` is now uncited (arXiv record checked, metadata matches).
- 5 new keys: Holm and Politis-Romano have no DOI that I could find; none was made up.
- Bibliography defect fixed: `note = {opened: ...}` was printing in the reference list (paper/main.bbl); renamed to `annote`. Rebuild the PDF.

| key | opened URL | metadata OK? | claim supported? (quote) | action |
|---|---|---|---|---|
| nekoei2026shielded | https://rlj.cs.umass.edu/2026/papers/Paper88.pdf | yes; no DOI or pages listed | partial (related.tex:3): "We use real data gathered from remote microgrids over one year." but tests use 10-day periods Feb-Nov. Other uses full: "over a 9-minute period" | writer: say "use a year of real data" |
| mudaheranwa2026safe | https://www.preprints.org/manuscript/202610.1717 | yes | full: "proposes a methodology, not a set of results"; "Soft actor-critic with Lagrange multipliers (SAC-Lag) is the primary algorithm" | none |
| nekoei2025code | https://github.com/chandar-lab/SCU_RL_MicroGrid | yes (commit 73240107 not checked) | full: "the shielded controller unit approach (described in the paper) has been used"; recoverability shield in env/microgrid_controller.py | none |
| guo2025autogrid | https://arxiv.org/abs/2509.03666 | yes | partial: "Our reinforcement learning (RL) model outperformed both on cost" (grid-connected; baseline is not load-following) | writer: soften "such rules" (intro.tex:3) |
| sage2025economic | https://arxiv.org/abs/2504.04326 | yes | partial: "SAC fails to learn a useful policy" (grid-connected; demonstrations then beat the price rule) | writer: same sentence (intro.tex:4) |
| costa2026study | https://www.mdpi.com/1996-1073/19/18/4404 | yes; DOI was missing | full: "with M3 performing comparably but with more frequent generator starts" | DOI added |
| gibbs2021adaptive | https://arxiv.org/abs/2106.00170 | yes | full: "provably achieves the desired coverage frequency over long-time intervals"; Prop. 4.1 exists | none |
| selby2026highfrequency | https://zenodo.org/records/22149102 | author abbreviated | full: "operational dataset from 24 community solar mini-grids in Kenya and Nigeria." | author: Nicholas Selby |
| renewvia2026repo | https://github.com/Renewvia-Energy/minigrid-dataset | yes (commit dbd2eb22 not checked) | full: "site generation telemetry". README now says 23 sites, 2018-2025; sources.csv quotes 16 sites for the VRM file | none; check the pinned commit |
| renewvia2026licence | https://zenodo.org/records/22149102 | no: author was the record page | full: "Creative Commons Attribution Share Alike 4.0 International" | author: Selby, Nicholas, as the record states; merge suggested |
| kim2026backup | https://arxiv.org/abs/2604.02401 | yes | full: "MPS is a special case of gatekeeper" | none |
| salazar2027physics | https://arxiv.org/abs/2612.34338 | yes | full: "comparability of safety claims, reproducibility, lifecycle effects, and the lack of hardware and field validation" | now @article |
| liu2025approximate | https://arxiv.org/abs/2510.20040 | yes | full: "constraint-tightening approach combined with a projection layer" | none |
| hussain2018proactive | https://api.crossref.org/works/10.1109/ACCESS.2018.2883418 ; abstract at https://openaccess.library.uitm.edu.my/Record/doaj-f3b2f04b0d364f6f9967353b6a56bcdc/Description | yes | partial: "survivability of critical loads for n intervals after the occurrence of an event." "Without crediting generators" UNVERIFIED (full text not opened) | human: check Eq. 13 at https://ieeexplore.ieee.org/document/8546726/ |
| looney2026readiness | https://arxiv.org/abs/2610.40078 | yes | full: "computed offline and represented through a time-varying battery-energy boundary"; "simulations use hourly data" | none |
| vemula2026adaptive | https://arxiv.org/abs/2611.34779 | yes | full: "PPO outputs an aggregate power fraction and a reserve multiplier." | none |
| costilla2026adaptive | https://arxiv.org/abs/2610.16075 | yes | full: "Adaptive Conformal Inference targets the frequency of insufficient reserve" | none |
| stratigakos2026decision | https://arxiv.org/abs/2606.02081 | yes | full: "calibrating the set-size threshold directly against operational violations" | none |
| angelopoulos2023conformal | https://arxiv.org/abs/2307.16895 | yes | full: "build upon ideas from conformal prediction and control theory" | none |
| zhou2026adaptive | https://arxiv.org/abs/2609.23280 | yes | full: "integrates the resulting uncertainty sets into a probabilistic control barrier function formulation" | none |
| huriot2026safe | https://arxiv.org/abs/2604.18482 | yes | full: "safety filters with adaptive conformal inference." | none |
| zhou2026finite | https://arxiv.org/abs/2609.28182 | yes | full: "use exact binomial inference to certify the corresponding unsafe operation probability." | none |
| mandiwana2026conformal | https://arxiv.org/abs/2612.04611 | yes | full: "predict 1-hour-ahead GHI at 12 rural locations." | sources.csv quote (0.8050) differs from current abstract; not used in paper |
| aidoo2026reserve | https://api.crossref.org/works/10.31224/9162 | yes | full: "Sound in Simulation, Costly at Realistic Forecast Error"; fixed bound checked in the local predecessor source: "for one fixed bound sequence" | new |
| haarnoja2018sac | https://proceedings.mlr.press/v80/haarnoja18b.html | yes; DOI is the arXiv version's | full: "propose soft actor-critic, an off-policy actor-critic deep RL algorithm" | new |
| clopper1934confidence | https://api.crossref.org/works/10.1093/biomet/26.4.404 | yes | title only: "Confidence or Fiducial Limits Illustrated in the Case of the Binomial" | new |
| politis1992circular | https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data ; https://mathweb.ucsd.edu/~politis/impactBOOT.pdf | yes; no DOI found | secondary description: "the circular bootstrap of Politis and Romano (1992b)"; chapter not opened | new |
| holm1979sequential | https://api.openalex.org/works?search=simple%20sequentially%20rejective%20multiple%20test%20procedure | yes; no DOI listed | title only: "Simple Sequentially Rejective Multiple Test Procedure" | new |
