# Threshold Lineage Audit — STopTox → External Validation

**Purpose.** A reviewer asked us to state explicitly which hazard-classification thresholds were
used to label the external validation data. This document traces each of the six endpoints
through three layers and flags every discrepancy found, with the evidence for each.

1. **Layer 1 — Original STopTox paper.** Borba et al., *Environ Health Perspect* 2022;130(2):027012, Methods "Data Sets".
2. **Layer 2 — External validation manuscript**, Methods "Data Collection and Curation".
3. **Layer 3 — The data in this repository.**

Every number below regenerates from the workbooks by running:

```
python3 scripts/verify_thresholds.py
```

That script performs 37 named checks. 28 pass; the 9 that fail are the findings in Part 1, and
each finding below cites its check ID (e.g. `S3.dermal.labels_obey_lt_2000`).

**Evidence files**

| Role | Path |
|---|---|
| EV curated set + predictions (SI) | `data/Curated_compound_list_all_endpoints.xlsx` |
| Original STopTox training sets (SI tables S1–S7) | `data/Original STopTox Training Set/STopTox_Training_Set_All_Endpoints.xlsx` |
| ICE source exports + GHS boundary definitions (`Metadata` sheets) | `data/Original Integrated Chemical Environment (ICE) Datasets/*.xlsx` |
| Published Table 1 metrics | `results/StopTox External Validation Metric Calculation.xlsx` |

> **Correction to the first version of this report (§2.6).** The first pass quoted the acute
> inhalation boundary table printed in `acute_inhalation.xlsx` → `Metadata` as though it were
> authoritative UN GHS, and on that basis recommended Methods text giving a Category-4 gas bound of
> "≤ 5,000 ppm". **That recommendation is withdrawn.** ICE's printed table is not UN GHS — it
> deviates in two cells — and the correct Category-4 gas bound is **20,000 ppm**, as the reviewer
> states and as OECD TG 403 ¶30 confirms. §2.6 has been rebuilt against UN GHS, and §2.7 has been
> added to answer the reviewer's four points directly.

**Starting point: the analysis pipeline is sound.** Published Table 1 reproduces *exactly* from
the SI sheets when the `Included in StopTox Training Set?` flag is used to drop compounds — all
six endpoints, TP/FP/TN/FN to the unit (`S5.reproduces_table1.*`). The problems below are in the
**labels**, the **flags** and the **prose**, not in the arithmetic.

---

## Part 1 — Summary of discrepancies

Ranked by impact on the manuscript.

| # | Finding | Endpoint | Check ID | Severity |
|---|---|---|---|---|
| 1 | 7 of 11 skin-sensitization compounds flagged "not in training set" **are** in the training set (exact CASRN). Truly external n = 3, not 9. | Skin sens. | `S4.flags_correct.Skin_sensitization` | **Critical** |
| 2 | The single compound behind the acute-dermal column (Calcipotriol) **is** in the training set. Truly external n = 0. | Acute dermal | `S4.flags_correct.Acute_Dermal_Toxicity` | **Critical** |
| 3 | **All three stated inhalation thresholds are wrong.** Gases 2,500 ppm and vapours 10 mg/L are the Category-**3** bounds (Category 4 is 20,000 ppm and 20 mg/L); dusts/mists 20 mg/L is neither — it is the Category-4 *vapour* bound in the wrong row (dust/mist Category 4 is 5.0 mg/L). Confirmed against UN GHS and OECD TG 403 ¶30. | Acute inhal. | `S7.paper_thresholds_match_ghs_cat4` | **High** |
| 4 | The labels nonetheless follow **Category 1–4**, not the printed Category-3 numbers: styrene (12 mg/L) and 1,2,4-trimethylbenzene (18 mg/L) are both called toxic and both sit strictly between 10 and 20. | Acute inhal. | `S3.inhalation.labels_obey_stated_cutoffs` | **High** |
| 4b | ICE's own printed boundary table is also non-standard — gas Category 4 `≤ 5000 ppm` and vapour Category 1 `≤ 0.05 mg/L` — so it must not be cited as GHS. | Acute inhal. | `S7.ice_metadata_matches_un_ghs` | **Medium** |
| 4c | 7 of 15 inhalation LC50 values are not an unambiguous 4-hour value (8 h, 10 h, 1 h, 30 min, or no duration recorded), and the SI has no duration column. | Acute inhal. | `S7.duration_is_4h` | **High** |
| 4d | Censored values are read two ways: `>0.57` becomes NC (least-severe) while `>0.41` becomes Category 3 (most-severe). | Acute inhal. | `S7.censored_values_handled_consistently` | **Medium** |
| 4e | The SI's categories disagree with ICE's own GHS Classification records for isopropanol and ethanol (ICE Cat 4, SI NC). | Acute inhal. | `S7.si_category_matches_ice_record` | **Medium** |
| 5 | A GHS Category 3 compound (mean score 1.5–<2.3) is labeled an irritant although both papers state a >2.3 cut-off. | Skin irrit. | `S3.skin_irr.no_cat3_positives` | **High** |
| 6 | Corrosives are counted as positives in the EV set, but the original training data codes them as a **separate class** (`Call = 2`, n = 40) and the balanced modeling set (277+277) excludes them. | Skin irrit. | `S1.skin_irr.corrosives_separate` | **High** |
| 7 | Acute-dermal labels violate the stated `< 2000 mg/kg` rule: Fenchlorphos (LD50 = 2000) and Chloromethiuron (LD50 > 2150, GHS Cat 5) are called toxic; Chloromethiuron is labeled **0** in the training set. | Acute dermal | `S3.dermal.labels_obey_lt_2000` | **Medium** |
| 8 | The skin sensitization threshold (LLNA SI ≥ 3 / EC3) is stated in the original paper but **omitted entirely** from the EV manuscript. This is precisely what the reviewer is asking for. | Skin sens. | §2.1 | **Medium** |
| 9 | ICE exports in this repo report **version 4.1** (created 2024-07-25/29). The manuscript says **version 3.7.1**. | All | `S2.ice_version_matches_manuscript` | **Medium** |
| 10 | Provenance mismatch: the Methods describe an ICE-only workflow; 0/11 skin-sens rows and 1/15 acute-dermal rows cite ICE. | All | §3.2 | **Medium** |
| 11 | The original paper's inhalation class counts (345 toxic / 336 NC) are **transposed** relative to its own SI (336 toxic / 345 NC). | Acute inhal. | `S1.counts.acute_inhalation` | **Low** (original paper) |
| 12 | Nitric acid is flagged as in-training but is absent from Table S2; it was dropped from the metrics unnecessarily. | Acute inhal. | `S4.flags_correct.Acute_Inhalation_Toxicity` | **Low** |
| 13 | The SI `Stats` sheet reports plain accuracy over all rows including training compounds; `results/…Metric Calculation.xlsx` reports CCR over the external subset. Two different numbers ship for the same endpoints. | All | `S6.stats_is_plain_accuracy.*` | **Low** |

