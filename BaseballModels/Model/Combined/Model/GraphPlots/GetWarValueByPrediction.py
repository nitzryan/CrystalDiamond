from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model
from Model.Combined.DataPrep.Player_Dataset import Combined_Player_Dataset
from Model.Combined.Model.GraphPlots.GetWarDistByDemo import PROSPECT_TYPES
from Model.Combined.Model.GraphPlots.GetWarValueByDemo import IterWarValues, WarValueSums

# Expected WAR ranges [lo, hi); None = no upper limit. Not the same as TOTAL_WAR_BUCKETS, which are the model's classes
# Most predictions are near 0, so the low groups are narrow to keep the mean of each group close to its median
# Below 0.1 is left out, the model gives those players no real chance so the ratio there doesn't matter
WAR_PREDICTION_GROUPS : list[tuple[float, float | None]] = [(0.1, 0.3), (0.3, 1), (1, 3), (3, 6), (6, None)]
PREDICTION_GROUP_LABELS : list[str] = [f"{lo}-{hi}" if hi is not None else f"{lo}+" for lo, hi in WAR_PREDICTION_GROUPS]

def GetWarValueByPrediction(
    pro_network : Pro_Model,
    col_network : Col_Model,
    dataset : Combined_Player_Dataset,
    is_hitter : bool,
    batch_size : int,
) -> dict[int, list[WarValueSums]]:
    # Returns, per prospect type, one WarValueSums per WAR_PREDICTION_GROUPS entry, over valid player-timesteps.
    # Each timestep is grouped by its own prediction, so a player can be in multiple groups.

    sums : dict[int, list[WarValueSums]] = {d: [WarValueSums() for _ in WAR_PREDICTION_GROUPS] for d in PROSPECT_TYPES}

    for expected, actual, valid, player_demo in \
            IterWarValues(pro_network, col_network, dataset, is_hitter, batch_size):
        for demo in PROSPECT_TYPES:
            valid_d = valid & (player_demo == demo).unsqueeze(1)    # <N, T>
            for g, (lo, hi) in enumerate(WAR_PREDICTION_GROUPS):
                m = valid_d & (expected >= lo)
                if hi is not None:
                    m &= expected < hi
                sums[demo][g] += WarValueSums(
                    expected=expected[m].sum().item(),
                    actual=actual[m].sum().item(),
                    count=int(m.sum().item()),
                    players=int(m.any(dim=1).sum().item()))         # Each player is a single row of the dataset

    return sums
