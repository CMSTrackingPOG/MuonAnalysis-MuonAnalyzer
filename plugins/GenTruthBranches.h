#ifndef MuonAnalysis_MuonAnalyzer_GenTruthBranches
#define MuonAnalysis_MuonAnalyzer_GenTruthBranches

// Generator-truth tracking efficiency for the standalone-muon tag and probe (MC only).
// For each generated muon from the Z (in acceptance) whose partner is matched to a reconstructed tag, one entry
// is written with the generated muon as probe, matched to a track with the same criteria as the standalone
// probes (charge, |dz| to a tag, |deta|, relative pt, closest in dR). This measures the tracking efficiency
// independently of the standalone reconstruction and of the mass fit.

#include <cmath>
#include <vector>

#include "TTree.h"

#include "DataFormats/Math/interface/deltaR.h"
#include "NtupleContent.h"

struct TrackMatchCuts {
  double minPt;      // tracks with pt below this are kept only if |eta| > 1 and p > 2 GeV
  double maxDz;      // |vz(tag) - vz(track)|
  double maxDEta;    // |eta(probe) - eta(track)|
  double maxRelPt;   // |pt(probe) - pt(track)| / pt(track), ignored if <= 0
  double maxDR;      // dR(probe, track) of the closest track
};

// index of the closest track in dR passing the standalone-matching criteria, -1 if none
template <typename TRACK, typename TAGS, typename ACCEPT>
int closestMatchingTrack(float pt, float eta, float phi, int charge, const std::vector<TRACK>& tracks,
                         const TAGS& tags, const TrackMatchCuts& cuts, ACCEPT acceptTrack) {
  int best = -1;
  float minDR = 1000.;
  for (unsigned i = 0; i < tracks.size(); ++i) {
    const auto& trk = tracks[i];
    if ((trk.pt() <= cuts.minPt) && (std::abs(trk.eta()) <= 1. || trk.p() <= 2.))
      continue;
    if (trk.charge() != charge || !acceptTrack(trk))
      continue;
    bool isAssoc = false;
    for (const auto& tag : tags) {
      if (std::fabs(tag.first.vz() - trk.vz()) < cuts.maxDz) {
        isAssoc = true;
        break;
      }
    }
    if (!isAssoc)
      continue;
    if (std::fabs(eta - trk.eta()) > cuts.maxDEta)
      continue;
    if (cuts.maxRelPt > 0 && std::fabs(pt - trk.pt()) / trk.pt() > cuts.maxRelPt)
      continue;
    const float dr = reco::deltaR(eta, phi, trk.eta(), trk.phi());
    if (dr <= minDR) {
      minDR = dr;
      best = i;
    }
  }
  return minDR <= cuts.maxDR ? best : -1;
}

struct GenTruthContent {
  int run, ls, event, nvertices;
  float trueNumInteractions, genWeight, genMass;
  float tag_pt, tag_eta, tag_phi;
  int tag_charge;
  float probe_genPt, probe_genEta, probe_genPhi;
  int probe_genCharge;
  bool probe_isTrkMatch;
  float probe_trkPt, probe_trkEta, probe_trkPhi, probe_trkDR;
  bool probe_hasSA;  // a standalone muon (with valid hits, same charge) within dR < 0.3 of the generated probe
  float probe_saPt, probe_saEta, probe_saPhi;

  void CreateBranches(TTree* t) {
    t->Branch("run", &run);
    t->Branch("ls", &ls);
    t->Branch("event", &event);
    t->Branch("nVertices", &nvertices);
    t->Branch("trueNumInteractions", &trueNumInteractions);
    t->Branch("genWeight", &genWeight);
    t->Branch("genMass", &genMass);
    t->Branch("tag_pt", &tag_pt);
    t->Branch("tag_eta", &tag_eta);
    t->Branch("tag_phi", &tag_phi);
    t->Branch("tag_charge", &tag_charge);
    t->Branch("probe_genPt", &probe_genPt);
    t->Branch("probe_genEta", &probe_genEta);
    t->Branch("probe_genPhi", &probe_genPhi);
    t->Branch("probe_genCharge", &probe_genCharge);
    t->Branch("probe_isTrkMatch", &probe_isTrkMatch);
    t->Branch("probe_trkPt", &probe_trkPt);
    t->Branch("probe_trkEta", &probe_trkEta);
    t->Branch("probe_trkPhi", &probe_trkPhi);
    t->Branch("probe_trkDR", &probe_trkDR);
    t->Branch("probe_hasSA", &probe_hasSA);
    t->Branch("probe_saPt", &probe_saPt);
    t->Branch("probe_saEta", &probe_saEta);
    t->Branch("probe_saPhi", &probe_saPhi);
  }
};