---

## Part 2 — Endpoint-by-endpoint lineage

### 2.1 Skin sensitization

**Original paper.** GHS via LLNA: "the presence of a dose that produces the stimulation index of
three (SI ≥ 3) was used as a threshold for a positive response… compounds without [an EC3] are
classified as nonsensitizers, whereas those with a reported dose are classified as sensitizers."

**EV manuscript.** "The mouse local lymph node assay (LLNA) provides a sensitizer or
nonsensitizer outcome for each substance tested." — **no threshold stated.**

**What the data shows.** The `Skin sensitization` sheet carries an `LLNA.EC3.MLLP` column, and
the SI ≥ 3 rule is fully recoverable from it (`S3.skin_sens.ec3_matches_call`):

- All 7 sensitizers carry a numeric EC3: 0.002, 0.07, 0.7, 2.2, 4.8, 7.4, 18 %.
- All 4 non-sensitizers read `Negative`, and three carry an explicit maximum stimulation index
  in the source note: o-Cresol **Max SI = 2.03**, Norbixin **1.27**, Rifamycin-SV **1.33** —
  all below 3.
- The GHS subcategory split is internally perfect (`S3.skin_sens.subcategory_split_at_2pct`):
  EC3 ≤ 2 % → 1A (0.002, 0.07, 0.7); EC3 > 2 % → 1B (2.2, 4.8, 7.4, 18).

**Verdict.** The threshold *was* applied and matches the original paper. The EV manuscript simply
fails to state it. **This is a text fix, not a data fix** — and it is the direct answer to the
reviewer's question for this endpoint.

**However**, see §3.1: 8 of these 11 compounds are in the original training set.

### 2.2 Skin irritation / corrosion

**Original paper.** "If the mean erythema/edema score is bigger than 2.3 and the effects are
reversible, the chemical is considered as an irritant. If the effect is irreversible and
corrosive reactions are present, the chemical is considered to be corrosive."

