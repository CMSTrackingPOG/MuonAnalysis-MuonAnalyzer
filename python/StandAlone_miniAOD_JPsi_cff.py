'''Standalone-muon tracking efficiency with J/psi, MiniAOD: the Z configuration with J/psi values'''

import FWCore.ParameterSet.Config as cms
from MuonAnalysis.MuonAnalyzer.StandAlone_miniAOD_Z_cff import muon as _muonZ

# J/psi -> mu mu with HLT_Mu7p5_L2Mu2_Jpsi: tag = L3 muon pT > 7.5 GeV, probe = L2 muon pT > 2 GeV, no tracker
# requirement on the probe. Same matching definitions as for the Z; resonance-specific values below.
muon = _muonZ.clone(
    tagSelection = "pt()>8",
    probeSelection = "pt()>2",
    probeSelectionSA = "pt()>2",
    probeMuonSelection = "pt()>2",
    genTruthMinProbePt = 2.,
    pairMassMin = 2.0,          # tag + standalone mass: the standalone resolution makes the peak broad
    pairMassMax = 5.0,
    momPdgId = 443,
    fakeVetoMassMin = 2.8,      # tag + track mass around the J/psi peak (track resolution)
    fakeVetoMassMax = 3.4,
)

miniAODSequence = cms.Sequence(muon)
