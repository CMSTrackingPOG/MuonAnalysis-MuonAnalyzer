"""Effect on the tracking efficiency of excluding tag-tag pairs ("exclude pairs where muons can interchange roles").

Counting: in the Z peak, efficiency = matched probes / all probes, with all pairs (tag-tag events
counted twice, current code) and after dropping both pairs of tag-tag events (Jan-Mar 2024 code).
"""
import argparse
from collections import defaultdict

import numpy as np
import uproot

TREE_NAME = "muon/StandAloneEvents"
Z_PEAK = (81.0, 101.0)
SAME_MUON_DETA = 0.05


def efficiency(flags):
    eff = flags.mean()
    return eff, np.sqrt(eff * (1 - eff) / len(flags))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    for path in args.files:
        pairs = uproot.open(path)[TREE_NAME].arrays(
            ["run", "event", "pair_mass", "tag_eta", "probe_eta", "probe_isTrkMatch"], library="np")
        pairs_per_event = defaultdict(list)
        for i in range(len(pairs["event"])):
            if Z_PEAK[0] < pairs["pair_mass"][i] < Z_PEAK[1]:
                pairs_per_event[(pairs["run"][i], pairs["event"][i])].append(i)

        all_pairs, tag_tag_pairs = [], set()
        for indices in pairs_per_event.values():
            all_pairs.extend(indices)
            if len(indices) == 2:
                first, second = indices
                if (abs(pairs["probe_eta"][first] - pairs["tag_eta"][second]) < SAME_MUON_DETA
                        and abs(pairs["probe_eta"][second] - pairs["tag_eta"][first]) < SAME_MUON_DETA):
                    tag_tag_pairs.update(indices)
        kept = [i for i in all_pairs if i not in tag_tag_pairs]
        matched = pairs["probe_isTrkMatch"].astype(float)

        eff_all, err_all = efficiency(matched[all_pairs])
        eff_kept, err_kept = efficiency(matched[kept])
        eff_tt = matched[sorted(tag_tag_pairs)].mean() if tag_tag_pairs else float("nan")
        print(f"{path}: all pairs {len(all_pairs)} eff {eff_all:.4f} +- {err_all:.4f} | "
              f"tag-tag pairs {len(tag_tag_pairs)} (eff {eff_tt:.4f}) | "
              f"without tag-tag {len(kept)} eff {eff_kept:.4f} +- {err_kept:.4f} | "
              f"inefficiency ratio {(1 - eff_kept) / (1 - eff_all):.2f}")


if __name__ == "__main__":
    main()
