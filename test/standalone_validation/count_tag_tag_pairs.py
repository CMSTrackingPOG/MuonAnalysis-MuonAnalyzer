"""Tag-tag topology in the standalone TnP ntuple.

For Z-peak events with two pairs where each muon is the tag of one pair and the probe of the other,
print how far the standalone probe kinematics are from the other tag. The analyzer's TagAndTagPair
check discards a pair only if they agree within 1e-5 in pt, eta and phi.
"""
import argparse
from collections import defaultdict

import numpy as np
import uproot

TREE_NAME = "muon/StandAloneEvents"
Z_PEAK = (81.0, 101.0)
SAME_MUON_DETA = 0.05  # loose association to recognise the same physical muon in the two pairs
TAG_TAG_TOLERANCE = 1e-5  # tolerance used in StandAloneMuonFullAODAnalyzer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    columns = ["run", "event", "pair_mass", "tag_pt", "tag_eta", "tag_phi", "probe_pt", "probe_eta", "probe_phi"]
    for path in args.files:
        pairs = uproot.open(path)[TREE_NAME].arrays(columns, library="np")
        pairs_per_event = defaultdict(list)
        for i in range(len(pairs["event"])):
            if Z_PEAK[0] < pairs["pair_mass"][i] < Z_PEAK[1]:
                pairs_per_event[(pairs["run"][i], pairs["event"][i])].append(i)

        d_pt, d_eta, d_phi = [], [], []
        for indices in pairs_per_event.values():
            if len(indices) != 2:
                continue
            first, second = indices
            if not (abs(pairs["probe_eta"][first] - pairs["tag_eta"][second]) < SAME_MUON_DETA
                    and abs(pairs["probe_eta"][second] - pairs["tag_eta"][first]) < SAME_MUON_DETA):
                continue
            for probe_idx, tag_idx in [(first, second), (second, first)]:
                d_pt.append(abs(pairs["probe_pt"][probe_idx] - pairs["tag_pt"][tag_idx]))
                d_eta.append(abs(pairs["probe_eta"][probe_idx] - pairs["tag_eta"][tag_idx]))
                d_phi.append(abs(pairs["probe_phi"][probe_idx] - pairs["tag_phi"][tag_idx]))

        n_pairs = sum(len(v) for v in pairs_per_event.values())
        d_pt, d_eta, d_phi = map(np.array, (d_pt, d_eta, d_phi))
        print(f"\n{path}: Z-peak pairs {n_pairs} in {len(pairs_per_event)} events; "
              f"tag-tag events counted twice: {len(d_pt) // 2} ({len(d_pt)} pairs)")
        if len(d_pt):
            within = (d_pt < TAG_TAG_TOLERANCE) & (d_eta < TAG_TAG_TOLERANCE) & (d_phi < TAG_TAG_TOLERANCE)
            print(f"  |SA probe - other tag|: min dpt {d_pt.min():.4f} GeV, median dpt {np.median(d_pt):.3f} GeV, "
                  f"min deta {d_eta.min():.5f}, min dphi {d_phi.min():.5f}; pairs within 1e-5 in all three: {within.sum()}")


if __name__ == "__main__":
    main()
