# Standalone-muon tracking efficiency: ntuples

This README covers two tasks:
- produce the 2024 ntuples for every tracking efficiency (all tracks and tracker-only seeded tracks, data and DY MC);
- check AOD vs MiniAOD on the same events.

The fits and plots are done with spark: see `TagAndProbeCode/trkpog_standalone/README.md` in
[bdanzi/spark_tnp, branch `trkpog-sa-2024`](https://gitlab.cern.ch/bdanzi/spark_tnp/-/tree/trkpog-sa-2024).

## 0. Setup

### Once

```bash
ssh lxplus9.cern.ch
cd /afs/cern.ch/work/${USER:0:1}/$USER     # or any area with free quota (not a full EOS area)
cmsrel CMSSW_16_0_1
cd CMSSW_16_0_1/src
cmsenv
git clone -b standalone-miniaod-aod-sync https://github.com/CMSTrackingPOG/MuonAnalysis-MuonAnalyzer.git MuonAnalysis/MuonAnalyzer
scram b -j 8
```

### Every new session

```bash
ssh lxplus9.cern.ch
cd /afs/cern.ch/work/${USER:0:1}/$USER/CMSSW_16_0_1/src
cmsenv
voms-proxy-init --rfc --voms cms -valid 192:00          # grid proxy (asks the grid pass phrase)
source /cvmfs/cms.cern.ch/common/crab-setup.sh          # only for CRAB
```

### Once per week (CRAB)

```bash
crab createmyproxy --days 7     # proxy stored on myproxy for CRAB; asks the grid pass phrase
```

### Requirements

- Grid certificate in the CMS VO.
- Write access to `/store/group/phys_tracking` at T2_CH_CERN: the CRAB output goes to
  `/store/group/phys_tracking/$USER/`.
  - Check with `ls /eos/cms/store/group/phys_tracking/`.
  - If your folder cannot be created there, ask the Tracking POG conveners.

## 1. Ntuples for all the efficiencies (CRAB, 2024 MiniAOD)

The samples are listed in `data/samples/muon/Z/Run2024/database.json`:
- **Data:** `Muon0` and `Muon1`, Run2024C–I, `MINIv6NANOv15`.
- **MC:** DY Summer24 MiniAODv6, amcatnlo.
- **Golden JSON:** `Cert_Collisions2024_378981_386951_Golden.json`.

Submit the data (all of it) and the DY MC (only part of it) separately, once per track collection:

```bash
M=MuonAnalysis/MuonAnalyzer/scripts/multicrab_24.py

# all tracks: all the data, then 70000 lumi sections of DY (~700 output files, ~18 GB)
python3 $M --crabCmd submit -k CERN -d MINIAOD -e Run2024 -w crab_2024_allTracks -t data
python3 $M --crabCmd submit -k CERN -d MINIAOD -e Run2024 -w crab_2024_allTracks -s DY_amcatnlo --totalUnits 70000
# tracker-only seeded tracks: the same with --isOnlySeeded
python3 $M --crabCmd submit -k CERN -d MINIAOD -e Run2024 -w crab_2024_trackerSeeded -t data --isOnlySeeded
python3 $M --crabCmd submit -k CERN -d MINIAOD -e Run2024 -w crab_2024_trackerSeeded -s DY_amcatnlo --totalUnits 70000 --isOnlySeeded
```

**J/ψ** (`-r JPsi`, samples in `data/samples/muon/JPsi/Run2024/database.json`): `HLT_Mu7p5_L2Mu2_Jpsi` is written to all eight
`ParkingDoubleMuonLowMass0`–`7` datasets, each with ~1/8 of the events, so the database has one sub-era per era and dataset
(`Run2024<era>_LM<n>`, 64 in total, versions from DAS). The J/ψ MC (`Jpsito2Mu_Bin-PTJpsi-8`, 22 jobs) is small and is processed in full.

```bash
python3 $M --crabCmd submit -k CERN -d MINIAOD -r JPsi -e Run2024 -w crab_2024_jpsi_allTracks
python3 $M --crabCmd submit -k CERN -d MINIAOD -r JPsi -e Run2024 -w crab_2024_jpsi_trackerSeeded --isOnlySeeded
```

**Why the DY is limited.** Up to 2023 the MC was a RelVal Z→μμ (`RelValZMM_PU_13p6`: 41 output files, 3.8 GB), small by construction.
The 2024 DY is the official `DYto2Mu-2Jets_Bin-MLL-50 amcatnloFXFX` Summer24 sample:
- **Processed in full:** ~7000 output files, ~180 GB per collection, ~340 M pairs, about 40× the 2024C data.
- **Why it is a problem:** it does not fit in the HDFS quota of the spark step, and it is not needed.
- **What is enough:** about 700 output files for the signal templates and the MC efficiency.
- **Already produced in full:** upload only part of it to HDFS (spark README, step 1).

Both data and MC use lumi-based splitting: 200 lumi sections per data job, 100 per MC job.
In the pilot, `--totalUnits 3000` on DY gave 31 output files.

### Follow the tasks

```bash
python3 $M --crabCmd status   -w crab_2024_allTracks
python3 $M --crabCmd resubmit -w crab_2024_allTracks     # failed jobs
# same with -w crab_2024_trackerSeeded
```

### Useful options

- `-s Run2024C_M0`: a single sample (names: `Run2024{C..I}_M{0,1}`, `DY_amcatnlo`).
- `--totalUnits N`: only N lumi sections per task (data and MC). The pilot used 2000 for data and 3000 for DY.
- `-t data` / `-t mc`: only the data or only the MC samples.
- `-x mytag`: suffix added to the task names.
- `--fullNtuple`: write all the branches. The default is **slim ntuples** (`slimNtuple=True`, about 1/3 of the size), see below.

### Output

```
/eos/cms/store/group/phys_tracking/$USER/TnP_ntuples_standAlone_allTracks/muon/Z/Run2024/MINIAOD/
    Muon0/crab_TnP_ntuplizer_muon_Z_Run2024_MINIAOD_allTracks_Run2024C_M0/<date>/0000/output_*.root
    ...
    DYto2Mu-2Jets_.../crab_TnP_ntuplizer_muon_Z_Run2024_MINIAOD_allTracks_DY_amcatnlo/<date>/0000/output_*.root
/eos/cms/store/group/phys_tracking/$USER/TnP_ntuples_standAlone_trackerSeeded/...     (same structure)
```

The tree is `muon/StandAloneEvents`, with one entry per tag-probe pair.

**Slim ntuples** (`slimNtuple=True`, default with `multicrab_24.py`). Only what the tracking-efficiency measurements use is written, the list is in `python/standaloneSlim_cff.py`:
- **Trigger matching:** only the measurement triggers. Z: `HLT_IsoMu24`, `HLT_Mu50`; J/ψ: `HLT_Mu7p5_L2Mu2_Jpsi`. The full Muon POG list is ~45% of the size.
- **Pairs:** only the pairs whose tag is matched to one of these triggers are written, which is the selection used in spark anyway.
- **Branches:** about 100 instead of ~700. Dropped: jets, sim matching, other isolations, unused ID flags, beam spot/PV position.
- **Size:** DY 2024 goes from ~570 to ~180 B per pair.

On the same events the kept branches have identical values. For local runs add `slimNtuple=True` to `cmsRun`.

**Efficiency inside jets.** `probe_minDR` is the ΔR between the standalone probe and the closest jet:
- Jets with pT > 20 GeV and |η| < 2.5 (`probeJetMinPt`, `probeJetMaxEta`).
- The probe muon itself is removed: a PF muon is clustered in its jet, so its p4, scaled by the jet energy correction, is subtracted from the jets within ΔR < 0.4.
- `probe_ptRel_minDR` is the probe momentum transverse to that jet; 999 means no jet.
- MiniAOD uses `slimmedJets`, AOD the corrected `ak4PFJetsCHS` (`includeJets=True`). On the same DY events the closest jet agrees within ΔR < 0.05 for 92% of the pairs.

### What enters the efficiencies

| Collection | Option | Efficiencies |
|---|---|---|
| all tracks | (default) | ε, fake-match rate ε_F, matching tails (1 − ε_M) |
| tracker-only seeded tracks | `--isOnlySeeded` | same quantities for the tracker-only seeded tracks |

All the branches needed for these are in every ntuple: `probe_isTrkMatch`, `probeSA_isTrkMatch`, `probe_trk_SAmu_Delta*`.

### Quick local test (1000 events, a few minutes)

Run this before submitting:

```bash
mkdir -p /tmp/$USER/tnp_test && cd /tmp/$USER/tnp_test
cmsRun $CMSSW_BASE/src/MuonAnalysis/MuonAnalyzer/test/run_muonAnalyzer_cfg_24.py \
    resonance=Z era=Run2024 isMC=False isFullAOD=False isStandAlone=True includeJets=False globalTag=150X_dataRun3_v2 \
    inputFiles=root://cms-xrd-global.cern.ch//store/data/Run2024C/Muon0/MINIAOD/2024CDEReprocessing-v1/2550000/e9ecd931-b135-444c-ab09-151b37f2a205.root \
    outputFile=$PWD/test_mini.root
root -l -b -q -e 'TFile f("test_mini.root"); auto t = (TTree*)f.Get("muon/StandAloneEvents");
                  std::cout << t->GetEntries() << " pairs, " << t->GetEntries("probe_isTrkMatch") << " matched" << std::endl;'
```

- **Expected:** `TrigReport Events total = 1000` in the cmsRun output and `57 pairs, 55 matched` (about 2 min).
- **Other options:**
  - `isFullAOD=True`: AOD input.
  - `isOnlySeeded=True`: tracker-only seeded tracks.
  - `isMC=True globalTag=150X_mcRun3_2024_realistic_v2`: DY MC.

## 2. AOD vs MiniAOD on the same events

The ntuplizer runs on the same lumi sections in AOD and MiniAOD, then the pairs are compared one by one.

The run has the same setup as above, in a cmsenv'ed area with a valid proxy, and writes to local disk.

```bash
VAL=$CMSSW_BASE/src/MuonAnalysis/MuonAnalyzer/test/standalone_validation
mkdir -p /tmp/$USER/aod_vs_mini && cd /tmp/$USER/aod_vs_mini
X=root://cms-xrd-global.cern.ch/

# data: 2024C, run 379470, LS 100-101 (4797 events)
export TNP_LUMIS=379470:100-379470:101
bash $VAL/run_same_events.sh data False 150X_dataRun3_v2 \
  $X/store/data/Run2024C/Muon0/AOD/2024CDEReprocessing-v1/2550000/e6225981-d9c9-4787-91b6-07014e8a864c.root \
  $X/store/data/Run2024C/Muon0/MINIAOD/2024CDEReprocessing-v1/2550000/e9ecd931-b135-444c-ab09-151b37f2a205.root
unset TNP_LUMIS

# DY MC: 2 AODSIM files and their MiniAOD daughter, same lumi sections (18 206 events)
export TNP_LUMI_FILE=$VAL/dy2024_validation_lumis.txt TNP_RUN=1
A=$X/store/mc/RunIII2024Summer24DRPremix/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/AODSIM/140X_mcRun3_2024_realistic_v26-v6/90008
MINI=$X/store/mc/RunIII2024Summer24MiniAODv6/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/MINIAODSIM/150X_mcRun3_2024_realistic_v2-v6/90001/1e7e454d-508f-4310-92a9-146dffb86e5a.root
bash $VAL/run_same_events.sh dy True 150X_mcRun3_2024_realistic_v2 \
  $A/5c3c7e3e-345d-4acd-8eee-3a2dfe2859b9.root,$A/ca959085-5c0f-463f-bd2f-03e564018327.root $MINI
# tracker-only seeded tracks: same command with label dyseeded and isOnlySeeded=True at the end
bash $VAL/run_same_events.sh dyseeded True 150X_mcRun3_2024_realistic_v2 \
  $A/5c3c7e3e-345d-4acd-8eee-3a2dfe2859b9.root,$A/ca959085-5c0f-463f-bd2f-03e564018327.root $MINI isOnlySeeded=True
```

Each run writes `sa_<label>_aod.root` and `sa_<label>_mini.root`, with their logs. It takes about 15 min for DY.

### Compare

To read the files, the Python scripts need `uproot`, `numpy` and `scipy`. Any LCG view has them:

```bash
source /cvmfs/sft.cern.ch/lcg/views/LCG_106/x86_64-el9-gcc13-opt/setup.sh
python3 $VAL/compare_sa_ntuples.py --labels data dy dyseeded           # efficiency and fake rate in the Z peak + pair by pair
python3 $VAL/compare_branches.py sa_dy_aod.root sa_dy_mini.root         # every branch on the common pairs
```

### Expected results (Z peak 81–101 GeV)

| | AOD | MiniAOD | pair by pair |
|---|---|---|---|
| DY MC, all tracks | 99.90% | 99.90% | 12 874 common pairs, `probe_isTrkMatch` identical |
| DY MC, tracker-only seeded | 99.30% | 99.27% | no differences |
| data, all tracks | 97.7 ± 1.1% | 97.6 ± 1.2% | 263 common pairs, 1 + 1 different |
| fake rate `probeSA_isTrkMatch` | ~0.6% data, ~0 MC | same | |

### Expected differences

These come from the two formats, not from a bug:
- `probe_trkPt` differs by ~0.007 GeV and the trigger-object η/φ by ~1e-4. This is the MiniAOD packing.
- `nmuons`, `npairs`, `fromFullAOD`, `probe_numofassoctrks` and `*_relIso04` are filled from different collections in AOD and MiniAOD.
- About 30 of 12 900 MC pairs are only in AOD, because of different tags. The tag trigger matching uses filter objects in AOD
  and the PAT path in MiniAOD.

## More checks

Tag-tag pairs and generator-truth efficiency are covered, with expected numbers, in `test/standalone_validation/README.md`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `FatalRootError ... TStorageFactoryFile::Write` at the end of cmsRun | The output area is over quota. Write to `/tmp`. |
| CRAB asks for a pass phrase or gives proxy errors | `crab createmyproxy --days 7` |
| `Unable to open file` via xrootd | Run `voms-proxy-init` again; the file may be on tape: try another file of the same block. |
| Efficiency ≈ 0 in MiniAOD | You are on an old branch. Use `standalone-miniaod-aod-sync`. |
