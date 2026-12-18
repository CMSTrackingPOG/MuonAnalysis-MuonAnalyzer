"""Generator-truth tracking efficiency from the GenTruthEvents tree (one entry per generated probe muon):
efficiency of probe_isTrkMatch in bins of the generated probe variables, with Clopper-Pearson limits
(always inside [0, 1]); optionally only for probes with a reconstructed standalone muon; optional comparison
of two files (e.g. AOD vs MiniAOD on the same events) entry by entry.

With --json and --config (the spark config, for the binnings), it also writes the efficiency in the binnings of the
T&P results (eta, pt, phi, nvtx, each integrated over the other variables), for make_plots_cms.py --gen-truth.
Inputs can be files or directories (searched recursively)."""
import argparse
import glob
import json
import os

import numpy as np
import uproot
from scipy.stats import beta

TREE = "muon/GenTruthEvents"
BINNINGS = {
    "probe_genEta": [-2.4, -2.1, -1.6, -1.1, -0.9, -0.6, -0.3, -0.2, 0.2, 0.3, 0.6, 0.9, 1.1, 1.6, 2.1, 2.4],
    "probe_genPt": [10, 15, 20, 25, 30, 40, 50, 60, 120, 200],
    "nVertices": [0.5, 10.5, 20.5, 30.5, 40.5, 50.5, 70.5],
}
CONFIDENCE = 0.68
# T&P binning name (spark config / prepare output) -> (generated variable, binned config variable, integrated ones)
TNP_BINNINGS = {
    "eta_pt_onebin": ("probe_genEta", "eta", ["pt_onebin"]),
    "pt_eta_onebin": ("probe_genPt", "pt", ["eta_onebin"]),
    "phi_pt_onebin_eta_onebin": ("probe_genPhi", "phi", ["pt_onebin", "eta_onebin"]),
    "nvtx_pt_onebin_eta_onebin": ("nVertices", "nvtx", ["pt_onebin", "eta_onebin"]),
}
INTEGRATED_VARIABLE = {"pt_onebin": "probe_genPt", "eta_onebin": "probe_genEta"}


def clopper_pearson(passed, total):
    alpha = 1 - CONFIDENCE
    low = beta.ppf(alpha / 2, passed, total - passed + 1) if passed > 0 else 0.0
    high = beta.ppf(1 - alpha / 2, passed + 1, total - passed) if passed < total else 1.0
    return low, high


def efficiency_table(arrays, variable, edges, mask):
    values = arrays[variable]
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        in_bin = mask & (values >= lo) & (values < hi)
        total = int(in_bin.sum())
        passed = int((in_bin & arrays["probe_isTrkMatch"]).sum())
        if total == 0:
            rows.append((lo, hi, total, np.nan, np.nan, np.nan))
            continue
        low, high = clopper_pearson(passed, total)
        eff = passed / total
        rows.append((lo, hi, total, eff, eff - low, high - eff))
    return rows


def tnp_binning_tables(arrays, config_path, base_mask):
    """Efficiency in the T&P binnings: {binning: [[low, high, eff, symmetric error], ...]}."""
    binning = json.load(open(config_path))["binning"]
    tables = {}
    for name, (variable, binned, integrated) in TNP_BINNINGS.items():
        mask = base_mask.copy()
        for config_name in integrated:  # e.g. 10 < pT < 120 GeV for the eta binning
            low, high = binning[config_name][0], binning[config_name][-1]
            mask &= (arrays[INTEGRATED_VARIABLE[config_name]] >= low) & (arrays[INTEGRATED_VARIABLE[config_name]] < high)
        rows = efficiency_table(arrays, variable, binning[binned], mask)
        tables[name] = [[lo, hi, eff, 0.5 * (down + up)] for lo, hi, total, eff, down, up in rows if total > 0]
    return tables


def input_files(paths):
    files = []
    for path in paths:
        files += sorted(glob.glob(os.path.join(path, "**", "*.root"), recursive=True)) if os.path.isdir(path) else [path]
    return files


def print_table(title, rows):
    print(f"  {title}")
    for lo, hi, total, eff, down, up in rows:
        print(f"    [{lo:g}, {hi:g}]  N={total:6d}  eff = {eff*100:8.3f} -{down*100:6.3f} +{up*100:6.3f} %")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", help="ROOT files with muon/GenTruthEvents (or directories)")
    parser.add_argument("--json", help="write the efficiency in the T&P binnings to this JSON (all inputs together)")
    parser.add_argument("--config", help="spark config with the binnings (needed with --json)")
    parser.add_argument("--all-probes", action="store_true",
                        help="JSON: all generated probes (default: only probes with a reconstructed standalone muon, "
                             "as in the T&P measurement)")
    args = parser.parse_args()

    if args.json:
        if not args.config:
            parser.error("--json needs --config")
        arrays = uproot.concatenate([f + ":" + TREE for f in input_files(args.files)], library="np")
        base = np.ones(len(arrays["event"]), dtype=bool) if args.all_probes else arrays["probe_hasSA"].astype(bool)
        tables = tnp_binning_tables(arrays, args.config, base)
        with open(args.json, "w") as out:
            json.dump(tables, out, indent=1)
        print(f"{args.json}: {len(arrays['event'])} generated probes, {int(base.sum())} used; binnings {list(tables)}")
        return

    loaded = {}
    for path in args.files:
        arrays = uproot.open(path)[TREE].arrays(library="np")
        loaded[path] = arrays
        all_probes = np.ones(len(arrays["event"]), dtype=bool)
        with_sa = arrays["probe_hasSA"].astype(bool)
        print(f"\n#### {path}: {len(arrays['event'])} generated probes, {with_sa.sum()} with a standalone muon")
        for label, mask in [("all generated probes", all_probes), ("probes with a standalone muon", with_sa)]:
            n, p = int(mask.sum()), int((mask & arrays["probe_isTrkMatch"]).sum())
            low, high = clopper_pearson(p, n)
            print(f"  {label}: eff = {p/n*100:.3f} -{(p/n-low)*100:.3f} +{(high-p/n)*100:.3f} %  ({p}/{n})")
        for variable, edges in BINNINGS.items():
            print_table(f"vs {variable} (all generated probes)", efficiency_table(arrays, variable, edges, all_probes))

    if len(args.files) == 2:
        first, second = (loaded[p] for p in args.files)

        def keyed(arrays):
            return {(int(r), int(e), int(c)): bool(m) for r, e, c, m in
                    zip(arrays["run"], arrays["event"], arrays["probe_genCharge"], arrays["probe_isTrkMatch"])}
        a, b = keyed(first), keyed(second)
        common = set(a) & set(b)
        diff = sum(a[k] != b[k] for k in common)
        print(f"\n#### entry by entry: {len(a)} vs {len(b)} probes, common {len(common)}, "
              f"different isTrkMatch {diff}, only first {len(set(a) - set(b))}, only second {len(set(b) - set(a))}")


if __name__ == "__main__":
    main()
