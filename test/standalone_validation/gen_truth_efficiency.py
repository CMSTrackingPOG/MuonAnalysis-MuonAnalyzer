"""Generator-truth tracking efficiency from the GenTruthEvents tree (one entry per generated probe muon):
efficiency of probe_isTrkMatch in bins of the generated probe variables, with Clopper-Pearson limits
(always inside [0, 1]); optionally only for probes with a reconstructed standalone muon; optional comparison
of two files (e.g. AOD vs MiniAOD on the same events) entry by entry."""
import argparse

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


def print_table(title, rows):
    print(f"  {title}")
    for lo, hi, total, eff, down, up in rows:
        print(f"    [{lo:g}, {hi:g}]  N={total:6d}  eff = {eff*100:8.3f} -{down*100:6.3f} +{up*100:6.3f} %")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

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
