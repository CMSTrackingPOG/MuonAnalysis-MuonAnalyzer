# Validation of the standalone-muon tag-and-probe ntuplizer

How to reproduce the checks of the standalone-muon tracking-efficiency ntuples:
- AOD vs MiniAOD on the same events;
- tag-tag pairs;
- generator truth.

The spark part (efficiencies, fits, corrections) is documented in the spark_tnp branch `trkpog-sa-2024`.

## Setup

```bash
cmsrel CMSSW_16_0_1 && cd CMSSW_16_0_1/src && cmsenv
git clone -b standalone-miniaod-aod-sync https://github.com/CMSTrackingPOG/MuonAnalysis-MuonAnalyzer.git MuonAnalysis/MuonAnalyzer
scram b -j 8
voms-proxy-init --rfc --voms cms -valid 192:00
VAL=$CMSSW_BASE/src/MuonAnalysis/MuonAnalyzer/test/standalone_validation
mkdir -p /tmp/$USER/sa_validation && cd /tmp/$USER/sa_validation
```

Write the outputs on local disk. When an EOS area is over quota, cmsRun fails with `FatalRootError ... TStorageFactoryFile::Write`.

To read the outputs with the Python scripts you need `uproot`, `numpy` and `scipy`, for example from an LCG view or the spark_tnp `start.sh` environment.

## 1. AOD vs MiniAOD on the same events

The ntuplizer runs on the same lumi sections in AOD and in MiniAOD (`run_same_events.sh` + `run_same_events_cfg.py`).

**Data.** 2024C, run 379470, LS 100–101 (4797 events), reprocessing `2024CDEReprocessing-v1`:

```bash
export TNP_LUMIS=379470:100-379470:101
bash $VAL/run_same_events.sh data False 150X_dataRun3_v2 \
  root://cms-xrd-global.cern.ch//store/data/Run2024C/Muon0/AOD/2024CDEReprocessing-v1/2550000/e6225981-d9c9-4787-91b6-07014e8a864c.root \
  root://cms-xrd-global.cern.ch//store/data/Run2024C/Muon0/MINIAOD/2024CDEReprocessing-v1/2550000/e9ecd931-b135-444c-ab09-151b37f2a205.root
```

**MC.** DY 2024: two AODSIM files and their MINIAODv6 daughter, restricted to the lumi sections of the two AODSIM files (18 206 events):

```bash
export TNP_LUMI_FILE=$VAL/dy2024_validation_lumis.txt TNP_RUN=1
A=root://cms-xrd-global.cern.ch//store/mc/RunIII2024Summer24DRPremix/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/AODSIM/140X_mcRun3_2024_realistic_v26-v6/90008
bash $VAL/run_same_events.sh dy True 150X_mcRun3_2024_realistic_v2 \
  $A/5c3c7e3e-345d-4acd-8eee-3a2dfe2859b9.root,$A/ca959085-5c0f-463f-bd2f-03e564018327.root \
  root://cms-xrd-global.cern.ch//store/mc/RunIII2024Summer24MiniAODv6/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/MINIAODSIM/150X_mcRun3_2024_realistic_v2-v6/90001/1e7e454d-508f-4310-92a9-146dffb86e5a.root
```

How the lumi list was made, if you want to use other files: `dasgoclient -query="lumi file=<AODSIM file>"` for each AODSIM file, and `dasgoclient -query="parent file=<MiniAOD file>"` to find the AODSIM parents of a MiniAOD file.

Add `isOnlySeeded=True` at the end of the command for the tracker-only seeded collection.

**Comparison:**

```bash
python3 $VAL/compare_sa_ntuples.py --labels data dy   # efficiency and fake rate in the Z peak, pair by pair
python3 $VAL/compare_branches.py sa_dy_aod.root sa_dy_mini.root   # every branch on the common pairs
```

**Expected results** (Z peak 81–101 GeV):

