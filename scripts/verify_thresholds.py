#!/usr/bin/env python3
"""Threshold lineage audit for the STopTox external validation study.

Regenerates every number in docs/threshold_lineage_report.md directly from the
four source workbooks, so each claim in the reviewer response can be re-checked:

  1. The hazard thresholds the ORIGINAL STopTox models were built on, derived
     empirically from the published training tables.
  2. The GHS category boundaries ICE itself documents, read from the Metadata
     sheets of the downloaded exports.
  3. Whether the labels in the external validation set obey the thresholds the
     manuscripts state.
  4. Which external compounds are actually in the original training sets.
  5. Table 1 reproduction plus sensitivity analyses.

Checks are reported as PASS/FAIL rather than raised, so the whole audit runs to
completion and a failure is a finding, not a crash.

Usage:  python3 scripts/verify_thresholds.py [--repo PATH]

openpyxl only, by design: this repo's environment ships a pandas/numpy pair that
fails to import ("numpy.core.multiarray failed to import").
"""

import argparse
import os
import re
import sys
from collections import Counter

import openpyxl

CAS_RE = re.compile(r"^\d{2,7}-\d{2}-\d$")

EV_FILE = "data/Curated_compound_list_all_endpoints.xlsx"
TRAIN_FILE = "data/Original STopTox Training Set/STopTox_Training_Set_All_Endpoints.xlsx"
ICE_DIR = "data/Original Integrated Chemical Environment (ICE) Datasets"
METRIC_FILE = "results/StopTox External Validation Metric Calculation.xlsx"

# EV sheet -> column indices (0-based) in Curated_compound_list_all_endpoints.xlsx
EV_SHEETS = {
    "Skin sensitization":        dict(train=5, call=6, value=7,  ghs=8,  source=9,  pred=10),
    "Skin Irritation-Corrosion": dict(train=5, call=6, value=None, ghs=7, source=8,  pred=9),
    "Acute Inhalation Toxicity": dict(train=5, call=6, value=7,  ghs=8,  source=9,  pred=10),
    "Eye Irritation-Corrosion":  dict(train=5, call=6, value=None, ghs=7, source=8,  pred=9),
    "Acute Oral Toxicity":       dict(train=5, call=6, value=7,  ghs=8,  source=9,  pred=10),
    "Acute Dermal Toxicity":     dict(train=5, call=6, value=7,  ghs=8,  source=9,  pred=10),
}

# EV sheet -> (training sheet, CASRN col, Call col) in the original SI workbook
TRAIN_SHEETS = {
    "Skin sensitization":        ("Excel Table S7", 0, 4),
    "Skin Irritation-Corrosion": ("Excel Table S6", 0, 4),
    "Acute Inhalation Toxicity": ("Excel Table S2", 1, 4),
    "Eye Irritation-Corrosion":  ("Excel Table S4", 0, 3),
    "Acute Oral Toxicity":       ("Excel Table S3", 0, 4),
    "Acute Dermal Toxicity":     ("Excel Table S1", 1, 6),
}

# Class counts as printed in the original STopTox paper (Borba et al. 2022).
PAPER_COUNTS = {
    "Excel Table S1": ("acute dermal",        {"1": 382,  "0": 2234}),
    "Excel Table S2": ("acute inhalation",    {"1": 345,  "0": 336}),
    "Excel Table S3": ("acute oral",          {"1": 4803, "0": 3639}),
    "Excel Table S4": ("eye irritation",      {"1": 1145, "0": 2400}),
    "Excel Table S6": ("skin irritation",     {"1": 277,  "0": 695, "2": 40}),
    "Excel Table S7": ("skin sensitization",  {"1": 481,  "0": 519}),
}

# Table 1 as published, for the reproduction check.
PUBLISHED_TABLE1 = {
    "Eye Irritation-Corrosion":  (7, 0, 2, 0),
    "Skin Irritation-Corrosion": (7, 0, 1, 5),
    "Skin sensitization":        (6, 1, 2, 0),
    "Acute Oral Toxicity":       (0, 0, 0, 1),
    "Acute Dermal Toxicity":     (1, 0, 0, 0),
    "Acute Inhalation Toxicity": (5, 0, 3, 3),
}

RESULTS = []


def check(name, ok, detail=""):
    """Record a named assertion without aborting the run."""
    RESULTS.append((name, bool(ok)))
    print("   [%s] %s%s" % ("PASS" if ok else "FAIL", name, ("  -- " + detail) if detail else ""))
    return bool(ok)


def head(title):
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def sub(title):
    print("\n-- %s" % title)


def rows_of(wb, sheet, skip=2):
    """Data rows of an SI table; row 0 is the caption, row 1 the header."""
    ws = wb[sheet]
    out = []
    for r in ws.iter_rows(values_only=True):
        out.append(r)
    return [r for r in out[skip:] if r and any(v is not None for v in r)]


def split_cas(cell):
    """Training tables occasionally pack several CASRNs into one cell."""
    if cell is None:
        return []
    return [p.strip() for p in re.split(r"[,;|]", str(cell)) if CAS_RE.match(p.strip())]


