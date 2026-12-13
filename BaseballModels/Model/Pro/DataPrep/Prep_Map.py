from Model.DBTypes import *
from typing import Callable
import math

class Prep_Map:
    def __init__(self,
                 map_bio : Callable[[DB_Model_Players], list[float]], bio_size : int,
                 map_off : Callable[[DB_Model_HitterStats], list[float]], off_size : int,
                 map_bsr : Callable[[DB_Model_HitterStats], list[float]], bsr_size : int,
                 map_def : Callable[[DB_Model_HitterStats], list[float]], def_size : int,
                 map_hitterpt : Callable[[DB_Model_HitterStats], list[float]], hitterpt_size : int,
                 map_pitcherpt : Callable[[DB_Model_PitcherStats], list[float]], pitcherpt_size : int,
                 map_hitterlvl : Callable[[DB_Model_HitterStats], list[float]], hitterlvl_size : int,
                 map_pitcherlvl : Callable[[DB_Model_PitcherStats], list[float]], pitcherlvl_size : int,
                 map_pit : Callable[[DB_Model_PitcherStats], list[float]], pit_size : int,
                 map_hit_first : Callable[[DB_Model_HitterStats, float], list[float]], hitfirst_size : int,
                 map_pit_first : Callable[[DB_Model_PitcherStats, float], list[float]], pitfirst_size : int,
                 map_mlb_hit_value : Callable[[DB_Player_MonthlyWar], list[float]], mlb_hit_value_size : int,
                 map_mlb_pit_value : Callable[[DB_Player_MonthlyWar], list[float]], mlb_pit_value_size : int
                 ):

        self.map_bio = map_bio
        self.map_off = map_off
        self.map_bsr = map_bsr
        self.map_def = map_def
        self.map_hitterpt = map_hitterpt
        self.map_pitcherpt = map_pitcherpt
        self.map_hitterlvl = map_hitterlvl
        self.map_pitcherlvl = map_pitcherlvl
        self.map_pit = map_pit
        self.map_hit_first = map_hit_first
        self.map_pit_first = map_pit_first
        
        self.bio_size = bio_size
        self.off_size = off_size
        self.bsr_size = bsr_size
        self.def_size = def_size
        self.hitterpt_size = hitterpt_size
        self.pitcherpt_size = pitcherpt_size
        self.hitterlvl_size = hitterlvl_size
        self.pitcherlvl_size = pitcherlvl_size
        self.pit_size = pit_size
        self.hitfirst_size = hitfirst_size
        self.pitfirst_size = pitfirst_size
        
        self.map_mlb_hit_value = map_mlb_hit_value
        self.mlb_hit_value_size = mlb_hit_value_size
        self.map_mlb_pit_value = map_mlb_pit_value
        self.mlb_pit_value_size = mlb_pit_value_size
        
__map_mlb_hit_value : Callable[[DB_Player_MonthlyWar], list[float]] = \
    lambda h : [h.PA, h.WAR_h, h.OFF, h.DEF, h.BSR, h.REP]    
__map_mlb_pit_value : Callable[[DB_Player_MonthlyWar], list[float]] = \
    lambda p : [p.IP_SP, p.IP_RP, p.WAR_s, p.WAR_r]
__mlb_hit_value_size = 4
__mlb_pit_value_size = 4