| | AOD | MiniAOD | pair by pair |
|---|---|---|---|
| DY MC, all tracks | 99.90% | 99.90% | 12 874 common pairs, `probe_isTrkMatch` identical |
| DY MC, tracker-only seeded | 99.30% | 99.27% | no differences |
| data, all tracks | 97.7 ± 1.1% | 97.6 ± 1.2% | 263 common pairs, 1 + 1 different |
| fake rate (`probeSA_isTrkMatch`) | ~0.6% data, ~0 MC | same | |

**Differences that are expected:**
- `probe_trkPt` (~0.007 GeV) and the trigger-object η/φ (~1e-4): MiniAOD packing.
- `nmuons`: `slimmedMuons` vs `muons`.
- `npairs`, `fromFullAOD`, `probe_numofassoctrks`: filled differently by construction.
- `*_relIso04`: different track collections in the two formats.
- About 30 pairs out of 12 900 present only in AOD: different tags. The tag trigger matching uses filter objects in AOD and the PAT path in MiniAOD.

## 2. Tag-tag pairs

Events where both muons pass the tag selection must give two pairs. This is the unbiased estimator: ε = (2N_TT + N_TP)/(2N_TT + N_TP + N_TF).

```bash
python3 $VAL/count_tag_tag_pairs.py sa_dy_aod.root sa_dy_mini.root      # TT events counted twice, SA probe vs other tag
python3 $VAL/tag_tag_exclusion_effect.py sa_dy_aod.root sa_dy_mini.root # efficiency with / without TT pairs
TNP_DEBUG=1 TNP_LUMIS=379470:100-379470:101 cmsRun $VAL/run_same_events_cfg.py resonance=Z isMC=False era=Run2024 \
  isStandAlone=True includeJets=False isFullAOD=True globalTag=150X_dataRun3_v2 inputFiles=<AOD file above> \
  outputFile=$PWD/sa_debug.root > log_debug.txt 2>&1
grep -c "Disregarded a tag-tag pair" log_debug.txt    # expected 0 (the TagAndTagPair check never fires)
```

**Expected:**
- **DY MC:** about 70% of the Z-peak pairs come from TT events counted twice.
- **Removing the TT pairs** would give 99.79% instead of 99.94%, i.e. the inefficiency ×3.

## 3. Generator truth (MC)

With `genTruth=True` the ntuplizer also writes the tree `muon/GenTruthEvents`, with one entry per generated muon from the Z used as probe:
- the probe muon has p_T > 10 GeV and |η| < 2.4;
- the other generated muon must be matched to a reconstructed tag;
- the probe is matched to a track with the same criteria as the standalone probes;
- `probe_hasSA` tells whether the generated probe also has a reconstructed standalone muon.

```bash
export TNP_LUMI_FILE=$VAL/dy2024_validation_lumis.txt TNP_RUN=1
bash $VAL/run_same_events.sh gen True 150X_mcRun3_2024_realistic_v2 <AOD files as above> <MiniAOD file as above> genTruth=True
python3 $VAL/gen_truth_efficiency.py sa_gen_aod.root sa_gen_mini.root
```

The script prints the efficiency with Clopper-Pearson limits (inside [0, 1]), overall and vs η, p_T and nPV, both for all generated probes and for those with a standalone muon, and the AOD vs MiniAOD agreement entry by entry.

**Expected:** on the DY 2024 sample above,

| | AOD | MiniAOD |
|---|---|---|
| all generated probes | 99.83 (−0.04 +0.04)% (12 900 probes) | 99.81 (−0.05 +0.04)% (12 865) |
| probes with a standalone muon | 99.84% | 99.86% |

- **Entry by entry:** 12 865 common probes, 2 with a different match.
- **Consistency with the T&P:** compatible with the tag-and-probe efficiency on the same MC (99.90% in the Z peak).

Differences with the study in CMS-DP-2024-054:
- **Probe:** there it was always the μ⁺ (`genmu2`, not the subleading muon). Here both muons are used.
- **Tag:** there it was any reco tag in the event. Here it is the reco tag matched to the generated partner.
- **dz association:** there the track match had no dz association with the tag. Here it is the same function as for the T&P.