**EV manuscript.** Same wording ("erythema/edema score greater than 2.3 with reversible
effects"). The two papers agree with each other.

**What the data shows.** `DSICT.GHS.Sub` across the 15 rows: `1A` ×2, `1B` ×3, `1C` ×3, `2` ×5,
`3` ×1, `NC` ×1. **All 14 non-NC rows carry `DSICT.Call = 1`.** Two problems follow.

**(a) A GHS Category 3 compound is counted as an irritant.**
3-hydroxypyran-2-one (CAS 496-64-0) is `GHS.Sub = 3`, `Call = 1`. GHS Category 3 is the *mild
irritant* class — mean score **1.5 to < 2.3** — which does **not** satisfy the > 2.3 criterion
both manuscripts state. Its source is listed as `ChemIDPlus`, not ICE.

**(b) Corrosives are in the positive class, but the model's positive class excluded them.**
`Excel Table S6` (skin irritation training set, n = 1,012) uses a **three-valued** Call column:
`0` = 695, `1` = 277, `2` = 40 — matching the paper's "40 corrosives, 277 irritants, 695
nonirritants" exactly (`S1.skin_irr.corrosives_separate`). Spot-checked `Call = 2` members
(butyldimethylamine, dodecan-1-amine, 4-heptylphenol, 2,4-di-tert-butylphenol) are consistent
with corrosivity.

The original paper says it merged corrosives into irritants ("317 irritants vs. 695
nonirritants"), then reports the balanced set as **"554 compounds (277 irritants and 277
nonirritants)"**. Undersampling 695 down to a 317-member minority class gives 634, not 554.
554 = 277 + 277, so **the modeled positive class was the 277 non-corrosive irritants and the 40
corrosives were dropped.** The original paper's own text is internally inconsistent here.

Consequence: 8 of the 15 EV rows (6 of the 13 external ones) are GHS 1A/1B/1C corrosives being
scored against a model whose positive class was, on this evidence, irritants only.

### 2.3 Eye irritation / corrosion

**Original paper.** OECD TG 405; reversible within 21 d → irritant, irreversible → corrosive.
Final set 1,145 irritants / 2,400 nonirritants (binary; corrosives folded in).

**EV manuscript.** GHS Rev. 10 (2023); "reversible tissue damage… or irreversible physical decay
of vision within an observation period of 21 days", OECD TG 405.

**What the data shows.** `DEICT.GHS.Sub` = `1` ×7, `2A` ×3, `2B` ×3, `NC` ×2. Every non-NC row is
`Call = 1`, including **Category 2B** — which the ICE metadata sheet defines as "causes eye
irritation" (reversible within 7 days).

**Discordance evidence.** 1-Methylbenzene (toluene, CAS 108-88-3) is labeled **irritant (2B)** in
the EV set but appears in `Excel Table S4` with **`Call = 0` (non-irritant)**. The other 2B
compound present in the training set, 1-propoxy-2-propanol, has `Call = 1`. The original eye
training data is therefore *itself* inconsistent about 2B, so "2B = irritant" in the EV set is an
assumption rather than an inherited rule.

**Impact: negligible.** Only one 2B compound (sodium chloroacetate) is in the 9-compound external
set, and it is predicted positive; CCR remains 1.000 with or without it. This warrants a sentence
in the Methods, not a re-analysis.

### 2.4 Acute oral toxicity

**Original paper.** GHS; toxic if LD50 < 2,000 mg/kg BW.
**EV manuscript.** "Substances with LD50 values of less than 2000 mg/kg were classified as toxic."

**What the data shows — fully consistent** (`S3.oral.labels_obey_lt_2000` passes).

- Not classified: 1-propoxy-2-propanol 2,504 mg/kg, lactic acid 3,543 mg/kg (both GHS Cat 5).
- All 13 toxic compounds fall between 4.8 and 1,930 mg/kg. No boundary cases.
- GHS Category 5 (2,000–5,000 mg/kg per the ICE metadata) is consistently treated as not toxic,
  matching the training set.

**Verdict: no threshold discrepancy.** The only caveat is n = 1 truly external compound
(2-ethoxyaniline).

### 2.5 Acute dermal toxicity

**Original paper.** GHS; toxic if LD50 < 2,000 mg/kg BW.
**EV manuscript.** "dermal LD50 values of less than 2000 mg/kg… classified as toxic", OECD TG 402.

**The original threshold is empirically provable** from `Excel Table S1` (n = 2,616; 382 toxic /
2,234 NC, matching the paper exactly) — `S1.dermal.strict_lt_2000`:

- maximum LD50 among `Call = 1` → **1,931 mg/kg**
- minimum LD50 among `Call = 0` → **2,000 mg/kg**
- GHS class ↔ Call mapping is exact: classes 1–4 → Call 1 (52 / 70 / 171 / 89 = 382);
  class 5 → Call 0 (2,234).

So the original applied a **strict** `< 2000` and placed LD50 = 2000 in the Not-Classified class.
Note this is marginally stricter than GHS/ICE itself, whose Category 4 is `1000 < LD50 ≤ 2000`.

**Two EV labels violate this** (`S3.dermal.labels_obey_lt_2000`):

| Compound | CASRN | LD50 in EV sheet | EV GHS.Sub | EV Call | Training-set Call |
|---|---|---|---|---|---|
| Fenchlorphos | 299-84-3 | **2000** | 4 | 1 (toxic) | 1 |
| Chloromethiuron | 28217-97-2 | **> 2150** | 5 | 1 (toxic) | **0** |

- **Fenchlorphos** sits exactly on the boundary. GHS/ICE says Category 4 (toxic); STopTox's own
  training convention says Not Classified. The manuscript's "*less than* 2000" sides with the
  latter. This is a genuine judgment call — see Part 5.
- **Chloromethiuron** is not a judgment call. LD50 > 2,150 mg/kg, assigned **GHS Category 5** in
  the very same row, yet called toxic — while the sheet's two other Cat-5 rows (Benzofenap
  > 5000, Chloroxuron 3000) are correctly called 0, and the original training set calls this
  same compound 0. This is a labeling error.

Neither affects Table 1 (both are training compounds), but both appear in the SI the reviewer reads.

### 2.6 Acute inhalation toxicity — the largest problem

**Original paper.** GHS thresholds for gases / vapours / dusts-mists. The paper explicitly states
that records lacking "information regarding the exposure method used (gas, dust, or mist), which
is essential for GHS classification" were discarded.

**EV manuscript.** "gases: LC50 ≤ 2,500 ppm; vapors: LC50 ≤ 10 mg/L and dust/mists: LC50 ≤ 20 mg/L."

#### The reference table — and why ICE's copy of it cannot be used

UN GHS acute inhalation category boundaries. The Category-4 limits are exactly those quoted in
OECD TG 403 ¶30: 20,000 ppm for gases, 20 mg/L for vapours, 5 mg/L for aerosols.

| Cat | Gases (ppm/V) | Vapours (mg/L) | Dusts & mists (mg/L) |
|---|---|---|---|
| 1 | ≤ 100 | ≤ 0.5 | ≤ 0.05 |
| 2 | ≤ 500 | ≤ 2.0 | ≤ 0.5 |
| 3 | ≤ 2,500 | ≤ 10.0 | ≤ 1.0 |
| 4 | **≤ 20,000** | **≤ 20.0** | **≤ 5.0** |
| 5 | dose equivalent to an oral/dermal LD50 of 2,000–5,000 mg/kg | | |

The table printed in `acute_inhalation.xlsx` → `Metadata` is **not** this table, and must not be
cited as GHS (`S7.ice_metadata_matches_un_ghs`). It deviates in two cells:

| | ICE's printed table | UN GHS |
|---|---|---|
| Gases, Category 4 | ≤ 5,000 ppm/V | ≤ 20,000 ppm/V |
| Vapours, Category 1 | ≤ 0.05 mg/L | ≤ 0.5 mg/L |

Its dusts-and-mists column *is* correct — Category 3 ≤ 1.0 mg/L, Category 4 ≤ 5.0 mg/L.

#### Problem A — all three stated thresholds are wrong

| Route | Manuscript states | UN GHS Cat 3 | UN GHS Cat 4 | What the stated number is |
|---|---|---|---|---|
| Gases | 2,500 ppm | 2,500 ppm | 20,000 ppm | the Category-**3** bound |
| Vapours | 10 mg/L | 10 mg/L | 20 mg/L | the Category-**3** bound |
| Dusts/mists | 20 mg/L | 1.0 mg/L | 5.0 mg/L | **neither** — the Category-4 *vapour* bound, in the wrong row |

The dust/mist figure looks like a row transposition: 20 mg/L is the vapour Category-4 limit sitting
in the aerosol row. The reviewer's independent observation that a respirable dust or mist cannot be
generated at 20 mg/L corroborates this reading — the number was never a real aerosol criterion.

For comparison, the oral and dermal cut-offs of 2,000 mg/kg **are** the Category-4 bounds. So the
printed inhalation numbers are inconsistent with the paper's own other two routes.

#### Problem B — but the labels follow Category 1–4, not the printed numbers

Two compounds labelled toxic sit strictly between the stated 10 mg/L vapour cut-off and the
Category-4 bound of 20 mg/L:

| Compound | LC50 (mg/L) | EV GHS.Sub | EV Call | Under the stated ≤10 mg/L rule |
|---|---|---|---|---|
| Styrene | 12 | 4 | 1 | would be Not Classified |
| 1,2,4-Trimethylbenzene | 18 | 4 | 1 | would be Not Classified |
| Tetrachloroethylene | 34.2 (8-hour) | 4 | 1 | would be Not Classified |

Meanwhile isopropanol (39.3) and ethanol (37.7) are Not Classified. **The operative rule in the
data is "GHS Category 1–4 = positive, Category 5 / NC = negative"**, and it holds for every row
without exception (`S3.inhalation.operative_rule_is_ghs_cat_1_to_4` passes). The printed thresholds
describe neither the data nor the paper's own other endpoints.

#### Problem C — no exposure-form column, and no duration column

Nothing in the SI records whether each LC50 was a gas, vapour, dust or mist, yet that choice
determines the category — which is the very failure mode the original paper guarded against.
This audit assigned forms by physical state at ambient conditions in order to recompute anything
at all; **the authors should confirm them** (`EV_FORM` in `scripts/verify_thresholds.py`):

- **Vapours** — isopropanol, ethanol, N,N-dimethylbenzylamine, tetrachloroethylene,
  1,2,4-trimethylbenzene, styrene, tetramethylhexanediamine, 2-methoxyethyl acrylate,
  trichloroacetyl chloride, 2-ethylhexylamine, nitric acid.
- **Dusts/mists** — glycerol, malathion (involatile liquids, aerosolised), phosphorus
  pentachloride, cyanuric chloride (solids).

On that assignment, **no compound in the external set is a gas** and every LC50 is reported in
mg/L (`S7.no_gas_phase_compounds_in_ev_set` passes) — which matters for the response, because it
means the 2,500-vs-20,000 ppm error cannot have changed a single label.

Even so, the assigned categories imply inconsistent scales: N,N-dimethylbenzylamine at 2.052 mg/L
is Category 4 (a dust/mist reading) while 2-methoxyethyl acrylate at 2.6598 mg/L is Category 3 (a
vapour reading), and tetrachloroethylene's Category 4 at 34.2 mg/L is only reachable by converting
to ppm and applying a gas scale.

#### Problem D — censored values are read two ways

Four of the fifteen rows carry a `>` or `<` modifier, and the same kind of datum is read
inconsistently (`S7.censored_values_handled_consistently`):

| Compound | LC50 | SI category | Reading applied |
|---|---|---|---|
| Glycerol | > 0.57 | NC | least-severe |
| N,N,N',N'-Tetramethyl-1,6-hexanediamine | > 0.41 | 3 | most-severe |
| Malathion | > 5.1 | 5 | Category 5 is not an LC50 range |
| 2-Ethylhexylamine | < 1.548 | 2 | upper bound used as the value |

#### Problem E — the SI disagrees with ICE's own classification records

ICE carries a `GHS Classification` record for three of the fifteen. It agrees with the SI for none
of the first two (`S7.si_category_matches_ice_record`): **isopropanol** ICE Cat 4 vs SI NC,
**ethanol** ICE Cat 4 vs SI NC. For **malathion** ICE carries both Cat 4 and Cat 5, and the SI took
5. So the SI's categories were re-derived by the authors rather than inherited from ICE, and the
manuscript should say so.

### 2.7 Answering the reviewer's four points

**1. "You use 2,500 ppm for gases whereas it would be 20,000 ppm."** Correct. This is the
Category-3 bound. **No consequence for the published results:** no compound in the external
inhalation set is a gas at ambient conditions, so no label depends on it. Text correction only.

**2. "10 mg/L for vapors which would be 20 mg/L."** Correct, and this one *does* bite the text.
The stated 10 mg/L is the Category-3 bound, but styrene (12) and 1,2,4-trimethylbenzene (18) are
both labelled positive — so the applied rule was the Category-4 bound of 20 mg/L all along. The
printed number, not the data, is the error.

**3. "20 mg/L for dusts/mists which would be only 5 mg/L."** Correct — and 20 mg/L is not any
aerosol bound at all; it is the vapour Category-4 limit. **No consequence for the published
results:** no compound in the external set sits between 5 and 20 mg/L as an aerosol. Malathion
(> 5.1) is the only near case and is already Not Classified.

**4. "Category 4 chemicals are not considered toxic but hazardous."** This is a fair terminology
objection, and it applies to all three acute routes, not just inhalation: the oral and dermal
positive classes are also Category 1–4 (LD50 ≤ 2,000 mg/kg). The models' positive class is
therefore **"GHS-classified" rather than "toxic"**, and the accurate framing of the binary is
*classified vs. not classified*. Recommendation: rename the class in the text — it is a naming
change, not a modelling change, and it costs nothing.

Switching the positive class to Category 1–3 to match the "Danger / toxic" signal word is the
alternative, and it is expensive: inhalation CCR falls from 0.833 to **0.688**, and applying it
consistently would shrink the acute dermal positive class from 382 to 293 compounds (−23%, every
Category-4 compound) and require the same re-derivation for acute oral. See Part 4.

**5. "An LC50 without exposure duration is meaningless; use 4-h LC50."** Well founded, and the SI
has no duration column at all. Of the fifteen values, only eight are unambiguously 4-hour
(`S7.duration_is_4h`):

| Compound | SI LC50 | Duration of that record in ICE | Lowest 4-h LC50 in ICE |
|---|---|---|---|
| Isopropanol | 39.3 | **8 h** | none present |
| Glycerol | > 0.57 | **1 h** | none present |
| Ethanol | 37.6608 | **10 h** | 116.9 |
| Malathion | > 5.1 | none recorded | **0.0438** |
| Tetrachloroethylene | 34.2 | **8 h** | **20.3334** |
| Phosphorus pentachloride | 0.205 | none recorded | none present |
| Nitric acid | 0.26 | **0.5 h** | 0.13 |

Two of these matter. Tetrachloroethylene's 4-hour LC50 of 20.33 mg/L falls just *outside* the
Category-4 vapour bound, so on a 4-hour basis it should be Not Classified rather than Category 4.
Malathion's 4-hour LC50 of 0.0438 mg/L would make it Category 1 rather than Not Classified.
Re-deriving the whole external set from 4-hour values where ICE has them moves CCR from 0.833 to
**0.800** (Part 4).

---

## Part 3 — Cross-cutting findings

### 3.1 Training-set overlap (verified by exact CASRN match)

The EV manuscript states: "Chemicals already present in the original models' training sets were
removed." The `Included in StopTox Training Set?` flag implements this. Matching every EV CASRN
against the original SI tables — splitting the multi-CASRN cells that occur in the acute-oral
table — gives:

| Endpoint | Rows | Flagged in-train | **Actually** in-train | Flag errors | True external n |
|---|---|---|---|---|---|
| Skin sensitization | 11 | 2 | **8** | **8** | **3** (was 9) |
| Skin irritation | 15 | 2 | 2 | 0 | 13 ✓ |
| Acute inhalation | 15 | 4 | 3 | 1 | **12** (was 11) |
| Eye irritation | 15 | 6 | 6 | 0 | 9 ✓ |
| Acute oral | 15 | 14 | 14 | 0 | 1 ✓ |
| Acute dermal | 15 | 14 | **15** | 1 | **0** (was 1) |

**Skin sensitization detail.** Seven compounds flagged `0` are present in `Excel Table S7` with
*identical labels*, confirming they are the same substances and not CASRN collisions:

| Compound | CASRN | EV call | Training call |
|---|---|---|---|
| Rifamycin-SV | 14897-39-3 | 0 | 0 |
| Methyl salicylate | 119-36-8 | 0 | 0 |
| Azithromycin | 83905-01-5 | 1 | 1 |
| Azalactone C15-C19 | 176665-09-1 | 1 | 1 |
| Trimethylolpropane triacrylate | 15625-89-5 | 1 | 1 |
| 2-Methyl-4H,3,1-benzoxazin-4-one | 525-76-8 | 1 | 1 |
| 4'-Hydroxychalcone | 2657-25-2 | 1 | 1 |

Conversely **o-Cresol (95-48-7) is flagged `1` but is absent from Table S7.**

The root cause is visible in the source column: none of the 11 skin-sensitization rows cite ICE.
They cite `niceatm_llnadatabase-23dec2013.xlsx`, `LLNA_from NTP 2018.06.12v2`, `Final curated
LLNA data_26-05-2020.xlsx`, Gerberick 2005 and Kern 2010 — the **same NICEATM/ICCVAM LLNA
compilations the original model was trained on**, so heavy overlap was structurally likely.

**Acute dermal detail.** Calcipotriol (112965-21-6) is flagged `0` but is in `Excel Table S1`
with `Call = 1`. It is the *only* compound in the published acute-dermal column (TP = 1).
Corrected, acute dermal has **zero** external compounds.

**Caveat.** This is CASRN matching only. Structure-based matching (InChIKey, salt-stripped) could
reveal further overlap and should be run before submission; it was not run here because this
environment's `numpy`/`pandas` pair fails to import, so RDKit was unavailable.

### 3.2 Provenance vs. the stated ICE-only workflow

| Endpoint | Rows citing ICE | Other sources present |
|---|---|---|
| Acute inhalation | 15/15 | — |
| Acute oral | 14/15 | ChemIDPlus TEST |
| Skin irritation | 13/15 | ChemIDPlus; Sax's *Dangerous Properties of Industrial Materials*, 11th ed. |
| Eye irritation | 6/15 | ChemIDPlus; Yamaguchi et al. 2016 |
| **Acute dermal** | **1/15** | ChemIDPlus, REACH |
| **Skin sensitization** | **0/11** | NICEATM LLNA files, Gerberick 2005, Kern 2010 |

The Methods describe a single ICE query workflow. For acute dermal and skin sensitization, that
is not what the SI shows.

### 3.3 ICE version

All six `Metadata` sheets read **`ICE version: 4.1`**, with files created **2024-07-25** and
**2024-07-29**. The manuscript says "accessed July 2024, version 3.7.1". The access date is
right; the version string is not.

### 3.4 Two different metrics ship for the same endpoints

`data/Curated_compound_list_all_endpoints.xlsx` → `Stats` sheet reports "Correct Classification"
as **plain accuracy over all rows, including training compounds**; `results/StopTox External
Validation Metric Calculation.xlsx` reports **CCR = (SE+SP)/2 over the external subset**:

| Endpoint | `Stats` sheet | Table 1 CCR |
|---|---|---|
| Skin sensitization | 0.8182 | 0.8333 |
| Skin irritation | 0.6667 | 0.7917 |
| Acute inhalation | 0.8000 | 0.8125 |
| Eye irritation | 1.0000 | 1.0000 |
| Acute oral | 0.8000 | — |
| Acute dermal | 0.9333 | — |

Both files are in the repository and disagree by construction. Separately, the `Stats` sheet's
"Training Set Inclusion" for skin sensitization (0.1333) uses a denominator of 15 although that
sheet has 11 rows (2/11 = 0.1818).

### 3.5 Arithmetic in the original paper

Re-derived from `STopTox_Training_Set_All_Endpoints.xlsx`:

| Endpoint | Paper text | SI data | Match |
|---|---|---|---|
| Acute dermal | 382 toxic / 2,234 NC | 382 / 2,234 | ✓ |
| Acute oral | 4,803 / 3,639 | 4,803 / 3,639 | ✓ |
| Skin sensitization | 481 / 519 | 481 / 519 | ✓ |
| Eye | 1,145 irritants / 2,400 non | 1,145 / 2,400 | ✓ |
| Skin irritation | 40 corr. / 277 irr. / 695 non | 40 / 277 / 695 | ✓ |
| **Acute inhalation** | **345 toxic / 336 NC** | **336 toxic / 345 NC** | ✗ transposed |

Label orientation of Table S2 is confirmed by spot check (`S1.inhalation.call_orientation`):
phosgene = 1, acrolein = 1, acrylonitrile = 1; ethanol = 0, acetone = 0, methanol = 0,
toluene = 0. The **prose** is transposed, not the data.

**Which inhalation cut-off did the 2022 paper actually apply?** `Excel Table S2` carries only a
binary Call with no LC50 column, so the numerals cannot be read off directly. They can be probed,
though: 255 of the 681 training compounds have an LC50 in mg/L in the ICE export, and a single
cut-off can be fitted to the 2022 labels.

| cut-off (mg/L) | 1 | 2 | 5 | 10 | 12 | 16 | **18** | 20 | 25 | 40 |
|---|---|---|---|---|---|---|---|---|---|---|
| agreement with the 2022 Call | 54.9% | 65.9% | 77.3% | 85.9% | 89.4% | 90.2% | **90.6%** | 89.8% | 87.5% | 84.3% |

The fit peaks at 18–20 mg/L — the Category-4 vapour bound — not at the 10 mg/L the 2022 paper
prints. So the 2022 model appears to have used Category 1–4 as well.

**State the caveat with the claim:** exposure form is confounded in this fit (aerosols and vapours
are pooled on one mg/L axis), and the ICE 2024 values are not the 2022 REACH/ToxValDB values. Only
11 training compounds carry an ICE `GHS Classification` record, and those split 3 toxic / 2 NC on
Category 4 — far too few to settle it. This is supporting evidence, not proof; the first author
should confirm what was applied.

Two further text-level slips in the original paper: the eye section reports the balanced set as
"2,292 compounds (1,146 **skin** irritants and 1,146 nonirritants)" though the minority class was
1,145 and the endpoint is eye; and the skin section's balanced set of 554 (277+277) contradicts
its own merged minority class of 317 (§2.2).

---

## Part 4 — Sensitivity analyses

All recomputed from the SI sheets by `scripts/verify_thresholds.py`. "Published" =
`results/StopTox External Validation Metric Calculation.xlsx`.

**Skin sensitization — correcting the training-set flags**

| Scenario | TP | FP | TN | FN | n | SE | SP | CCR |
|---|---|---|---|---|---|---|---|---|
| Published | 6 | 1 | 2 | 0 | 9 | 1.000 | 0.667 | 0.833 |
| CASRN-corrected (o-Cresol, Norbixin, Annatto only) | 1 | 2 | 0 | 0 | **3** | 1.000 | **0.000** | **0.500** |

**Acute inhalation.** The first two rows use the flag column as published; the rest use the
CASRN-corrected external set of 12 (nitric acid restored — it is not in the training set) and the
exposure-form assignment in §2.6.

| Scenario | TP | FP | TN | FN | n | SE | SP | CCR |
|---|---|---|---|---|---|---|---|---|
| Published | 5 | 0 | 3 | 3 | 11 | 0.625 | 1.000 | 0.812 |
| + nitric acid restored | 6 | 0 | 3 | 3 | 12 | 0.667 | 1.000 | 0.833 |
| **Correct UN GHS Cat 1–4, SI LC50 values** | 6 | 0 | 3 | 3 | 12 | 0.667 | 1.000 | **0.833** |
| Correct UN GHS Cat 1–4, 4-hour LC50 where available | 6 | 0 | 2 | 4 | 12 | 0.600 | 1.000 | 0.800 |
| UN GHS Cat 1–3 ("toxic" signal word), 4-hour | 5 | 1 | 3 | 3 | 12 | 0.625 | 0.750 | 0.688 |
| Stated vapour rule (≤10 mg/L) enforced, SI values | 5 | 1 | 5 | 1 | 12 | 0.833 | 0.833 | 0.833 |

**The headline for the response is the third row.** Re-deriving every label from the SI LC50 values
with the *correct* UN GHS Category 1–4 boundaries reproduces the published confusion matrix
exactly. Two labels flip and cancel: glycerol goes TN → FN (>0.57 mg/L as an aerosol is Category 3,
where the SI called it NC) and tetrachloroethylene goes FN → TN (34.2 mg/L as a vapour exceeds the
20 mg/L bound, where the SI called it Category 4). **The threshold corrections are a Methods
erratum, not a re-analysis.**

Switching to Category 1–3 would also require re-deriving the other two routes for consistency: the
acute dermal positive class would fall from 382 to 293 compounds (−23%; the 89 Category-4
compounds), and acute oral would need the same treatment.

**Skin irritation**

| Scenario | TP | FP | TN | FN | n | SE | SP | CCR |
|---|---|---|---|---|---|---|---|---|
| Published | 7 | 0 | 1 | 5 | 13 | 0.583 | 1.000 | 0.792 |
| GHS Cat 3 → non-irritant (per the stated >2.3 rule) | 7 | 0 | 2 | 4 | 13 | 0.636 | 1.000 | 0.818 |
| Corrosives (1A/1B/1C) excluded | 3 | 0 | 1 | 3 | 7 | 0.500 | 1.000 | 0.750 |
| Corrosives excluded **and** Cat 3 → non-irritant | 3 | 0 | 2 | 2 | 7 | 0.600 | 1.000 | 0.800 |

**Acute dermal** — removing Calcipotriol leaves n = 0; no metric is computable.
**Eye** — dropping the single external 2B compound leaves CCR = 1.000 (n = 8). No change.
**Acute oral** — unchanged (n = 1; the single external compound is a false negative).

---

## Part 5 — What to do about it

### 5.1 Manuscript text to add (drafts)

- **Skin sensitization** — replace the one-sentence Methods paragraph with: "LLNA outcomes were
  classified according to GHS: substances with a reported EC3 (the dose producing a stimulation
  index ≥ 3) were classified as sensitizers; substances for which no dose achieved SI ≥ 3 were
  classified as nonsensitizers. Sensitizers were subcategorized as GHS 1A (EC3 ≤ 2 %) or 1B
  (EC3 > 2 %). This is the criterion used to build the STopTox training set."
- **Acute inhalation** — replace all three numerals and state the rule that was actually applied:
  "Substances assigned GHS acute inhalation Category 1–4 were treated as classified; Category 5 and
  unclassified substances were treated as not classified. Category-4 boundaries are gases
  ≤ 20,000 ppm, vapours ≤ 20 mg/L and dusts/mists ≤ 5 mg/L (UN GHS; OECD TG 403 ¶30)." Add an
  exposure-form column and a duration column to the SI, and state that 4-hour LC50 values were
  preferred — or, where they were not available, say so per compound.
- **Terminology, all three acute routes** — the positive class is GHS Category 1–4 for oral, dermal
  and inhalation alike, so describe the binary as **"GHS-classified vs not classified"** rather
  than "toxic vs non-toxic". Category 4 carries the signal word "Warning" and the word "harmful";
  only Categories 1–3 carry "Danger" and "toxic".
- **Acute dermal / oral** — state `< 2000` vs `≤ 2000 mg/kg` explicitly, and note that GHS
  Category 5 (2,000–5,000 mg/kg) was treated as not classified, consistent with the original
  training set.
- **Skin irritation** — state whether GHS Category 3 and the corrosive subcategories 1A/1B/1C
  were treated as positives, and acknowledge that the STopTox model's positive class was built
  from Category-2-type irritants.
- **Eye** — state that Categories 1, 2A and 2B were all treated as positives.
- **ICE version** — correct 3.7.1 → 4.1, or re-export from 3.7.1 if that is what was truly used.
- **Provenance** — amend the Methods to say ICE was supplemented with ChemIDPlus, REACH and the
  NICEATM LLNA compilations, per endpoint.

### 5.2 Errors of fact in the data (author decision to apply)

No file in `data/` or `results/` has been modified; the as-submitted record is intact.

- `Included in StopTox Training Set?` is wrong for 10 compounds (§3.1): 7 skin-sens rows 0→1,
  o-Cresol 1→0, nitric acid 1→0, Calcipotriol 0→1.
- Chloromethiuron `Call = 1` contradicts its own GHS Category 5 assignment, the manuscript's
  stated rule, and its `Call = 0` in the training set.
- ICE version 3.7.1 → 4.1 in the Methods.

### 5.3 Open judgment calls (no default applied)

| Decision | Options | Numeric impact |
|---|---|---|
| Fenchlorphos, LD50 = 2000 exactly | GHS/ICE Cat 4 (toxic) vs. the training set's strict `<` boundary and the manuscript's own "less than 2000" | none on Table 1 (training compound); visible in the SI |
| 3-hydroxypyran-2-one, GHS Cat 3 labeled irritant | keep as irritant vs. reclassify per the >2.3 rule | CCR 0.792 → 0.818 |
| Corrosives 1A/1B/1C in the skin-irritation positive class | keep vs. exclude | excluding: n = 7, CCR 0.750; excluding + Cat 3 reclassified: n = 7, CCR 0.800 |

**Recommended SI additions regardless:** an `Exposure_Form` column on the inhalation sheet
(gas / vapor / dust / mist), and either reconciling the `Stats` sheet with
`results/…Metric Calculation.xlsx` or removing it, since the two report different quantities.

### 5.4 Framing for the response letter

If the training-set flags are corrected, the truly external counts are: eye 9, skin irritation 13,
inhalation 12, skin sensitization 3, acute oral 1, acute dermal 0. The defensible position is that
**skin sensitization, acute oral and acute dermal have too few genuinely external compounds to
support endpoint-level performance metrics**, and that the eye, skin irritation and inhalation
columns carry the evidential weight. Part 4 supplies the sensitivity tables to back that up.

---

*Generated from the repository contents; regenerate every figure with
`python3 scripts/verify_thresholds.py`.*