base_prep_map = Prep_Map(
    map_bio=lambda p : [p.ageAtSigningYear, math.log10(p.draftPick), math.log10(p.draftSignRank), p.prospectType],
    map_off=lambda h : [h.ParkRunFactor, min(h.Hit1B, 4), min(h.Hit2B, 4), min(h.Hit3B, 10), min(h.HitHR, 10), min(h.BB, 3), min(h.K, 2.5), min(h.HBP, 8), min(h.SB, 10), min(h.CS, 10), h.crOFF, max(min(h.crDRAA, 10), -10), h.crDPOS, h.crWAR],
    map_bsr=lambda h : [h.crBSR, h.SBRateRatio],
    map_def=lambda h : [h.PercC, h.Perc1B, h.Perc2B, h.Perc3B, h.PercSS, h.PercLF, h.PercCF, h.PercRF, h.PercDH],
    map_hitterpt=lambda h : [h.PA, h.MonthFrac, h.InjStatus],
    map_pitcherpt=lambda p : [p.BF, p.MonthFrac, p.InjStatus],
    map_hitterlvl=lambda h : [h.Age, h.LevelId, h.Month, h.LeagueAverageAge],
    map_pitcherlvl=lambda p : [p.Age, p.LevelId, p.Month, p.LeagueAverageAge],
    map_pit=lambda p : [p.GBPercRatio, p.ParkRunFactor, min(p.ERARatio, 6), min(p.FIPRatio, 3), min(p.wOBARatio, 2), min(p.HRPercRatio, 8), min(p.BBPercRatio, 5), min(p.KPercRatio, 3), p.crWAR],
    map_pit_first=lambda p, y : 1 if p.Year == y else 0,
    map_hit_first=lambda h, y : 1 if h.Year == y else 0,
    map_mlb_hit_value=__map_mlb_hit_value,
    map_mlb_pit_value=__map_mlb_pit_value,
    mlb_hit_value_size=__mlb_hit_value_size,
    mlb_pit_value_size=__mlb_pit_value_size,
    bio_size=4,
    hitterlvl_size=4,
    hitterpt_size=3,
    off_size=14,
    bsr_size=2,
    def_size=8,
    hitfirst_size=1,
    pitcherlvl_size=4,
    pitcherpt_size=3,
    pit_size=9,
    pitfirst_size=1
)

statsonly_prep_map = Prep_Map(
    map_bio=lambda p : [p.ageAtSigningYear],
    map_off=lambda h : [h.ParkHRFactor, h.ParkRunFactor, h.AVGRatio, h.OBPRatio, h.ISORatio, h.wRC, h.HRPercRatio, h.BBPercRatio, h.kPercRatio],
    map_bsr=lambda h : [h.SBRateRatio, h.SBPercRatio],
    map_def=lambda h : [h.PercC, h.Perc1B, h.Perc2B, h.Perc3B, h.PercSS, h.PercLF, h.PercCF, h.PercRF, h.PercDH],
    map_hitterpt=lambda h : [h.PA, h.MonthFrac, h.InjStatus],
    map_pitcherpt=lambda p : [p.BF, p.MonthFrac, p.InjStatus],
    map_hitterlvl=lambda h : [h.Age, h.LevelId, h.Month],
    map_pitcherlvl=lambda p : [p.Age, p.LevelId, p.Month],
    map_pit=lambda p : [p.ParkRunFactor, p.ParkHRFactor, p.GBPercRatio, p.ERARatio, p.FIPRatio, p.wOBARatio, p.HRPercRatio, p.BBPercRatio, p.KPercRatio],
    map_pit_first=lambda p, y : 1 if p.Year == y else 0,
    map_hit_first=lambda h, y : 1 if h.Year == y else 0,
    map_mlb_hit_value=__map_mlb_hit_value,
    map_mlb_pit_value=__map_mlb_pit_value,
    mlb_hit_value_size=__mlb_hit_value_size,
    mlb_pit_value_size=__mlb_pit_value_size,
    bio_size=1,
    hitterlvl_size=3,
    hitterpt_size=3,
    off_size=7,
    bsr_size=2,
    def_size=9,
    hitfirst_size=1,
    pitcherlvl_size=3,
    pitcherpt_size=3,
    pit_size=8,
    pitfirst_size=1
)

def _MeanRevert(factor : float, value : float, max_value : float):
    unbound = (factor * value) + (1 - factor)
    return min(unbound, max_value)

