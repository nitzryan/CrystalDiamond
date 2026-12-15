import math
from dataclasses import dataclass

import torch

from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model
from Model.Combined.DataPrep.Player_Dataset import Combined_Player_Dataset
from Model.Combined.Model.GraphPlots.GetWarValueByDemo import IterWarValues
from Model.Combined.Model.Graphing import GraphTimestepCompare

# Test-only comparison of the bucketed classification WAR head against an L2 regression WAR head.
# Both are scored the same way: expected WAR (classification) or predicted WAR (regression) against actual WAR floored at 0.

@dataclass
class WarErrorResult:
    timesteps : list[int]
    rmse : list[float]      # Per timestep
    mae : list[float]       # Per timestep
    pct : list[float]       # % of players with a valid sample at each timestep
    total_rmse : float
    total_mae : float
    total_pearson : float

def GetTimestepWarError(
    pro_network : Pro_Model,
    col_network : Col_Model,
    dataset : Combined_Player_Dataset,
    is_hitter : bool,
    batch_size : int,
    min_pct_cutoff : float,
) -> WarErrorResult:
    sq_sum = torch.zeros(0, dtype=torch.float64)
    abs_sum = torch.zeros(0, dtype=torch.float64)
    count = torch.zeros(0, dtype=torch.float64)
    num_players = 0
    # Sums for the Pearson correlation over all valid player-timesteps
    sx = sy = sxx = syy = sxy = 0.0

    for expected, actual, valid, _ in IterWarValues(pro_network, col_network, dataset, is_hitter, batch_size):
        T = expected.shape[1]
        if T > count.shape[0]:
            pad = T - count.shape[0]
            sq_sum = torch.cat((sq_sum, torch.zeros(pad, dtype=torch.float64)))
            abs_sum = torch.cat((abs_sum, torch.zeros(pad, dtype=torch.float64)))
            count = torch.cat((count, torch.zeros(pad, dtype=torch.float64)))

        expected = expected.double()
        actual = actual.double()
        valid_f = valid.double()
        err = (expected - actual) * valid_f
        sq_sum[:T] += (err ** 2).sum(dim=0).cpu()
        abs_sum[:T] += err.abs().sum(dim=0).cpu()
        count[:T] += valid_f.sum(dim=0).cpu()
        num_players += int(valid.any(dim=1).sum().item())

        x, y = expected[valid], actual[valid]
        sx += x.sum().item()
        sy += y.sum().item()
        sxx += (x * x).sum().item()
        syy += (y * y).sum().item()
        sxy += (x * y).sum().item()

    n = count.sum().item()
    total_rmse = math.sqrt(sq_sum.sum().item() / max(n, 1))
    total_mae = abs_sum.sum().item() / max(n, 1)
    cov = sxy - sx * sy / max(n, 1)
    var_x = sxx - sx * sx / max(n, 1)
    var_y = syy - sy * sy / max(n, 1)
    total_pearson = cov / math.sqrt(var_x * var_y) if var_x > 0 and var_y > 0 else float('nan')

    rmse = (sq_sum / count.clamp(min=1)).sqrt().tolist()
    mae = (abs_sum / count.clamp(min=1)).tolist()
    pct = (count / max(num_players, 1) * 100).tolist()

    # Keep up to the last timestep that meets the coverage cutoff, same as GetTimestepWarLoss
    last = max((i for i, p in enumerate(pct) if p >= min_pct_cutoff), default=0)
    return WarErrorResult(
        timesteps=list(range(last + 1)),
        rmse=rmse[:last + 1],
        mae=mae[:last + 1],
        pct=pct[:last + 1],
        total_rmse=total_rmse,
        total_mae=total_mae,
        total_pearson=total_pearson,
    )

def BuildWarRegressionPlots(
    cls_pro_network : Pro_Model,
    cls_col_network : Col_Model,
    reg_pro_network : Pro_Model,
    reg_col_network : Col_Model,
    train_dataset : Combined_Player_Dataset,
    test_dataset : Combined_Player_Dataset,
    is_hitter : bool,
    batch_size : int,
    timestep_pct_cutoff : float,
) -> list[tuple[str, str, "callable"]]:
    results : dict[str, dict[str, WarErrorResult]] = {}
    for split, dataset in (("Train", train_dataset), ("Test", test_dataset)):
        results[split] = {
            "Classification": GetTimestepWarError(cls_pro_network, cls_col_network, dataset, is_hitter, batch_size, timestep_pct_cutoff),
            "L2 Regression": GetTimestepWarError(reg_pro_network, reg_col_network, dataset, is_hitter, batch_size, timestep_pct_cutoff),
        }

    print("WAR error vs actual WAR (floored at 0), all valid player-timesteps")
    print(f"{'Split':<6} {'Model':<16} {'RMSE':>8} {'MAE':>8} {'Pearson':>8}")
    for split, by_model in results.items():
        for model_name, r in by_model.items():
            print(f"{split:<6} {model_name:<16} {r.total_rmse:>8.4f} {r.total_mae:>8.4f} {r.total_pearson:>8.4f}")

    plots : list[tuple[str, str, "callable"]] = []
    for split in ("Test", "Train"):
        by_model = results[split]
        # Both models use the same dataset and cutoff, so the timesteps line up
        ref = by_model["Classification"]
        title = f"PRO WAR RMSE per Timestep, Classification vs L2 ({split})"
        plots.append((
            "WAR: Classification vs L2",
            title,
            lambda by_model=by_model, ref=ref, title=title: GraphTimestepCompare(
                ref.timesteps,
                {name: r.rmse[:len(ref.timesteps)] for name, r in by_model.items()},
                ref.pct,
                ylabel="RMSE (WAR)",
                title=title)
        ))

    # All 4 together, to show the train/test gap of each model. Color is the model, dashed is train
    # Train and test can reach the cutoff at different timesteps, so only keep the timesteps both have
    num_ts = min(len(results["Test"]["Classification"].timesteps), len(results["Train"]["Classification"].timesteps))
    colors = {"Classification": "tab:blue", "L2 Regression": "tab:orange"}
    series : dict[str, list[float]] = {}
    styles : dict[str, dict] = {}
    for split, linestyle in (("Test", "-"), ("Train", "--")):
        for name, r in results[split].items():
            label = f"{name} ({split})"
            series[label] = r.rmse[:num_ts]
            styles[label] = {"color": colors[name], "linestyle": linestyle}
    title = "PRO WAR RMSE per Timestep, Classification vs L2 (Train and Test)"
    plots.append((
        "WAR: Classification vs L2",
        title,
        lambda: GraphTimestepCompare(
            list(range(num_ts)),
            series,
            results["Test"]["Classification"].pct[:num_ts],
            ylabel="RMSE (WAR)",
            title=title,
            styles=styles)
    ))
    return plots
