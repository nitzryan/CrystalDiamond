import torch

from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model
from Model.Combined.DataPrep.Player_Dataset import Combined_Player_Dataset
from Model.Combined.Model.GraphPlots.GetTimestepWarLoss import IterWarOutputs
from Model.Combined.Model.GetWarClassCounts import GetWarClassCounts
from Model.Combined.Utilities.Types import *

# Matches DbEnums.ProspectType
PROSPECT_TYPES : dict[int, str] = {
    1: "College",
    2: "HS/JUCO",
    3: "International",
}

# Timestep ranges [lo, hi); None = through the end
TIMESTEP_BUCKETS : list[tuple[int, int | None]] = [(0, 10), (10, 20), (20, 30), (30, None)]
BUCKET_LABELS : list[str] = [f"{lo}-{hi - 1}" if hi is not None else f"{lo}+" for lo, hi in TIMESTEP_BUCKETS]

def GetWarDistByDemo(
    pro_network : Pro_Model,
    col_network : Col_Model,
    dataset : Combined_Player_Dataset,
    is_hitter : bool,
    batch_size : int,
) -> dict[int, list[WarClassCounts]]:
    # Returns, per prospect type, one WarClassCounts per TIMESTEP_BUCKETS entry.
    # Raw sums over valid player-timesteps; plotting converts to %. Sum the buckets for the aggregate.

    pro_network.eval()
    col_network.eval()

    counts : dict[int, list[WarClassCounts]] = {}

    for output_war, target_war, mask_labels, _, player_demo, _ in \
            IterWarOutputs(pro_network, col_network, dataset, is_hitter, batch_size):
        T = output_war.shape[1]
        num_classes = output_war.shape[2]
        for demo in PROSPECT_TYPES:
            demo_mask = player_demo == demo
            if not demo_mask.any():
                continue

            if demo not in counts:
                counts[demo] = [WarClassCounts(predicted=torch.zeros(num_classes), actual=torch.zeros(num_classes))
                                for _ in TIMESTEP_BUCKETS]

            out_d, tgt_d, mask_d = output_war[demo_mask], target_war[demo_mask], mask_labels[demo_mask]
            for b, (lo, hi) in enumerate(TIMESTEP_BUCKETS):
                if lo >= T:
                    continue
                hi = T if hi is None else min(hi, T)
                predicted, actual = GetWarClassCounts(out_d[:, lo:hi], tgt_d, mask_d[:, lo:hi])
                counts[demo][b] += WarClassCounts(predicted=predicted, actual=actual)

    return counts

def SumBuckets(buckets : list[WarClassCounts]) -> WarClassCounts:
    total = WarClassCounts.zeros_like(buckets[0])
    for b in buckets:
        total += b
    return total