def MakeMeanRevertPrepMap(cutoff: float = 50.0) -> Prep_Map:
    return Prep_Map(
        map_bio=lambda p: [p.ageAtSigningYear, math.log10(p.draftPick), math.log10(p.draftSignRank), p.prospectType],
        map_off=lambda h: (
            f := min(h.PA / cutoff, 1),
            [
                h.ParkRunFactor,
                _MeanRevert(f, h.Hit1B, 4),
                _MeanRevert(f, h.Hit2B, 4),
                _MeanRevert(f, h.Hit3B, 10),
                _MeanRevert(f, h.HitHR, 10),
                _MeanRevert(f, h.BB, 3),
                _MeanRevert(f, h.K, 2.5),
                _MeanRevert(f, h.HBP, 8),
                _MeanRevert(f, h.SB, 10),
                _MeanRevert(f, h.CS, 10),
                h.crOFF,
                max(min(h.crDRAA, 10), -10),
                h.crDPOS,
                h.crWAR,
            ]
        )[-1],
        map_bsr=lambda h: [h.crBSR, h.SBRateRatio],
        map_def=lambda h: [h.PercC, h.Perc1B, h.Perc2B, h.Perc3B, h.PercSS, h.PercLF, h.PercCF, h.PercRF, h.PercDH],
        map_hitterpt=lambda h: [h.PA, h.MonthFrac, h.InjStatus],
        map_pitcherpt=lambda p: [p.BF, p.MonthFrac, p.InjStatus],
        map_hitterlvl=lambda h: [h.Age, h.LevelId, h.Month, h.LeagueAverageAge],
        map_pitcherlvl=lambda p: [p.Age, p.LevelId, p.Month, p.LeagueAverageAge],
        map_pit=lambda p: (
            f := p.BF / (p.BF + cutoff),
            [
                _MeanRevert(f, p.GBPercRatio, 3),
                p.ParkRunFactor,
                _MeanRevert(f, p.ERARatio, 6),
                _MeanRevert(f, p.FIPRatio, 3),
                _MeanRevert(f, p.wOBARatio, 2),
                _MeanRevert(f, p.HRPercRatio, 8),
                _MeanRevert(f, p.BBPercRatio, 5),
                _MeanRevert(f, p.KPercRatio, 3),
                p.crWAR,
            ]
        )[-1],
        map_pit_first=lambda p, y: 1 if p.Year == y else 0,
        map_hit_first=lambda h, y: 1 if h.Year == y else 0,
        map_mlb_hit_value=__map_mlb_hit_value,
        map_mlb_pit_value=__map_mlb_pit_value,
        mlb_hit_value_size=__mlb_hit_value_size,
        mlb_pit_value_size=__mlb_pit_value_size,
        bio_size=4,
        hitterlvl_size=4,
        hitterpt_size=3,
        off_size=14,
        bsr_size=2,
        def_size=8,
        hitfirst_size=1,
        pitcherlvl_size=4,
        pitcherpt_size=3,
        pit_size=9,
        pitfirst_size=1,
    )

##############################################################################################
# Configurable prep map, used to test how changing the inputs affects the loss
from dataclasses import dataclass
from enum import Enum

class BioEncoding(Enum):
    Full = "Full"               # Signing age, log draft pick, log signing rank, prospect type
    NoSignRank = "NoSignRank"   # Full without the signing rank, which mostly duplicates the draft pick
    AgeOnly = "AgeOnly"         # Signing age only (statsonly_prep_map)
    PickByType = "PickByType"   # Full, but with separate picks for College/HS and a flag for players that were not drafted

@dataclass(frozen=True)
class PrepMapConfig:
    bio : BioEncoding = BioEncoding.Full
    mean_revert_cutoff : int = 0    # PA/BF cutoff passed to MakeMeanRevertPrepMap, 0 is no reversion
    off_pca_drop : int = 0          # Lowest-variance PCA components thrown away, hitters
    def_pca_drop : int = 1
    pit_pca_drop : int = 0          # Pitchers
    mlb_hit_value_pca_drop : int = 2

    def Describe(self) -> str:
        return (f"Bio={self.bio.value}, MeanRevert={self.mean_revert_cutoff}, "
                f"OffPcaDrop={self.off_pca_drop}, DefPcaDrop={self.def_pca_drop}, PitPcaDrop={self.pit_pca_drop}, "
                f"MlbHitValuePcaDrop={self.mlb_hit_value_pca_drop}")

# Matches base_prep_map, used by the trained models
STANDARD_PREP_MAP_CONFIG = PrepMapConfig()

