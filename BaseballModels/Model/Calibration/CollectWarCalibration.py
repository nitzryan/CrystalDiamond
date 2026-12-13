import torch
import torch.nn.functional as F

from Model.Calibration.Classes import WarCalibrationRecords
from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model
from Model.Combined.DataPrep.Player_Dataset import Combined_Player_Dataset
from Model.Combined.Model.GraphPlots.GetTimestepWarLoss import IterWarOutputs
from Model.Combined.Model.GraphPlots.GetWarValueByDemo import GetActualWar
from Model.Combined.Utilities.WarBucketValues import GetWarBucketAverages, WarExpectedValue

def CollectWarCalibration(
    pro_network : Pro_Model,
    col_network : Col_Model,
    dataset : Combined_Player_Dataset,
    is_hitter : bool,
    batch_size : int = 1200,
) -> WarCalibrationRecords:
    """Same definitions as IterWarValues, but every prediction is kept so folds can be pooled and players resampled"""
    pro_network.eval()
    col_network.eval()

    war_bucket_averages = GetWarBucketAverages(is_hitter)
    actual_war = GetActualWar(is_hitter)

    records : list[WarCalibrationRecords] = []
    for output_war, target_war, mask_labels, _, player_demo, mlb_ids in \
            IterWarOutputs(pro_network, col_network, dataset, is_hitter, batch_size):
        N, T, C = output_war.shape
        actual = torch.tensor([actual_war.get(int(i), float('nan')) for i in mlb_ids.tolist()],
                              dtype=torch.float64, device=output_war.device)        # <N>
        valid = (mask_labels[:, :T] == 1) & ~torch.isnan(actual).unsqueeze(1)       # <N, T>

        expected = WarExpectedValue(torch.softmax(output_war, dim=-1), war_bucket_averages)     # <N, T>
        true_bucket = torch.tensor(war_bucket_averages, dtype=torch.float64, device=output_war.device)[target_war]  # <N>
        loss = F.cross_entropy(output_war.reshape(N * T, C), target_war.repeat_interleave(T), reduction='none').reshape(N, T)

        # Players with no valid timesteps are dropped, so player_idx is only among the kept players
        keep = valid.any(dim=1)
        valid_kept = valid[keep]
        player_idx, timesteps = valid_kept.nonzero(as_tuple=True)

        records.append(WarCalibrationRecords(
            mlb_ids=mlb_ids.to(keep.device)[keep].long().cpu(),
            prospect_types=player_demo[keep].long().cpu(),
            actual=actual[keep].cpu(),
            true_bucket=true_bucket[keep].cpu(),
            player_idx=player_idx.int().cpu(),
            timesteps=timesteps.short().cpu(),
            expected=expected[keep][valid_kept].cpu(),
            loss=loss[keep][valid_kept].cpu(),
        ))

    return WarCalibrationRecords.Concat(records)
