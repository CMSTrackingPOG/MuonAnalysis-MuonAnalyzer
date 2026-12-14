# Wrapper of test/run_muonAnalyzer_cfg_24.py for AOD vs MiniAOD comparisons on the same events:
# same driver options, restricted to fixed lumi sections and all events in them.
# Lumi sections from the environment:
#   TNP_LUMIS="379470:100-379470:101"            comma-separated CMSSW lumi ranges, or
#   TNP_LUMI_FILE=mc_lumis.txt [TNP_RUN=1]       one lumi number per line (MC: run 1), or
#   TNP_EVENT_FILE=events.txt                     one run:lumi:event per line (e.g. the events of a prescaled trigger)
# TNP_DEBUG=1 switches on the AOD analyzer printout (e.g. to count tag-tag rejections).
import os

import FWCore.ParameterSet.Config as cms

driver = os.path.join(os.environ["CMSSW_BASE"], "src/MuonAnalysis/MuonAnalyzer/test/run_muonAnalyzer_cfg_24.py")
exec(open(driver).read())

if os.environ.get("TNP_EVENT_FILE"):
    events = [line.strip() for line in open(os.environ["TNP_EVENT_FILE"]) if line.strip()]
    process.source.eventsToProcess = cms.untracked.VEventRange(*["%s-%s" % (e, e) for e in events])
    lumi_ranges = []
elif os.environ.get("TNP_LUMIS"):
    lumi_ranges = os.environ["TNP_LUMIS"].split(",")
elif os.environ.get("TNP_LUMI_FILE"):
    run = int(os.environ.get("TNP_RUN", "1"))
    lumis = sorted({int(line) for line in open(os.environ["TNP_LUMI_FILE"]) if line.strip()})
    lumi_ranges = ["%d:%d" % (run, lumi) for lumi in lumis]
else:
    raise RuntimeError("set TNP_EVENT_FILE, TNP_LUMIS or TNP_LUMI_FILE to select the events")
if lumi_ranges:
    process.source.lumisToProcess = cms.untracked.VLuminosityBlockRange(*lumi_ranges)
process.maxEvents.input = -1

if os.environ.get("TNP_DEBUG") == "1" and hasattr(process.muon, "debug"):
    process.muon.debug = 1