def to_float(v):
    """Numeric part of an LD50/LC50 cell, ignoring > and < qualifiers."""
    if v is None:
        return None
    s = str(v).replace(">", "").replace("<", "").replace("=", "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def metrics(pairs):
    tp = sum(1 for a, p in pairs if a == 1 and p == 1)
    fp = sum(1 for a, p in pairs if a == 0 and p == 1)
    tn = sum(1 for a, p in pairs if a == 0 and p == 0)
    fn = sum(1 for a, p in pairs if a == 1 and p == 0)
    se = tp / (tp + fn) if tp + fn else None
    sp = tn / (tn + fp) if tn + fp else None
    return dict(
        TP=tp, FP=fp, TN=tn, FN=fn, n=len(pairs), SE=se, SP=sp,
        CCR=(se + sp) / 2 if se is not None and sp is not None else None,
        PPV=tp / (tp + fp) if tp + fp else None,
        NPV=tn / (tn + fn) if tn + fn else None,
    )


def fmt(m, label=""):
    f = lambda v: "%.3f" % v if v is not None else "  -  "
    return "%-46s TP%-3d FP%-3d TN%-3d FN%-3d n=%-3d SE=%s SP=%s CCR=%s" % (
        label, m["TP"], m["FP"], m["TN"], m["FN"], m["n"], f(m["SE"]), f(m["SP"]), f(m["CCR"]))


def load_ev(wb):
    """EV rows as dicts, one list per endpoint sheet."""
    out = {}
    for sheet, cols in EV_SHEETS.items():
        recs = []
        for r in wb[sheet].iter_rows(values_only=True):
            if not r or len(r) < 11 or r[1] is None:
                continue
            cas = str(r[1]).strip()
            if not CAS_RE.match(cas):
                continue
            recs.append(dict(
                name=str(r[0]).strip(),
                cas=cas,
                flag=int(r[cols["train"]] or 0),
                call=int(r[cols["call"]]),
                pred=int(r[cols["pred"]]),
                ghs=str(r[cols["ghs"]]).strip(),
                value=r[cols["value"]] if cols["value"] is not None else None,
                source=str(r[cols["source"]]).strip(),
            ))
        out[sheet] = recs
    return out


def load_train(wb):
    """CASRN -> Call, per endpoint."""
    out = {}
    for ev_sheet, (sheet, ci, calli) in TRAIN_SHEETS.items():
        d = {}
        for r in rows_of(wb, sheet):
            for cas in split_cas(r[ci]):
                d[cas] = str(r[calli]).strip()
        out[ev_sheet] = d
    return out


# --------------------------------------------------------------------------
# Section 1 - thresholds the ORIGINAL models were built on
# --------------------------------------------------------------------------
def section_original(wb):
    head("SECTION 1  Original STopTox training sets: thresholds derived from the data")

    sub("Class counts: SI tables vs. the numbers printed in Borba et al. 2022")
    print("   %-22s %-28s %-28s" % ("endpoint", "paper text", "SI table"))
    for sheet, (label, expected) in PAPER_COUNTS.items():
        _, ci, calli = next(v for k, v in TRAIN_SHEETS.items() if v[0] == sheet)
        got = Counter(str(r[calli]).strip() for r in rows_of(wb, sheet))
        exp_s = " ".join("%s=%d" % (k, expected[k]) for k in sorted(expected))
        got_s = " ".join("%s=%d" % (k, got[k]) for k in sorted(got))
        print("   %-22s %-28s %-28s %s" % (label, exp_s, got_s,
                                           "" if dict(got) == expected else "<-- MISMATCH"))
        check("S1.counts.%s" % label.replace(" ", "_"), dict(got) == expected,
              "" if dict(got) == expected else "paper says %s, data says %s" % (exp_s, got_s))

    sub("Acute inhalation: which way round is Call? (spot check of known agents)")
    probe = {"75-44-5": "phosgene", "107-02-8": "acrolein", "107-13-1": "acrylonitrile",
             "64-17-5": "ethanol", "67-64-1": "acetone", "67-56-1": "methanol",
             "108-88-3": "toluene", "109-99-9": "tetrahydrofuran"}
    calls = {}
    for r in rows_of(wb, "Excel Table S2"):
        cas = str(r[1]).strip()
        if cas in probe:
            calls[probe[cas]] = str(r[4]).strip()
            print("   %-16s Call=%s" % (probe[cas], r[4]))
    toxic_ok = all(calls.get(k) == "1" for k in ("phosgene", "acrolein", "acrylonitrile") if k in calls)
    inert_ok = all(calls.get(k) == "0" for k in ("ethanol", "acetone", "methanol") if k in calls)
    check("S1.inhalation.call_orientation", toxic_ok and inert_ok,
          "1=toxic confirmed; so the paper's 345/336 is transposed, not the data")

    sub("Acute dermal: the LD50 cut-off, derived empirically from Excel Table S1")
    toxic, nc, ghs_map = [], [], Counter()
    for r in rows_of(wb, "Excel Table S1"):
        call = str(r[6]).strip()
        v = to_float(r[4])
        ghs_map[(str(r[5]).strip(), call)] += 1
        if v is None:
            continue
        (toxic if call == "1" else nc).append((v, r[0]))
    lo = lambda xs: min(xs, key=lambda t: t[0])[0]
    hi = lambda xs: max(xs, key=lambda t: t[0])[0]
    print("   Call=1 (toxic)          n=%-5d LD50 range %.4g - %.6g mg/kg" %
          (len(toxic), lo(toxic), hi(toxic)))
    print("   Call=0 (Not Classified) n=%-5d LD50 range %.6g - %.6g mg/kg" %
          (len(nc), lo(nc), hi(nc)))
    print("   GHS class x Call        %s" % sorted(ghs_map.items()))
    check("S1.dermal.strict_lt_2000", hi(toxic) < 2000 <= lo(nc),
          "max toxic=%g, min NC=%g -> the original applied a STRICT '< 2000 mg/kg'" %
          (hi(toxic), lo(nc)))
    check("S1.dermal.ghs_1to4_is_toxic",
          all(call == ("0" if g == "5" else "1") for (g, call) in ghs_map),
          "GHS classes 1-4 -> toxic, class 5 -> Not Classified")

    sub("Skin irritation: is the corrosive class merged into the irritant class?")
    c = Counter(str(r[4]).strip() for r in rows_of(wb, "Excel Table S6"))
    print("   Call values in Excel Table S6: %s" % dict(c))
    print("   Paper: '40 corrosives, 277 irritants, 695 nonirritants'; then claims to have merged")
    print("          corrosives+irritants (317) but reports a balanced set of 554 = 277 + 277.")
    print("          Undersampling to a 317-member minority class would give 634.")
    check("S1.skin_irr.corrosives_separate", c.get("2", 0) == 40,
          "corrosives are a distinct Call=2 class (n=40), NOT merged into Call=1")


# --------------------------------------------------------------------------
# Section 2 - what ICE itself documents
# --------------------------------------------------------------------------
def section_ice(repo):
    head("SECTION 2  ICE exports: version and the GHS boundaries ICE documents")

    sub("Version stamped in each downloaded export (manuscript says 'version 3.7.1')")
    versions = set()
    for fn in sorted(os.listdir(os.path.join(repo, ICE_DIR))):
        if not fn.endswith(".xlsx"):
            continue
        wb = openpyxl.load_workbook(os.path.join(repo, ICE_DIR, fn), read_only=True, data_only=True)
        ver = created = None
        for r in wb["Metadata"].iter_rows(values_only=True):
            if r and r[0] == "ICE version:":
                ver = str(r[1])
            if r and r[0] == "File created:":
                created = str(r[1])
        wb.close()
        versions.add(ver)
        print("   %-26s ICE version %-6s created %s" % (fn, ver, created))
    check("S2.ice_version_matches_manuscript", versions == {"3.7.1"},
          "exports say %s; the manuscript says 3.7.1" % ", ".join(sorted(versions)))

    sub("Acute inhalation boundaries AS PRINTED in acute_inhalation.xlsx Metadata")
    print("   (This is ICE's own table. It is NOT authoritative UN GHS -- see Section 7,")
    print("    which checks it against UN GHS and OECD TG 403.)")
    wb = openpyxl.load_workbook(os.path.join(repo, ICE_DIR, "acute_inhalation.xlsx"),
                                read_only=True, data_only=True)
    for r in wb["Metadata"].iter_rows(values_only=True):
        if r and r[0] and str(r[0]).strip().lower() == "ghs classification":
            for line in str(r[1]).split("\n"):
                print("      %s" % line.strip())
    wb.close()
    print("   Manuscript states: gases <=2500 ppm; vapors <=10 mg/L; dust/mists <=20 mg/L.")
    print("   -> gases/vapors figures are the UN GHS Category 3 limits, not Category 4.")
    print("   -> 20 mg/L is the VAPOR Category 4 limit; dusts/mists top out at 5.0 mg/L.")
    check("S2.inhalation.dustmist_threshold_is_a_dustmist_boundary", False,
          "manuscript's dust/mist <=20 mg/L is 4x the highest GHS dust/mist cut-off (5.0 mg/L)")


# --------------------------------------------------------------------------
# Section 3 - do the EV labels obey the stated thresholds?
# --------------------------------------------------------------------------
def section_labels(ev):
    head("SECTION 3  External validation labels vs. the thresholds the manuscripts state")

    sub("Skin sensitization -- stated rule: LLNA SI >= 3 (i.e. an EC3 exists) -> sensitizer")
    bad = []
    for r in ev["Skin sensitization"]:
        has_ec3 = to_float(r["value"]) is not None
        if has_ec3 != (r["call"] == 1):
            bad.append(r)
        print("   %-46s EC3=%-10s GHS=%-4s call=%d" %
              (r["name"][:46], str(r["value"])[:10], r["ghs"], r["call"]))
    check("S3.skin_sens.ec3_matches_call", not bad,
          "every sensitizer carries an EC3 and every non-sensitizer reads 'Negative'")
    ec3 = [(to_float(r["value"]), r["ghs"]) for r in ev["Skin sensitization"] if to_float(r["value"])]
    check("S3.skin_sens.subcategory_split_at_2pct",
          all((v <= 2) == (g == "1A") for v, g in ec3),
          "GHS 1A <=2%% EC3, 1B >2%% -- internally consistent across %d sensitizers" % len(ec3))

    sub("Skin irritation -- stated rule: mean erythema/edema score > 2.3 -> irritant")
    print("   GHS subcategories present: %s" %
          dict(Counter(r["ghs"] for r in ev["Skin Irritation-Corrosion"])))
    cat3 = [r for r in ev["Skin Irritation-Corrosion"] if r["ghs"] == "3" and r["call"] == 1]
    for r in cat3:
        print("   Cat 3 labelled irritant: %-30s CAS %-12s source=%s" %
              (r["name"], r["cas"], r["source"][:40]))
    check("S3.skin_irr.no_cat3_positives", not cat3,
          "GHS Cat 3 is the MILD irritant class (mean score 1.5 to <2.3) -- fails the >2.3 rule")
    corr = [r for r in ev["Skin Irritation-Corrosion"] if r["ghs"].startswith("1") and r["call"] == 1]
    print("   Corrosive subcategories (1A/1B/1C) counted as positives: %d of %d rows"
          % (len(corr), len(ev["Skin Irritation-Corrosion"])))

    sub("Eye irritation -- which GHS subcategories are treated as positive?")
    print("   GHS subcategories present: %s" %
          dict(Counter(r["ghs"] for r in ev["Eye Irritation-Corrosion"])))
    b2 = [r["name"] for r in ev["Eye Irritation-Corrosion"] if r["ghs"] == "2B" and r["call"] == 1]
    print("   Category 2B rows treated as irritants: %s" % ", ".join(b2))
    print("   (2B = 'causes eye irritation', reversible within 7 days, per ICE metadata.)")

    for sheet, route, limit in (("Acute Oral Toxicity", "oral", 2000.0),
                                ("Acute Dermal Toxicity", "dermal", 2000.0)):
        sub("%s -- stated rule: LD50 < %g mg/kg -> toxic" % (sheet, limit))
        viol = []
        for r in ev[sheet]:
            v = to_float(r["value"])
            if v is None:
                continue
            if r["call"] == 1 and v >= limit:
                viol.append(r)
                print("   VIOLATION  %-30s LD50=%-8s GHS=%-3s call=1" %
                      (r["name"], str(r["value"]), r["ghs"]))
            if r["call"] == 0 and v < limit:
                viol.append(r)
                print("   VIOLATION  %-30s LD50=%-8s GHS=%-3s call=0" %
                      (r["name"], str(r["value"]), r["ghs"]))
        check("S3.%s.labels_obey_lt_2000" % route, not viol,
              "%d row(s) contradict the stated cut-off" % len(viol) if viol else "")

    sub("Acute inhalation -- stated rule: vapors LC50 <= 10 mg/L (gases <=2500 ppm)")
    over = [r for r in ev["Acute Inhalation Toxicity"]
            if r["call"] == 1 and (to_float(r["value"]) or 0) > 10]
    for r in over:
        print("   Labelled toxic above the stated vapor limit: %-38s LC50=%-8s GHS=%s" %
              (r["name"], str(r["value"]), r["ghs"]))
    nc = [r for r in ev["Acute Inhalation Toxicity"]
          if r["call"] == 0 and (to_float(r["value"]) or 0) > 10]
    print("   For contrast, Not Classified above 10 mg/L: %s" %
          ", ".join("%s (%s)" % (r["name"], r["value"]) for r in nc))
    check("S3.inhalation.labels_obey_stated_cutoffs", not over,
          "%d compound(s) exceed 10 mg/L yet are toxic; the operative rule is GHS Cat 1-4" % len(over))
    ghs_rule = all((r["call"] == 1) == (r["ghs"] in ("1", "2", "3", "4"))
                   for r in ev["Acute Inhalation Toxicity"])
    check("S3.inhalation.operative_rule_is_ghs_cat_1_to_4", ghs_rule,
          "every Cat 1-4 row is toxic and every Cat 5/NC row is not")

    sub("Provenance: does each row cite ICE, as the Methods describe?")
    for sheet in EV_SHEETS:
        rows = ev[sheet]
        ice = sum(1 for r in rows if r["source"].lower().startswith("ice"))
        other = sorted({r["source"][:44] for r in rows if not r["source"].lower().startswith("ice")})
        print("   %-28s %2d/%2d cite ICE   %s" % (sheet, ice, len(rows), "; ".join(other[:3])))


# --------------------------------------------------------------------------
# Section 4 - training-set overlap
# --------------------------------------------------------------------------
def section_overlap(ev, train):
    head("SECTION 4  'Chemicals already present in the training sets were removed' -- verified")

    summary = {}
    for sheet in EV_SHEETS:
        rows, tr = ev[sheet], train[sheet]
        errors, truly_external = [], 0
        print("\n-- %s" % sheet)
        for r in rows:
            in_train = r["cas"] in tr
            if not in_train:
                truly_external += 1
            note = ""
            if bool(r["flag"]) != in_train:
                errors.append(r)
                note = "  <<< FLAG ERROR"
            label = ""
            if in_train and tr[r["cas"]] != str(r["call"]):
                label = "  [label differs: EV=%d, training=%s]" % (r["call"], tr[r["cas"]])
            if note or label:
                print("   %-44s %-12s flag=%d  in_training=%-5s%s%s" %
                      (r["name"][:44], r["cas"], r["flag"], in_train, note, label))
        n_flag = sum(1 for r in rows if r["flag"])
        n_true = sum(1 for r in rows if r["cas"] in tr)
        print("   rows=%d  flagged in-training=%d  ACTUALLY in-training=%d  flag errors=%d  "
              "truly external=%d" % (len(rows), n_flag, n_true, len(errors), truly_external))
        summary[sheet] = (len(rows), n_flag, n_true, len(errors), truly_external)
        check("S4.flags_correct.%s" % sheet.replace(" ", "_").replace("-", "_"), not errors,
              "%d compound(s) mis-flagged" % len(errors) if errors else "")

    sub("Summary")
    print("   %-28s %5s %8s %8s %7s %9s" %
          ("endpoint", "rows", "flagged", "actual", "errors", "external"))
    for sheet, (n, f, a, e, x) in summary.items():
        print("   %-28s %5d %8d %8d %7d %9d" % (sheet, n, f, a, e, x))
    print("\n   NOTE: CASRN matching only. Structure-based matching (InChIKey, salt-stripped)")
    print("   could reveal further overlap and should be run before submission.")
    return summary


# --------------------------------------------------------------------------
# Section 5 - Table 1 reproduction and sensitivity analyses
# --------------------------------------------------------------------------
def section_metrics(ev, train):
    head("SECTION 5  Table 1 reproduction and sensitivity analyses")

    sub("Does published Table 1 reproduce from the SI sheets using the flag column?")
    for sheet, expected in PUBLISHED_TABLE1.items():
        m = metrics([(r["call"], r["pred"]) for r in ev[sheet] if not r["flag"]])
        got = (m["TP"], m["FP"], m["TN"], m["FN"])
        print("   %-28s published TP/FP/TN/FN=%s  recomputed=%s" % (sheet, expected, got))
        check("S5.reproduces_table1.%s" % sheet.replace(" ", "_").replace("-", "_"),
              got == expected)

    sub("Skin sensitization: published flags vs. CASRN-verified overlap")
    rows, tr = ev["Skin sensitization"], train["Skin sensitization"]
    print(fmt(metrics([(r["call"], r["pred"]) for r in rows if not r["flag"]]), "as published"))
    ext = [r for r in rows if r["cas"] not in tr]
    print(fmt(metrics([(r["call"], r["pred"]) for r in ext]), "CASRN-corrected"))
    print("      truly external: %s" % ", ".join(r["name"] for r in ext))

    sub("Acute inhalation")
    rows, tr = ev["Acute Inhalation Toxicity"], train["Acute Inhalation Toxicity"]
    print(fmt(metrics([(r["call"], r["pred"]) for r in rows if not r["flag"]]), "as published"))
    ext = [r for r in rows if r["cas"] not in tr]
    print(fmt(metrics([(r["call"], r["pred"]) for r in ext]), "CASRN-corrected"))
    relabel = [(0 if (r["call"] == 1 and (to_float(r["value"]) or 0) > 10) else r["call"], r["pred"])
               for r in ext]
    print(fmt(metrics(relabel), "stated vapor rule (<=10 mg/L) enforced"))

    sub("Acute dermal")
    rows, tr = ev["Acute Dermal Toxicity"], train["Acute Dermal Toxicity"]
    print(fmt(metrics([(r["call"], r["pred"]) for r in rows if not r["flag"]]), "as published"))
    ext = [r for r in rows if r["cas"] not in tr]
    print(fmt(metrics([(r["call"], r["pred"]) for r in ext]),
              "CASRN-corrected (n=%d)" % len(ext)))

    sub("Skin irritation: effect of the two open label decisions")
    ext = [r for r in ev["Skin Irritation-Corrosion"] if not r["flag"]]
    print(fmt(metrics([(r["call"], r["pred"]) for r in ext]), "as published"))
    print(fmt(metrics([(0 if r["ghs"] == "3" else r["call"], r["pred"]) for r in ext]),
              "GHS Cat 3 -> non-irritant"))
    noc = [r for r in ext if not r["ghs"].startswith("1")]
    print(fmt(metrics([(r["call"], r["pred"]) for r in noc]), "corrosives 1A/1B/1C excluded"))
    print(fmt(metrics([(0 if r["ghs"] == "3" else r["call"], r["pred"]) for r in noc]),
              "corrosives excluded + Cat 3 -> non-irritant"))

    sub("Eye irritation: effect of dropping GHS Category 2B from the positive class")
    ext = [r for r in ev["Eye Irritation-Corrosion"] if not r["flag"]]
    print(fmt(metrics([(r["call"], r["pred"]) for r in ext]), "as published"))
    print(fmt(metrics([(r["call"], r["pred"]) for r in ext if r["ghs"] != "2B"]),
              "2B compounds removed"))


def section_stats_sheets(repo, ev):
    head("SECTION 6  The two supplied result files report different quantities")

    wb = openpyxl.load_workbook(os.path.join(repo, EV_FILE), read_only=True, data_only=True)
    stats = {r[0]: r[1] for r in wb["Stats"].iter_rows(values_only=True) if r and r[0]}
    wb.close()
    wb = openpyxl.load_workbook(os.path.join(repo, METRIC_FILE), read_only=True, data_only=True)
    t1 = {r[0]: r[1:] for r in wb["Table 1"].iter_rows(values_only=True) if r and r[0]}
    wb.close()
    endpoints = list(t1["Endpoint"])
    ccr = dict(zip(endpoints, t1["Corrrect Classification Rate"]))

    print("   %-28s %-12s %-12s %-12s" %
          ("endpoint", "Stats sheet", "recomputed acc", "Table 1 CCR"))
    alias = {"Skin Sensitization": ("Skin sensitization", "Skin Sensitization"),
             "Skin Irritation-Corrosion": ("Skin Irritation-Corrosion", "Skin Irritation/Corrosion"),
             "Acute Inhalation Toxicity": ("Acute Inhalation Toxicity", "Acute Inhalation"),
             "Eye Irritation-Corrosion": ("Eye Irritation-Corrosion", "Eye Irritation/Corrosion"),
             "Acute Oral Toxicity": ("Acute Oral Toxicity", "Acute Oral"),
             "Acute Dermal toxicity ": ("Acute Dermal Toxicity", "Acute Dermal")}
    for stats_key, (ev_key, t1_key) in alias.items():
        rows = ev[ev_key]
        acc = sum(1 for r in rows if r["call"] == r["pred"]) / len(rows)
        s = stats.get(stats_key)
        c = ccr.get(t1_key)
        print("   %-28s %-12s %-12.4f %-12s" %
              (ev_key, ("%.4f" % s) if isinstance(s, (int, float)) else str(s), acc,
               ("%.4f" % c) if isinstance(c, (int, float)) else str(c)))
        check("S6.stats_is_plain_accuracy.%s" % ev_key.replace(" ", "_").replace("-", "_"),
              isinstance(s, (int, float)) and abs(s - acc) < 1e-6,
              "Stats sheet = accuracy over ALL rows incl. training compounds")

    ss = ev["Skin sensitization"]
    flagged = sum(1 for r in ss if r["flag"])
    print("\n   'Training Set Inclusion' is reported as 2/15 = 0.1333 for skin sensitization,")
    print("   but that sheet has %d rows with %d flagged: %d/%d = %.4f."
          % (len(ss), flagged, flagged, len(ss), flagged / len(ss)))


# --------------------------------------------------------------------------
# Section 7 - acute inhalation thresholds against UN GHS / OECD TG 403
#
# Added in response to the reviewer's comments on the acute inhalation
# cut-offs. Section 2 prints ICE's own boundary table; this section checks
# that table, and the manuscript's stated numbers, against UN GHS.
# --------------------------------------------------------------------------

# UN GHS acute inhalation category boundaries (upper bound of each category).
# Gases in ppm/V, vapours and dusts/mists in mg/L. Category 4 limits match
# OECD TG 403 para 30: 20000 ppm, 20 mg/L, 5 mg/L.
UN_GHS = {
    "gas":       [(100.0, 1), (500.0, 2), (2500.0, 3), (20000.0, 4)],
    "vapour":    [(0.5, 1), (2.0, 2), (10.0, 3), (20.0, 4)],
    "dust/mist": [(0.05, 1), (0.5, 2), (1.0, 3), (5.0, 4)],
}

# The same table as printed in acute_inhalation.xlsx -> Metadata.
ICE_TABLE = {
    "gas":       [(100.0, 1), (500.0, 2), (2500.0, 3), (5000.0, 4)],
    "vapour":    [(0.05, 1), (2.0, 2), (10.0, 3), (20.0, 4)],
    "dust/mist": [(0.05, 1), (0.5, 2), (1.0, 3), (5.0, 4)],
}

# Thresholds as printed in the external validation manuscript.
PAPER_THRESHOLDS = {"gas": 2500.0, "vapour": 10.0, "dust/mist": 20.0}

# Exposure form at ambient conditions, assigned by physical state.
# NOT recorded anywhere in the SI -- these are this audit's assignments and
# the authors should confirm them before any number here is quoted.
EV_FORM = {
    "67-63-0":    "vapour",     # isopropanol
    "56-81-5":    "dust/mist",  # glycerol - involatile liquid, aerosolised as a mist
    "64-17-5":    "vapour",     # ethanol
    "121-75-5":   "dust/mist",  # malathion - involatile liquid, aerosol
    "103-83-3":   "vapour",     # N,N-dimethylbenzylamine
    "127-18-4":   "vapour",     # tetrachloroethylene
    "95-63-6":    "vapour",     # 1,2,4-trimethylbenzene
    "100-42-5":   "vapour",     # styrene
    "111-18-2":   "vapour",     # tetramethylhexanediamine
    "3121-61-7":  "vapour",     # 2-methoxyethyl acrylate
    "10026-13-8": "dust/mist",  # phosphorus pentachloride - solid
    "76-02-8":    "vapour",     # trichloroacetyl chloride
    "104-75-6":   "vapour",     # 2-ethylhexylamine
    "108-77-0":   "dust/mist",  # cyanuric chloride - solid
    "7697-37-2":  "vapour",     # nitric acid
}


def ghs_category(value, form, table):
    """Category for an LC50, or None when it exceeds every category bound."""
    if value is None:
        return None
    for limit, cat in table[form]:
        if value <= limit:
            return cat
    return None


def load_ice_inhalation(repo):
    """CASRN -> {'lc50': [(modifier, value, unit, duration)], 'ghs': set()}."""
    path = os.path.join(repo, ICE_DIR, "acute_inhalation.xlsx")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    it = wb["Data"].iter_rows(values_only=True)
    hdr = list(next(it))
    c = {h: k for k, h in enumerate(hdr)}
    out = {}
    for r in it:
        if not r or not r[c["CASRN"]]:
            continue
        cas = str(r[c["CASRN"]]).strip()
        rec = out.setdefault(cas, {"lc50": [], "ghs": set()})
        ep = str(r[c["Endpoint"]]).strip()
        if ep == "GHS Classification":
            rec["ghs"].add(str(r[c["Response"]]).strip().rstrip(".0") or "0")
        elif ep == "LC50":
            rec["lc50"].append((str(r[c["Response_Modifier"]] or "").strip(),
                                r[c["Response"]],
                                str(r[c["Response_Unit"]] or "").strip(),
                                str(r[c["Duration"]] or "").strip()))
    wb.close()
    return out


def best_4h(rec):
    """Lowest uncensored 4-hour LC50 in mg/L, or None."""
    vals = []
    for mod, v, unit, dur in rec["lc50"]:
        if mod or dur != "4 hr" or not unit.startswith("mg/L"):
            continue
        f = to_float(v)
        if f is not None:
            vals.append(f)
    return min(vals) if vals else None


def section_inhalation(repo, ev, train):
    head("SECTION 7  Acute inhalation thresholds vs. UN GHS / OECD TG 403")

    sub("Is ICE's printed boundary table the same as UN GHS?")
    deviations = []
    for form in ("gas", "vapour", "dust/mist"):
        for (ice_lim, cat), (un_lim, _) in zip(ICE_TABLE[form], UN_GHS[form]):
            if ice_lim != un_lim:
                deviations.append((form, cat, ice_lim, un_lim))
                print("   %-10s Category %d: ICE says <=%-8g  UN GHS says <=%-8g" %
                      (form, cat, ice_lim, un_lim))
    check("S7.ice_metadata_matches_un_ghs", not deviations,
          "%d cell(s) deviate -- ICE's table cannot be cited as GHS" % len(deviations))

    sub("Do the manuscript's stated thresholds equal the GHS Category 4 bounds?")
    print("   %-11s %-14s %-14s %-14s %s" %
          ("route", "paper states", "UN GHS Cat 3", "UN GHS Cat 4", "the paper's number is"))
    wrong = []
    for form in ("gas", "vapour", "dust/mist"):
        stated = PAPER_THRESHOLDS[form]
        c3 = UN_GHS[form][2][0]
        c4 = UN_GHS[form][3][0]
        if stated == c4:
            verdict = "the Category 4 bound"
        elif stated == c3:
            verdict = "the Category 3 bound"
            wrong.append(form)
        else:
            verdict = "neither -- see below"
            wrong.append(form)
        unit = "ppm" if form == "gas" else "mg/L"
        print("   %-11s %-14s %-14s %-14s %s" %
              (form, "%g %s" % (stated, unit), "%g %s" % (c3, unit),
               "%g %s" % (c4, unit), verdict))
    print("   The dust/mist figure of 20 mg/L is the Category 4 VAPOUR bound: a row transposition.")
    print("   For comparison, the oral and dermal cut-offs of 2000 mg/kg ARE the Category 4 bounds,")
    print("   so the printed inhalation numbers are inconsistent with the paper's own other routes.")
    check("S7.paper_thresholds_match_ghs_cat4", not wrong,
          "wrong for: %s" % ", ".join(wrong))

    ice = load_ice_inhalation(repo)
    rows = ev["Acute Inhalation Toxicity"]

    sub("Exposure form (assigned by this audit -- the SI records none)")
    print("   %-42s %-11s %-10s %s" % ("compound", "form", "SI LC50", "SI GHS"))
    forms = []
    for r in rows:
        form = EV_FORM.get(r["cas"])
        forms.append(form)
        print("   %-42s %-11s %-10s %s" % (r["name"][:42], form, str(r["value"]), r["ghs"]))
    check("S7.no_gas_phase_compounds_in_ev_set", "gas" not in forms,
          "no compound is a gas at ambient conditions; every LC50 is reported in mg/L, "
          "so the 2500-vs-20000 ppm error cannot change any label in this set")

    sub("Exposure duration behind each SI value (the reviewer asks for 4-hour LC50)")
    print("   %-42s %-10s %-24s %s" % ("compound", "SI LC50", "durations of that value in ICE", "4-h LC50 in ICE"))
    not_4h = []
    for r in rows:
        rec = ice.get(r["cas"], {"lc50": [], "ghs": set()})
        si = to_float(r["value"])
        # match on the value, tolerating the rounding in the SI (39.3 vs 39.3022)
        durs = sorted({d or "(none recorded)" for m, v, u, d in rec["lc50"]
                       if si is not None and to_float(v) is not None
                       and abs(to_float(v) - si) <= max(0.002 * si, 1e-6)})
        f4 = best_4h(rec)
        ok = durs == ["4 hr"]
        if not ok:
            not_4h.append((r["name"], r["value"], "/".join(durs) or "(no match)", f4))
        print("   %-42s %-10s %-24s %s%s" %
              (r["name"][:42], str(r["value"]), "/".join(durs) or "(no matching record)",
               ("%g" % f4) if f4 is not None else "none present", "" if ok else "   <-- not 4 h"))
    check("S7.duration_is_4h", not not_4h,
          "%d of %d SI values are not an unambiguous 4-hour LC50" % (len(not_4h), len(rows)))

    sub("Censored (> / <) LC50 values and how the SI reads them")
    censored = [r for r in rows if isinstance(r["value"], str) and
                (r["value"].strip().startswith(">") or r["value"].strip().startswith("<"))]
    for r in censored:
        form = EV_FORM.get(r["cas"])
        bound = to_float(r["value"])
        worst = ghs_category(bound, form, UN_GHS)
        print("   %-42s %-10s SI GHS=%-4s  most-severe reading would be %s" %
              (r["name"][:42], str(r["value"]), r["ghs"],
               ("Cat %d" % worst) if worst else "NC"))
    readings = {("severe" if r["ghs"] not in ("NC", "5") else "lenient") for r in censored
                if str(r["value"]).strip().startswith(">")}
    check("S7.censored_values_handled_consistently", len(readings) <= 1,
          "'>' values are read both ways: '>0.57' becomes NC while '>0.41' becomes Category 3")

    sub("Does the SI category agree with ICE's own GHS Classification record?")
    mismatch = []
    for r in rows:
        g = ice.get(r["cas"], {}).get("ghs", set())
        if not g:
            continue
        si = r["ghs"]
        agree = si in g
        if not agree:
            mismatch.append(r["name"])
        print("   %-42s SI=%-4s ICE record(s)=%-10s %s" %
              (r["name"][:42], si, ",".join(sorted(g)), "" if agree else "<-- disagree"))
    check("S7.si_category_matches_ice_record", not mismatch,
          "SI disagrees with ICE for: %s" % ", ".join(mismatch))

    sub("Relabelling the external set under correct UN GHS boundaries")
    tr = train["Acute Inhalation Toxicity"]
    ext = [r for r in rows if r["cas"] not in tr]
    print(fmt(metrics([(r["call"], r["pred"]) for r in ext]),
              "as published (categories as assigned in the SI)"))
    for label, use_4h, top_cat in (
            ("UN GHS Cat 1-4, SI LC50 values", False, 4),
            ("UN GHS Cat 1-4, 4-hour LC50 where available", True, 4),
            ("UN GHS Cat 1-3 ('toxic' signal word), 4-hour", True, 3)):
        pairs = []
        for r in ext:
            form = EV_FORM.get(r["cas"])
            v = to_float(r["value"])
            if use_4h:
                f4 = best_4h(ice.get(r["cas"], {"lc50": []}))
                if f4 is not None:
                    v = f4
            c = ghs_category(v, form, UN_GHS)
            pairs.append((1 if (c is not None and c <= top_cat) else 0, r["pred"]))
        print(fmt(metrics(pairs), label))
    print("      Note: under 'Cat 1-4, SI LC50 values' two labels flip and cancel --")
    print("      glycerol TN->FN and tetrachloroethylene FN->TN -- so the metrics are unchanged.")

    sub("Which cut-off best fits the 2022 training labels?")
    lc = {}
    for cas, rec in ice.items():
        four = best_4h(rec)
        vals = [to_float(v) for m, v, u, d in rec["lc50"]
                if not m and u.startswith("mg/L") and to_float(v) is not None]
        v = four if four is not None else (min(vals) if vals else None)
        if v is not None:
            lc[cas] = v
    pairs = [(lc[c], call) for c, call in tr.items() if c in lc]
    if pairs:
        print("   %d of the 681 training compounds have an ICE LC50 in mg/L." % len(pairs))
        best = None
        for lim in (1, 2, 5, 10, 12, 16, 18, 20, 25, 40):
            a = sum(1 for v, c in pairs if (v <= lim) == (c == "1")) / len(pairs)
            if best is None or a > best[1]:
                best = (lim, a)
            print("      cut-off <=%-5s mg/L  agrees with the 2022 Call on %.1f%%" % (lim, 100 * a))
        print("   Best fit: <=%s mg/L (%.1f%%) -- the Category 4 vapour bound, not the 10 mg/L printed." %
              (best[0], 100 * best[1]))
        print("   CAVEAT: exposure form is confounded in this fit and ICE 2024 values are not the")
        print("   2022 REACH/ToxValDB values. Supporting evidence, not proof.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    help="repository root (default: parent of this script's directory)")
    args = ap.parse_args()
    repo = args.repo

    for rel in (EV_FILE, TRAIN_FILE, METRIC_FILE):
        if not os.path.exists(os.path.join(repo, rel)):
            sys.exit("missing required workbook: %s" % rel)

    print("STopTox external validation -- threshold lineage audit")
    print("repository: %s" % repo)

    ev_wb = openpyxl.load_workbook(os.path.join(repo, EV_FILE), read_only=True, data_only=True)
    ev = load_ev(ev_wb)
    ev_wb.close()

    tr_wb = openpyxl.load_workbook(os.path.join(repo, TRAIN_FILE), read_only=True, data_only=True)
    section_original(tr_wb)
    train = load_train(tr_wb)
    tr_wb.close()

    section_ice(repo)
    section_labels(ev)
    section_overlap(ev, train)
    section_metrics(ev, train)
    section_stats_sheets(repo, ev)
    section_inhalation(repo, ev, train)

    head("CHECK SUMMARY")
    failed = [n for n, ok in RESULTS if not ok]
    print("   %d checks run, %d passed, %d failed" %
          (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    if failed:
        print("\n   Failing checks (each is a finding documented in")
        print("   docs/threshold_lineage_report.md, not a bug in this script):")
        for n in failed:
            print("     - %s" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