// One entry per generated muon from the Z used as probe (both charges, as in the tag and probe where both muons
// can be tags). minProbePt is the probe threshold of the standalone selection.
template <typename MUONS, typename TRACKS, typename TAGS, typename ACCEPT>
void FillGenTruthEntries(const NtupleContent& nt, const MUONS& muons, const TRACKS& tracks, const TAGS& tags,
                         const TrackMatchCuts& cuts, double genRecoDrMatch, double minProbePt, ACCEPT acceptTrack,
                         GenTruthContent& out, TTree* tree) {
  if (nt.genmu1_pt <= 0 || nt.genmu2_pt <= 0)
    return;
  struct GenMuon {
    float pt, eta, phi;
    int charge;
  };
  const GenMuon gens[2] = {{nt.genmu1_pt, nt.genmu1_eta, nt.genmu1_phi, static_cast<int>(nt.genmu1_charge)},
                           {nt.genmu2_pt, nt.genmu2_eta, nt.genmu2_phi, static_cast<int>(nt.genmu2_charge)}};
  constexpr float maxProbeAbsEta = 2.4;
  constexpr float maxStandAloneDR = 0.3;

  for (int iprobe = 0; iprobe < 2; ++iprobe) {
    const GenMuon& probe = gens[iprobe];
    const GenMuon& partner = gens[1 - iprobe];
    if (probe.pt < minProbePt || std::fabs(probe.eta) > maxProbeAbsEta)
      continue;
    // the partner generated muon must be reconstructed as a tag
    int tagIdx = -1;
    for (unsigned i = 0; i < tags.size(); ++i) {
      const auto& tag = tags[i].first;
      if (tag.charge() == partner.charge &&
          reco::deltaR(tag.eta(), tag.phi(), partner.eta, partner.phi) < genRecoDrMatch) {
        tagIdx = i;
        break;
      }
    }
    if (tagIdx < 0)
      continue;

    out.run = nt.run;
    out.ls = nt.ls;
    out.event = nt.event;
    out.nvertices = nt.nvertices;
    out.trueNumInteractions = nt.trueNumInteractions;
    out.genWeight = nt.genWeight;
    out.genMass = nt.genMass;
    const auto& tag = tags[tagIdx].first;
    out.tag_pt = tag.pt();
    out.tag_eta = tag.eta();
    out.tag_phi = tag.phi();
    out.tag_charge = tag.charge();
    out.probe_genPt = probe.pt;
    out.probe_genEta = probe.eta;
    out.probe_genPhi = probe.phi;
    out.probe_genCharge = probe.charge;

    const int trkIdx = closestMatchingTrack(probe.pt, probe.eta, probe.phi, probe.charge, tracks, tags, cuts, acceptTrack);
    out.probe_isTrkMatch = trkIdx >= 0;
    out.probe_trkPt = trkIdx >= 0 ? tracks[trkIdx].pt() : -99;
    out.probe_trkEta = trkIdx >= 0 ? tracks[trkIdx].eta() : -99;
    out.probe_trkPhi = trkIdx >= 0 ? tracks[trkIdx].phi() : -99;
    out.probe_trkDR = trkIdx >= 0 ? reco::deltaR(probe.eta, probe.phi, tracks[trkIdx].eta(), tracks[trkIdx].phi()) : -99;

    float bestSADR = maxStandAloneDR;
    out.probe_hasSA = false;
    out.probe_saPt = out.probe_saEta = out.probe_saPhi = -99;
    for (const auto& mu : muons) {
      if (!mu.isStandAloneMuon() || !(mu.standAloneMuon()->numberOfValidHits() > 0))
        continue;
      const auto& sa = *mu.standAloneMuon();
      if (sa.charge() != probe.charge)
        continue;
      const float dr = reco::deltaR(sa.eta(), sa.phi(), probe.eta, probe.phi);
      if (dr < bestSADR) {
        bestSADR = dr;
        out.probe_hasSA = true;
        out.probe_saPt = sa.pt();
        out.probe_saEta = sa.eta();
        out.probe_saPhi = sa.phi();
      }
    }
    tree->Fill();
  }
}

#endif
