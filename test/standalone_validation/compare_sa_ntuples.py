"""Compare standalone-muon TnP ntuples (tree muon/StandAloneEvents): AOD vs MiniAOD, before vs after the fix.

For each input prints number of pairs, tracking efficiency (probe_isTrkMatch) and fake-match
fraction (probeSA_isTrkMatch) in the resonance peak (--peak, default Z) and per |eta| region, and for the AOD/MiniAOD pair of the
same label the per-pair agreement of the match flag on common (run, event, probe) pairs.
"""
import argparse

import numpy as np
import uproot

TREE_NAME = "muon/StandAloneEvents"
BRANCHES = ["run", "ls", "event", "pair_mass", "probe_pt", "probe_eta", "probe_phi", "tag_pt",
            "probe_isTrkMatch", "probeSA_isTrkMatch"]
Z_PEAK = (81.0, 101.0)
ETA_REGIONS = {"barrel |eta|<0.9": (0.0, 0.9), "overlap 0.9-1.2": (0.9, 1.2), "endcap 1.2-2.4": (1.2, 2.4)}


def load_pairs(path):
    arrays = uproot.open(path)[TREE_NAME].arrays(BRANCHES, library="np")
    return arrays


def fraction(flags):
    if len(flags) == 0:
        return float("nan"), 0.0
    eff = flags.mean()
    err = np.sqrt(eff * (1 - eff) / len(flags))
    return eff, err


def summarize(label, pairs, peak=Z_PEAK):
    in_peak = (pairs["pair_mass"] > peak[0]) & (pairs["pair_mass"] < peak[1])
    print(f"\n### {label}: {len(pairs['event'])} pairs, {in_peak.sum()} in peak {peak}")
    rows = {"all |eta|<2.4": np.abs(pairs["probe_eta"]) < 2.4}
    for name, (lo, hi) in ETA_REGIONS.items():
        rows[name] = (np.abs(pairs["probe_eta"]) >= lo) & (np.abs(pairs["probe_eta"]) < hi)
    print(f"{'region':20s} {'N':>7s} {'eff (isTrkMatch)':>22s} {'fake (probeSA_isTrkMatch)':>28s}")
    for name, region in rows.items():
        selected = in_peak & region
        eff, eff_err = fraction(pairs["probe_isTrkMatch"][selected].astype(float))
        fake, fake_err = fraction(pairs["probeSA_isTrkMatch"][selected].astype(float))
        print(f"{name:20s} {selected.sum():7d} {eff:12.4f} +- {eff_err:.4f} {fake:16.4f} +- {fake_err:.4f}")


def pair_keys(pairs):
    # probe identified by its standalone kinematics rounded, to match AOD and MiniAOD pairs
    return [(int(r), int(e), round(float(eta), 2), round(float(phi), 2))
            for r, e, eta, phi in zip(pairs["run"], pairs["event"], pairs["probe_eta"], pairs["probe_phi"])]


def compare_formats(label, aod, mini):
    aod_index = {k: i for i, k in enumerate(pair_keys(aod))}
    mini_index = {k: i for i, k in enumerate(pair_keys(mini))}
    common = sorted(set(aod_index) & set(mini_index))
    print(f"\n### {label}: AOD vs MiniAOD pairs: AOD {len(aod_index)}, MiniAOD {len(mini_index)}, common {len(common)}")
    if not common:
        return
    aod_flag = np.array([aod["probe_isTrkMatch"][aod_index[k]] for k in common], dtype=bool)
    mini_flag = np.array([mini["probe_isTrkMatch"][mini_index[k]] for k in common], dtype=bool)
    print(f"  isTrkMatch  both {np.sum(aod_flag & mini_flag)}, only AOD {np.sum(aod_flag & ~mini_flag)}, "
          f"only MiniAOD {np.sum(~aod_flag & mini_flag)}, neither {np.sum(~aod_flag & ~mini_flag)}")
    aod_fake = np.array([aod["probeSA_isTrkMatch"][aod_index[k]] for k in common], dtype=bool)
    mini_fake = np.array([mini["probeSA_isTrkMatch"][mini_index[k]] for k in common], dtype=bool)
    print(f"  fake match  both {np.sum(aod_fake & mini_fake)}, only AOD {np.sum(aod_fake & ~mini_fake)}, "
          f"only MiniAOD {np.sum(~aod_fake & mini_fake)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", nargs="+", default=["orig", "fix"],
                        help="labels of sa_<label>_aod.root / sa_<label>_mini.root files")
    parser.add_argument("--dir", default=".", help="directory with the sa_<label>_{aod,mini}.root files")
    parser.add_argument("--peak", nargs=2, type=float, default=Z_PEAK, metavar=("LOW", "HIGH"),
                        help="pair-mass window (GeV), e.g. 2.8 3.4 for the J/psi")
    args = parser.parse_args()

    for label in args.labels:
        aod = load_pairs(f"{args.dir}/sa_{label}_aod.root")
        mini = load_pairs(f"{args.dir}/sa_{label}_mini.root")
        summarize(f"{label} AOD", aod, args.peak)
        summarize(f"{label} MiniAOD", mini, args.peak)
        compare_formats(label, aod, mini)


if __name__ == "__main__":
    main()