# Matches DbEnums.ProspectType
_PROSPECT_COLLEGE = 1
_PROSPECT_HS = 2
_PROSPECT_INTL = 3

# Draft pick and signing rank of players that were not drafted (set in ModelPlayers.cs)
_NO_PICK = 2000

def _PickValue(pick : int) -> float:
    # 0 if not drafted, higher for earlier picks
    return math.log10(_NO_PICK / pick)

def _MapBioPickByType(p : DB_Model_Players) -> list[float]:
    pick_value = _PickValue(p.draftPick)
    return [
        p.ageAtSigningYear,
        1 if p.prospectType == _PROSPECT_HS else 0,     # College is neither HS or Intl
        1 if p.prospectType == _PROSPECT_INTL else 0,
        1 if p.draftPick < _NO_PICK else 0,
        pick_value if p.prospectType == _PROSPECT_COLLEGE else 0,
        pick_value if p.prospectType == _PROSPECT_HS else 0,
        _PickValue(p.draftSignRank),
    ]

_BIO_MAPS : dict[BioEncoding, tuple[Callable[[DB_Model_Players], list[float]], int]] = {
    BioEncoding.Full: (base_prep_map.map_bio, 4),
    BioEncoding.NoSignRank: (lambda p : [p.ageAtSigningYear, math.log10(p.draftPick), p.prospectType], 3),
    BioEncoding.AgeOnly: (statsonly_prep_map.map_bio, 1),
    BioEncoding.PickByType: (_MapBioPickByType, 7),
}

# Number of values each map returns, before any PCA components are dropped
_OFF_FEATURES = 14
_DEF_FEATURES = 9
_PIT_FEATURES = 9
_MLB_HIT_VALUE_FEATURES = 6

def _KeptComponents(label : str, features : int, drop : int) -> int:
    if not 0 <= drop < features:
        raise ValueError(f"{label} pca drop must be in [0, {features - 1}] for {features} features, got {drop}")
    return features - drop

def CreatePrepMap(config : PrepMapConfig) -> Prep_Map:
    # Anything not in the config is shared with base_prep_map
    source = base_prep_map if config.mean_revert_cutoff == 0 else MakeMeanRevertPrepMap(config.mean_revert_cutoff)
    map_bio, bio_size = _BIO_MAPS[config.bio]
    
    return Prep_Map(
        map_bio=map_bio,
        map_off=source.map_off,
        map_bsr=base_prep_map.map_bsr,
        map_def=base_prep_map.map_def,
        map_hitterpt=base_prep_map.map_hitterpt,
        map_pitcherpt=base_prep_map.map_pitcherpt,
        map_hitterlvl=base_prep_map.map_hitterlvl,
        map_pitcherlvl=base_prep_map.map_pitcherlvl,
        map_pit=source.map_pit,
        map_pit_first=base_prep_map.map_pit_first,
        map_hit_first=base_prep_map.map_hit_first,
        map_mlb_hit_value=base_prep_map.map_mlb_hit_value,
        map_mlb_pit_value=base_prep_map.map_mlb_pit_value,
        mlb_hit_value_size=_KeptComponents("mlb_hit_value", _MLB_HIT_VALUE_FEATURES, config.mlb_hit_value_pca_drop),
        mlb_pit_value_size=base_prep_map.mlb_pit_value_size,
        bio_size=bio_size,
        hitterlvl_size=base_prep_map.hitterlvl_size,
        hitterpt_size=base_prep_map.hitterpt_size,
        off_size=_KeptComponents("off", _OFF_FEATURES, config.off_pca_drop),
        bsr_size=base_prep_map.bsr_size,
        def_size=_KeptComponents("def", _DEF_FEATURES, config.def_pca_drop),
        hitfirst_size=base_prep_map.hitfirst_size,
        pitcherlvl_size=base_prep_map.pitcherlvl_size,
        pitcherpt_size=base_prep_map.pitcherpt_size,
        pit_size=_KeptComponents("pit", _PIT_FEATURES, config.pit_pca_drop),
        pitfirst_size=base_prep_map.pitfirst_size,
    )
