import torch
from dataclasses import dataclass

from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model
from Model.Combined.DataPrep.Player_Dataset import Combined_Player_Dataset
from Model.Combined.Model.GraphPlots.GetTimestepWarLoss import IterWarOutputs
from Model.Combined.Model.GraphPlots.GetWarDistByDemo import PROSPECT_TYPES, TIMESTEP_BUCKETS
from Model.Combined.Utilities.WarBucketValues import GetWarBucketAverages, WarExpectedValue
from Model.Constants import db

@dataclass
class WarValueSums:
    expected: float = 0.0   # Sum of model expected WAR
    actual: float = 0.0     # Sum of actual WAR (floored at 0)
    count: int = 0          # Player-timesteps

    def __iadd__(self, other : 'WarValueSums') -> 'WarValueSums':
        self.expected += other.expected
        self.actual += other.actual
        self.count += other.count
        return self

def GetActualWar(is_hitter : bool) -> dict[int, float]:
    # Floored at 0 to match bucket 0 being valued at 0 WAR in WarExpectedValue
    war_col = "warHitter" if is_hitter else "warPitcher"
    rows = db.cursor().execute(f"SELECT mlbId, {war_col} FROM Model_Players").fetchall()
    return {mlb_id: max(war, 0.0) for mlb_id, war in rows}

def GetWarValueByDemo(
    pro_network : Pro_Model,
    col_network : Col_Model,
    dataset : Combined_Player_Dataset,
    is_hitter : bool,
    batch_size : int,
) -> dict[int, list[WarValueSums]]:
    # Returns, per prospect type, one WarValueSums per TIMESTEP_BUCKETS entry, over valid player-timesteps.

    pro_network.eval()
    col_network.eval()

    war_bucket_averages = GetWarBucketAverages(is_hitter)
    actual_war = GetActualWar(is_hitter)
    sums : dict[int, list[WarValueSums]] = {d: [WarValueSums() for _ in TIMESTEP_BUCKETS] for d in PROSPECT_TYPES}

    for output_war, _, mask_labels, _, player_demo, mlb_ids in \
            IterWarOutputs(pro_network, col_network, dataset, is_hitter, batch_size):
        T = output_war.shape[1]
        expected = WarExpectedValue(torch.softmax(output_war, dim=-1), war_bucket_averages)  # <N, T>
        actual = torch.tensor([actual_war.get(int(i), float('nan')) for i in mlb_ids.tolist()],
                              dtype=expected.dtype, device=expected.device)                 # <N>
        valid = (mask_labels[:, :T] == 1) & ~torch.isnan(actual).unsqueeze(1)                # <N, T>
        actual_ts = torch.nan_to_num(actual).unsqueeze(1).expand(-1, T)                       # <N, T>

        for demo in PROSPECT_TYPES:
            demo_mask = player_demo == demo
            if not demo_mask.any():
                continue
            exp_d, act_d, valid_d = expected[demo_mask], actual_ts[demo_mask], valid[demo_mask]
            for b, (lo, hi) in enumerate(TIMESTEP_BUCKETS):
                if lo >= T:
                    continue
                hi = T if hi is None else min(hi, T)
                m = valid_d[:, lo:hi]
                sums[demo][b] += WarValueSums(
                    expected=exp_d[:, lo:hi][m].sum().item(),
                    actual=act_d[:, lo:hi][m].sum().item(),
                    count=int(m.sum().item()))

    return sums
