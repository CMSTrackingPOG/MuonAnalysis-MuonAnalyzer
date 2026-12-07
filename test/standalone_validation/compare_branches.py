"""Branch-by-branch comparison of the standalone T&P ntuple in AOD and MiniAOD on the same events:
common pairs matched by (run, event, probe eta/phi); for every numeric branch the fraction of pairs with
identical values and the size of the differences; pairs present in only one format, with the reason."""
import argparse

import numpy as np
import uproot

TREE = "muon/StandAloneEvents"
KEY_PRECISION = 3  # probe eta/phi rounding used to pair the two formats


def load(path):
    tree = uproot.open(path)[TREE]
    names = [n for n, b in tree.items() if b.typename in ("float", "double", "int32_t", "uint32_t", "bool", "int64_t")]
    return tree.arrays(names, library="np")


def keys(arrays):
    return [(int(r), int(e), round(float(eta), KEY_PRECISION), round(float(phi), KEY_PRECISION))
            for r, e, eta, phi in zip(arrays["run"], arrays["event"], arrays["probe_eta"], arrays["probe_phi"])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aod")
    parser.add_argument("mini")
    parser.add_argument("--show", type=int, default=45, help="number of differing branches to print")
    args = parser.parse_args()

    aod, mini = load(args.aod), load(args.mini)
    aod_index = {k: i for i, k in enumerate(keys(aod))}
    mini_index = {k: i for i, k in enumerate(keys(mini))}
    common = sorted(set(aod_index) & set(mini_index))
    ia = np.array([aod_index[k] for k in common])
    im = np.array([mini_index[k] for k in common])
    print(f"pairs: AOD {len(aod_index)}, MiniAOD {len(mini_index)}, common {len(common)}")

    rows = []
    for name in sorted(set(aod) & set(mini)):
        a, m = aod[name][ia].astype(float), mini[name][im].astype(float)
        same = np.isclose(a, m, rtol=1e-5, atol=1e-6) | (np.isnan(a) & np.isnan(m))
        if same.all():
            continue
        diff = np.abs(a - m)[~same]
        rows.append((1 - same.mean(), name, np.median(diff), np.max(diff), np.mean(a), np.mean(m)))
    identical = len(set(aod) & set(mini)) - len(rows)
    print(f"branches in both: {len(set(aod) & set(mini))}, identical on all common pairs: {identical}, different: {len(rows)}")
    print(f"{'branch':42s} {'% pairs differ':>14s} {'median |diff|':>14s} {'max |diff|':>11s} {'mean AOD':>10s} {'mean Mini':>10s}")
    for frac, name, med, mx, ma, mm in sorted(rows, reverse=True)[:args.show]:
        print(f"{name:42s} {frac*100:13.2f}% {med:14.4g} {mx:11.4g} {ma:10.4g} {mm:10.4g}")
    only = {"AOD": sorted(set(aod_index) - set(mini_index)), "MiniAOD": sorted(set(mini_index) - set(aod_index))}
    for fmt, missing in only.items():
        arrays, index = (aod, aod_index) if fmt == "AOD" else (mini, mini_index)
        events = {(r, e) for r, e, _, _ in missing}
        other_events = {(r, e) for r, e, _, _ in (mini_index if fmt == "AOD" else aod_index)}
        in_other = sum(1 for ev in events if ev in other_events)
        print(f"pairs only in {fmt}: {len(missing)} in {len(events)} events ({in_other} of these events have other pairs in the other format)")
        for k in missing[:5]:
            i = index[k]
            print(f"   run {k[0]} event {k[1]} probe eta {k[2]} phi {k[3]} pt {arrays['probe_pt'][i]:.1f} tag pt {arrays['tag_pt'][i]:.1f} "
                  f"tag eta {arrays['tag_eta'][i]:.2f} mass {arrays['pair_mass'][i]:.1f} ntag {arrays['ntag'][i]}")


if __name__ == "__main__":
    main()
