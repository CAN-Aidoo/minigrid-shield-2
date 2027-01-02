# Preprint checklist (engrXiv). The author submits; nothing here has been sent.

## Licence finding (pages opened 2027-01-02, stored copies)
- https://engrxiv.org/about, author agreement: "I understand that my article will be assigned a CC BY Attribution 4.0 International license." No other option is listed there.
- https://engrxiv.org/faq: "by default it is assigned a CC BY Attribution 4.0 International license." Nothing on third-party or differently licensed figures.
- https://engrxiv.org/about/submissions: no licence options and no third-party content rule. **The copy retrieved (stored 2027-01-01) also says the server is not accepting submissions at this time.**
- https://creativecommons.org/faq/: a collection may be licensed as a whole under BY while BY-SA items in it stay BY-SA; "it is important to prominently mark any third party material you incorporate into your work" (the latter sentence is in its fair-use passage).

**Conclusion: UNCONFIRMED.** Nothing read forbids a CC BY 4.0 paper that carries clearly marked CC BY-SA 4.0 figures, but engrXiv does not state that it allows it. This holds if the figures and tables are separate material included in the paper, not something the CC BY licence relicenses. This is not legal advice.

## Before submitting
- [ ] Check in a browser that engrXiv is accepting submissions. If not, wait or choose another server (TechRxiv rules were not opened).
- [ ] Email info@engrxiv.org (draft below) and keep the reply.
- [ ] Confirm page 8 statement: paper text CC BY 4.0; figures and tables derived from Renewvia data CC BY-SA 4.0. Not every figure caption carries the notice; consider asking the writer to add it.
- [ ] G4 approved; outside reader comments answered; Hussain et al. Eq. (13) checked.
- [ ] Repository public at the link printed in the paper.
- [ ] Paper 1 (10.31224/9162): cited and overlap checked (see .lab/gates/venue.md, section 1a).
- [ ] Read the engrXiv AI policy; posting is effectively permanent.

Draft query (author sends):
> My engineering preprint would be posted under CC BY 4.0. Its figures and tables derived from a CC BY-SA 4.0 dataset are marked as CC BY-SA 4.0 and excluded from the CC BY licence. Is this acceptable on engrXiv, and how should it be indicated?

## Fields
- File: paper/main.pdf
- Title: Sound but Costly: A Pre-Registered Simulation Test of an Adaptive-Conformal Reserve Certificate for Learned Minigrid Dispatch on Measured Data
- Author: Clement Aidoo, CANLABS, Accra, Ghana; clement.aidoo@canlabs.org; ORCID 0009-0005-6893-2677
- Subject: Electrical Engineering / Power and Energy (pick the nearest offered)
- Keywords: minigrid; safe reinforcement learning; shielding; adaptive conformal inference; battery reserve; diesel generator; pre-registration; negative result
- Licence: CC BY 4.0, with the note: "Figures and tables derived from the Renewvia data are licensed CC BY-SA 4.0."
- Data and code: https://github.com/CAN-Aidoo/minigrid-shield-2 (archive DOI: TBD (author uploads))
- Competing interests and funding: none (confirm)
- AI use: as in the paper's AI-Use Statement, word for word.

### Plain-text abstract
A learned dispatcher for an off-grid PV-battery-diesel minigrid can shed load that an earlier generator start would have served. We test, under a protocol frozen before any scored run, a closed-form battery-reserve certificate driven by re-issued day-ahead forecasts whose error bound is hour-varying and set each day by adaptive conformal inference (ACI). Measured load and PV reconstructed from measurement at four Renewvia sites drive a simulated battery-diesel plant at four generator sizes kappa, with a soft actor-critic (SAC) dispatcher and a certainty-equivalent MPC as inner policies. On the held-out (confirmatory) stage the certificate kept the day-level avoidable-shortfall rate at or below its target alpha: the coverage question was supported in every pre-registered cell, with 0 shortfalls on days inside the issued bounds. But neither certified policy burned less simulated fuel than load-following at any kappa: simulated certified fuel was 3.14-3.95 times load-following's, so the approved question is refuted on cost. Against a short-window rollout shield the certificate had far fewer shortfall days but burned more simulated fuel: inconclusive / trade-off below kappa = 1, and no advantage within the fuel margin at kappa >= 1. In an exploratory analysis, the certificate forced the generator-on fallback on most steps of most held-out days. Validation level: simulation on measured field data only (no field test).

## After posting
Give the DOI to the Director; add it to README, CITATION.cff and the Zenodo "is supplement to" field.
