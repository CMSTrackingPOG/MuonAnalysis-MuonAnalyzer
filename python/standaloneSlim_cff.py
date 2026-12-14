"""Slim standalone T&P ntuples (driver option slimNtuple=True): only what the tracking-efficiency
measurements use.

- Trigger matching only for the triggers of the measurement (the full Muon POG list is ~45% of the size).
  Paths are matched in MiniAOD, filters in AOD (selectTriggers in the driver keeps the right ones).
- Branches of muon/StandAloneEvents kept (regular expressions, full match); everything else is dropped
  (jets and gen jets, sim matching, other isolations, ID flags not used, beam spot/PV position, pair ranks).
"""

SLIM_TRIGGERS = {
    'Z': {
        'triggerPaths': ['HLT_IsoMu24_v', 'HLT_Mu50_v'],
        'tagFilters': ['HLT_IsoMu24_v', 'HLT_Mu50_v',
                       'hltL3fL1sSingleMu22L1f0L2f10QL3Filtered24Q',   # AOD: tag leg of IsoMu24
                       'hltL3fL1sMu22Or25L1f0L2f10QL3Filtered50Q'],    # AOD: Mu50
        'probeFilters': [],
    },
    'JPsi': {
        'triggerPaths': ['HLT_Mu7p5_L2Mu2_Jpsi_v'],
        'tagFilters': ['HLT_Mu7p5_L2Mu2_Jpsi_v', 'hltL3fSQMu7p5L2Mu2L3Filtered7p5'],
        'probeFilters': [],
    },
}

SLIM_BRANCHES = [
    # event
    'run', 'event', 'ls', 'fromFullAOD', 'genWeight', 'nVertices', 'nTrueInteractions',
    # generated muons of the resonance
    'genmu[12]_(pt|eta|phi|charge)', 'genMass',
    # tag: kinematics, ID, isolation used in the selection
    'tag_(pt|eta|phi|charge|dxy|dz|isTight|isMedium)', 'tag_pfIso04_.*',
    # probe: standalone and muon kinematics, muon-system quality
    'probe_(pt|eta|phi|charge|pterr|mupt|mueta|muphi|mu_SAmu_DeltaR)',
    'probe_(isSA|isGlobal|isTracker|isPF|muonStations|muonHits|DTHits|CSCHits|matchedStations)',
    # probe: matched track, fake-match track, closest jet
    'probe_isTrkMatch', 'probe_trk.*', 'probe_numofassoctrks', 'probeSA_.*', 'probe_minDR', 'probe_ptRel_minDR',
    # pair
    'pair_(pt|eta|phi|mass|dz|dR)',
    # trigger decisions and tag matching (only the SLIM_TRIGGERS ones are created)
    'HLT_.*', 'tag_HLT_.*', 'tag_hlt.*',
]
