#!/bin/bash
# Run the standalone T&P ntuplizer on the same events in AOD and MiniAOD.
# Usage (inside a cmsenv'ed CMSSW area, lumis selected with TNP_LUMIS or TNP_LUMI_FILE, see run_same_events_cfg.py):
#   bash run_same_events.sh <label> <isMC: True|False> <globalTag> <AOD files, comma-separated> <MiniAOD files, comma-separated> [driver options]
# TNP_RESONANCE=JPsi for J/psi (default Z).
# Output: sa_<label>_aod.root, sa_<label>_mini.root and their logs in the current directory
# (write to local disk: cmsRun output written to an EOS area over quota fails).
set -u
LABEL=$1; IS_MC=$2; GLOBAL_TAG=$3; AOD_FILES=$4; MINI_FILES=$5
shift 5
CFG=$(dirname "$(readlink -f "$0")")/run_same_events_cfg.py
COMMON="resonance=${TNP_RESONANCE:-Z} isMC=$IS_MC era=Run2024 isStandAlone=True includeJets=False globalTag=$GLOBAL_TAG reportEvery=5000 $*"

cmsRun "$CFG" $COMMON isFullAOD=True inputFiles=$AOD_FILES outputFile=$PWD/sa_${LABEL}_aod.root > log_${LABEL}_aod.txt 2>&1
echo "AOD exit $? ($(grep -o "Events total = [0-9]*" log_${LABEL}_aod.txt))"
cmsRun "$CFG" $COMMON isFullAOD=False inputFiles=$MINI_FILES outputFile=$PWD/sa_${LABEL}_mini.root > log_${LABEL}_mini.txt 2>&1
echo "MiniAOD exit $? ($(grep -o "Events total = [0-9]*" log_${LABEL}_mini.txt))"
