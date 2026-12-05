from __future__ import annotations
from PitchModel.PitchTrackingDBTypes import *
from PitchModel.Stuff.DataPrep.PrepMap import Prep_Map
import torch
from sklearn.decomposition import PCA
from typing import TypeVar, Callable
from PitchModel.Constants import *
from PitchModel.Stuff.DataPrep.PitchDataset import PitchIO
import os
import dill
from PitchModel.Stuff.DataPrep.PitchIO import PitchIOData
        
_STUFF_STRING = "stuff"
_COMB_STRING = "combined"
        
_T = TypeVar('T')
class DataPrep:
    def __init__(self,
        prep_map : Prep_Map,
        start_year : int,
        end_year : int,
        save_name : str | None = None
    ):
        
        pitches = DataPrep.Select_Pitches(start_year, end_year, mlb_only=True)
        if len(pitches) == 0:
            raise ValueError(f"No MLB pitches found for years {start_year}-{end_year}")
        
        self._Fit(prep_map, pitches)
       
        if save_name is not None:
            save_dir = os.path.dirname(save_name)
            if save_dir != "":
                os.makedirs(save_dir, exist_ok=True)
            with open(save_name, 'wb') as file:
                dill.dump(self, file)
       
    @staticmethod
    def From_Pitches(prep_map : Prep_Map, pitches : list[DB_PitchData]) -> DataPrep:
        """Fit to pitches that are already loaded (e.g. so tuning can try many Prep_Maps without re-querying the DB)"""
        if len(pitches) == 0:
            raise ValueError("No pitches provided to fit DataPrep")
        data_prep = DataPrep.__new__(DataPrep)
        data_prep._Fit(prep_map, pitches)
        return data_prep
    
    @staticmethod
    def Select_Pitches(start_year : int, end_year : int, mlb_only : bool = True) -> list[DB_PitchData]:
        level_cond = "AND LevelId=?" if mlb_only else ""
        level_values = (MLB_LEVEL_ID,) if mlb_only else ()
        return DB_PitchData.Select_From_DB(
            cursor=tracking_db.cursor(),
            conditional=f"WHERE Year>=? AND Year<=? {level_cond}",
            values=(start_year, end_year) + level_values
        )
    
    def _Fit(self, prep_map : Prep_Map, pitches : list[DB_PitchData]) -> None:
        self.prep_map = prep_map
        
        self.__Create_PCA_Norms(self.prep_map.pitch_stuff_map, pitches, _STUFF_STRING,
                                self.prep_map.pitch_stuff_size, self.prep_map.pitch_stuff_pca_size)
        self.__Create_PCA_Norms(self.prep_map.pitch_combined_map, pitches, _COMB_STRING,
                                self.prep_map.pitch_combined_size, self.prep_map.pitch_combined_pca_size)
       
        # Get average result for each bucket
        num_buckets = BUCKET_INPLAY_VALUE.size(0) + 1
        entries_in_bucket = torch.zeros(num_buckets, dtype=torch.long)
        value_in_bucket = torch.zeros_like(entries_in_bucket, dtype=torch.float64)
        for pitch in pitches:
            bucket, isinplay = DataPrep.GetInPlayBucket(pitch)
            if isinplay == 1:
                entries_in_bucket[bucket] += 1
                value_in_bucket[bucket] += pitch.RunValueInPlay
        self.ip_bucket_value = value_in_bucket / entries_in_bucket
       
    @staticmethod
    def Load_From_File(filename : str) -> DataPrep:
        with open(filename, 'rb') as file:
            return dill.load(file)
        
    def GetStuffInputSize(self) -> int:
        return int(getattr(self, f"__{_STUFF_STRING}_pca").n_components_)
    
    def GetCombinedInputSize(self) -> int:
        return int(getattr(self, f"__{_COMB_STRING}_pca").n_components_)
        
    def Get_ZScore(self, stats : torch.Tensor, name : str) -> torch.Tensor:
        means : torch.Tensor = getattr(self, f"__{name}_means")
        devs : torch.Tensor = getattr(self, f"__{name}_devs")
        return (stats - means) / devs
    
    # Fraction of the z-scored variance that survives the PCA (1.0 when nothing is dropped)
    def GetStuffVarianceKept(self) -> float:
        return float(getattr(self, f"__{_STUFF_STRING}_pca").explained_variance_ratio_.sum())
    
    def GetCombinedVarianceKept(self) -> float:
        return float(getattr(self, f"__{_COMB_STRING}_pca").explained_variance_ratio_.sum())
    
    def Get_PCA_Transform(self, stats: torch.Tensor, name : str) -> torch.Tensor:
        z_score = self.Get_ZScore(stats, name)
        pca = getattr(self, f"__{name}_pca")
        
        return torch.from_numpy(pca.transform(z_score)).float()
    
    def __Create_PCA_Norms(self, map : Callable[[_T], list[float]], stats : list[_T], name : str, num_features : int, num_pca : int) -> None:
        # Get means, deviation of stats
        total = torch.tensor([map(h) for h in stats], dtype=DTYPE).float()
        if total.size(1) != num_features:
            raise ValueError(f"{name} map returned {total.size(1)} values but its size is {num_features}")
        means = torch.mean(total, dim=0, keepdim=False)
        devs = torch.std(total, dim=0, keepdim=False)
        devs = torch.clamp(devs, min=1e-10) # Prevent divide by 0 for constant value
        setattr(self, "__" + name + "_means", means)
        setattr(self, "__" + name + "_devs", devs)
        
        # Normalize, use to fit PCA
        normalized = (total - means) / devs
        pca = PCA(num_pca)
        pca.fit(normalized)
        setattr(self, "__" + name + "_pca", pca)
        
    def Transform_PitchStats(self, stats : list[DB_PitchData]) -> tuple[torch.Tensor, torch.Tensor]:
        stuff_stats = torch.tensor([self.prep_map.pitch_stuff_map(x) for x in stats], dtype=DTYPE)
        combined_stats = torch.tensor([self.prep_map.pitch_combined_map(x) for x in stats], dtype=DTYPE)

        stuff_pca = self.Get_PCA_Transform(stuff_stats, _STUFF_STRING)
        combined_pca = self.Get_PCA_Transform(combined_stats, _COMB_STRING)
        
        return stuff_pca, combined_pca
    
    # Map to <Called Strike, Ball, HBP, Swung>
    @staticmethod
    def GetOutputType(pitch : DB_PitchData) -> int:
        if pitch.Result == PITCH_RESULT_CALLEDSTRIKE:
            return 0
        if pitch.Result == PITCH_RESULT_BALL:
            return 1
        if pitch.Result == PITCH_RESULT_HBP:
            return 2
        return 3
    
    # Map balls hit in play to expected runs bucket
    @staticmethod
    def GetInPlayBucket(pitch : DB_PitchData) -> tuple[int, int]:
        if pitch.Result == PITCH_RESULT_INPLAY:
            return torch.bucketize(torch.tensor([pitch.RunValueInPlay]), BUCKET_INPLAY_VALUE), 1
        return 0, 0
    
    # Get Wild pitch, and if it could have been a wild pitch
    @staticmethod
    def GetWildPitchBucket(pitch : DB_PitchData) -> tuple[int, int]:
        if pitch.IsWildPitchOpportunity:
            return int(pitch.IsWildPitch), 1
        return 0, 0
    
    # Map swung balls to <Whiff, Foul, InPlay>
    @staticmethod
    def GetSwingBucket(pitch : DB_PitchData) -> tuple[int, int]:
        if pitch.Result == PITCH_RESULT_SWINGSTRIKE:
            return 0, 1
        if pitch.Result == PITCH_RESULT_FOUL:
            return 1, 1
        if pitch.Result == PITCH_RESULT_INPLAY:
            return 2, 1
        return 0, 0
    
    def _PitchesToIO(self, pitches : list[DB_PitchData]) -> list[list[PitchIO]]:
        pitcher_dict : dict[int, list[PitchIO]] = {}

        data_stuff, data_combined = self.Transform_PitchStats(pitches)
        for i in range(len(pitches)):
            pitch = pitches[i]
            inplay_bucket, inplay_mask = DataPrep.GetInPlayBucket(pitch)
            swing_bucket, swing_mask = DataPrep.GetSwingBucket(pitch)
            wildpitch_bucket, wildpitch_mask = DataPrep.GetWildPitchBucket(pitch)
            
            io = PitchIO(
                pitcher_id=pitch.PitcherId,
                game_id=pitch.GameId,
                pitch_num=pitch.PitchId,
                level_id=pitch.LevelId,
                data_stuff=data_stuff[i],
                data_combined=data_combined[i],
                output_type=DataPrep.GetOutputType(pitch),
                output_swing=swing_bucket,
                output_inplay=inplay_bucket,
                output_wildpitch=wildpitch_bucket,
                mask_swing=swing_mask,
                mask_inplay=inplay_mask,
                mask_wildpitch=wildpitch_mask,
            )
            
            if not pitch.PitcherId in pitcher_dict:
                pitcher_dict[pitch.PitcherId] = [io]
            else:
                pitcher_dict[pitch.PitcherId].append(io)

        return list(pitcher_dict.values())
    
    def GenerateIOPitches(self, 
                          start_year : int, 
                          end_year : int, 
                          validation_year : int | None,
                          mlb_only : bool = True) -> PitchIOData:
        
        
        pitches = DataPrep.Select_Pitches(start_year, end_year, mlb_only)
        
        val_pitches : list[DB_PitchData] | None = None
        if validation_year is not None:
            val_pitches = DataPrep.Select_Pitches(validation_year, validation_year, mlb_only)
        
        return self.GenerateIOFromPitches(pitches, val_pitches)

    def GenerateIOFromPitches(self,
                              pitches : list[DB_PitchData],
                              validation_pitches : list[DB_PitchData] | None = None) -> PitchIOData:
        data = self._PitchesToIO(pitches)
        validation_data = self._PitchesToIO(validation_pitches) if validation_pitches is not None else None
        return PitchIOData(data=data, validation_data=validation_data)
