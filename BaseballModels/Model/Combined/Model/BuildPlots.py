from Model.Combined.Utilities.Types import *
from Model.Combined.Model.GraphPlots.GetTimestepWarBrier import GetTimestepWarBrier, GetTimestepWarBrierCollege
from Model.Combined.Model.GraphPlots.GetTimestepWarLoss import GetTimestepWarLoss
from Model.Combined.Model.GraphPlots.GetWarDistByDemo import GetWarDistByDemo, SumBuckets, PROSPECT_TYPES, BUCKET_LABELS
from Model.Combined.Model.GraphPlots.GetWarValueByDemo import GetWarValueByDemo
from Model.Combined.Model.GraphPlots.GetWarValueByPrediction import GetWarValueByPrediction, PREDICTION_GROUP_LABELS
from Model.Combined.Model.GraphPlots.CompareWarRegression import BuildWarRegressionPlots
from Model.Combined.Model.Graphing import *
from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model
from Model.Combined.DataPrep.Player_Dataset import Combined_Player_Dataset

def BuildPlots(
    epoch_counter: list[int],
    train_history: list[EpochResult],
    test_history: list[EpochResult],
    element_list: list[str],
    pro_network : Pro_Model,
    col_network : Col_Model,
    train_dataset : Combined_Player_Dataset,
    test_dataset : Combined_Player_Dataset,
    is_hitter : bool,
    batch_size : int,
    timestep_pct_cutoff : float,
    war_regression_networks : tuple[Pro_Model, Col_Model] | None = None,
) -> list[tuple[str, "callable"]]:
    # Test-only classification vs L2 regression run: only the comparison is wanted, skip all other plots
    if war_regression_networks is not None:
        reg_pro_network, reg_col_network = war_regression_networks
        ShowPlotDropdown(BuildWarRegressionPlots(
            pro_network, col_network, reg_pro_network, reg_col_network,
            train_dataset, test_dataset, is_hitter, batch_size, timestep_pct_cutoff))
        return

    num_war_classes = len(train_history[0].pro_war_dist.pred_pct)
    col_num_war_classes = len(train_history[0].col_war_dist.pred_pct)
    
    tr_ts, tr_avg, tr_pct = GetTimestepWarLoss(
        pro_network, col_network, train_dataset, is_hitter, batch_size, timestep_pct_cutoff)
    te_ts, te_avg, te_pct = GetTimestepWarLoss(
        pro_network, col_network, test_dataset, is_hitter, batch_size, timestep_pct_cutoff)
    
    plots : list[tuple[str, str, "callable"]] = [] # (category, title, fn)
    # Output Losses
    num_elements = len(element_list)
    for n in range(num_elements):
        plots.append((
            "Losses (Pro)" if element_list[n].startswith("PRO") else "Losses (College)",
            element_list[n],
            lambda n=n: GraphLoss(
                epoch_counter,
                [r.avg_loss[n] for r in train_history],
                [r.avg_loss[n] for r in test_history],
                title=element_list[n])
        ))

    # Brier Score
    plots.append((
        "Brier",
        "PRO WAR Brier Score",
        lambda: GraphLoss(
            epoch_counter,
            [r.pro_brier_total for r in train_history],
            [r.pro_brier_total for r in test_history],
            loss_name="Brier Score", title="PRO WAR Brier Score")
    ))
    plots.append((
        "Brier",
        "COL WAR Brier Score",
        lambda: GraphLoss(
            epoch_counter,
            [r.col_brier_total for r in train_history],
            [r.col_brier_total for r in test_history],
            loss_name="Brier Score", title="COL WAR Brier Score")
    ))

    # WAR Distribution
    for c in range(num_war_classes):
        plots.append((
            "WAR Class Distribution",
            f"PRO WAR Class {c} Distribution",
            lambda c=c: GraphClassCounts(
                epoch_counter,
                [r.pro_war_dist.pred_pct[c] for r in train_history],
                [r.pro_war_dist.actual_pct[c] for r in train_history],
                [r.pro_war_dist.pred_pct[c] for r in test_history],
                [r.pro_war_dist.actual_pct[c] for r in test_history],
                title=f"PRO WAR Class {c} Distribution")
        ))
    for c in range(col_num_war_classes):
        plots.append((
            "WAR Class Distribution",
            f"COL WAR Class {c} Distribution",
            lambda c=c: GraphClassCounts(
                epoch_counter,
                [r.col_war_dist.pred_pct[c] for r in train_history],
                [r.col_war_dist.actual_pct[c] for r in train_history],
                [r.col_war_dist.pred_pct[c] for r in test_history],
                [r.col_war_dist.actual_pct[c] for r in test_history],
                title=f"COL WAR Class {c} Distribution")
        ))

    # WAR Distribution by Prospect Type (final model only)
    train_demo_dist = GetWarDistByDemo(pro_network, col_network, train_dataset, is_hitter, batch_size)
    test_demo_dist = GetWarDistByDemo(pro_network, col_network, test_dataset, is_hitter, batch_size)
    demos = [(d, name) for d, name in PROSPECT_TYPES.items() if d in train_demo_dist and d in test_demo_dist]
    for demo, demo_name in demos:
        plots.append((
            "By Prospect Type",
            f"PRO WAR Distribution ({demo_name})",
            lambda demo=demo, demo_name=demo_name: GraphClassDistByDemo(
                SumBuckets(train_demo_dist[demo]), SumBuckets(test_demo_dist[demo]),
                title=f"PRO WAR Distribution ({demo_name})")
        ))
    for demo, demo_name in demos:
        plots.append((
            "By Prospect Type",
            f"PRO WAR Calibration by Timestep ({demo_name})",
            lambda demo=demo, demo_name=demo_name: GraphClassCalibrationHeatmap(
                train_demo_dist[demo], test_demo_dist[demo], BUCKET_LABELS,
                title=f"PRO WAR Calibration by Timestep ({demo_name})")
        ))

    # Expected WAR vs actual WAR by Prospect Type (final model only)
    train_war_value = GetWarValueByDemo(pro_network, col_network, train_dataset, is_hitter, batch_size)
    test_war_value = GetWarValueByDemo(pro_network, col_network, test_dataset, is_hitter, batch_size)
    plots.append((
        "By Prospect Type",
        "PRO WAR Expected Value Calibration",
        lambda: GraphWarValueCalibrationHeatmap(
            train_war_value, test_war_value, PROSPECT_TYPES, BUCKET_LABELS,
            title="PRO WAR Expected Value Calibration")
    ))

    # Same, but grouped by the expected WAR instead of the timestep
    train_war_prediction = GetWarValueByPrediction(pro_network, col_network, train_dataset, is_hitter, batch_size)
    test_war_prediction = GetWarValueByPrediction(pro_network, col_network, test_dataset, is_hitter, batch_size)
    plots.append((
        "By Prospect Type",
        "PRO WAR Expected Value Calibration by Prediction",
        lambda: GraphWarValueCalibrationHeatmap(
            train_war_prediction, test_war_prediction, PROSPECT_TYPES, PREDICTION_GROUP_LABELS,
            title="PRO WAR Expected Value Calibration by Prediction", ylabel='Expected WAR', log2_lim=1)
    ))

    # Loss Per Timestep
    plots.append((
        "WAR Loss per Timestep",
        "PRO WAR Loss per Timestep (Train)",
        lambda: GraphTimestepLoss(tr_ts, tr_avg, tr_pct,
                                    title="PRO WAR Loss per Timestep (Train)")
    ))
    plots.append((
        "WAR Loss per Timestep",
        "PRO WAR Loss per Timestep (Test)",
        lambda: GraphTimestepLoss(te_ts, te_avg, te_pct,
                                    title="PRO WAR Loss per Timestep (Test)")
    ))

    # Brier Skill Score and Murphy Decomposition
    train_brier_ts = GetTimestepWarBrier(
        pro_network, col_network, train_dataset, is_hitter, batch_size)
    test_brier_ts = GetTimestepWarBrier(
        pro_network, col_network, test_dataset, is_hitter, batch_size)
    plots.append((
        "Brier",
        "PRO WAR BSS per Timestep",
        lambda: GraphTimestepBSS(
            train_brier_ts.timesteps, train_brier_ts.bss,
            test_brier_ts.timesteps,  test_brier_ts.bss,
            title="PRO WAR Brier Skill Score per Timestep", show=False)
    ))
    plots.append((
        "Brier",
        "PRO WAR Brier Decomposition per Timestep (Train)",
        lambda: GraphTimestepDecomposition(
            train_brier_ts, title="PRO WAR Brier Decomposition per Timestep (Train)", show=False)
    ))
    plots.append((
        "Brier",
        "PRO WAR Brier Decomposition per Timestep (Test)",
        lambda: GraphTimestepDecomposition(
            test_brier_ts, title="PRO WAR Brier Decomposition per Timestep (Test)", show=False)
    ))

    train_col_brier_ts = GetTimestepWarBrierCollege(
        col_network, train_dataset, batch_size)
    test_col_brier_ts = GetTimestepWarBrierCollege(
        col_network, test_dataset, batch_size)
    plots.append((
        "Brier",
        "COL WAR BSS per Timestep",
        lambda: GraphTimestepBSS(
            train_col_brier_ts.timesteps, train_col_brier_ts.bss,
            test_col_brier_ts.timesteps,  test_col_brier_ts.bss,
            title="COL WAR Brier Skill Score per Timestep", show=False)
    ))
    plots.append((
        "Brier",
        "COL WAR Brier Decomposition per Timestep (Train)",
        lambda: GraphTimestepDecomposition(
            train_col_brier_ts, title="COL WAR Brier Decomposition per Timestep (Train)", show=False)
    ))
    plots.append((
        "Brier",
        "COL WAR Brier Decomposition per Timestep (Test)",
        lambda: GraphTimestepDecomposition(
            test_col_brier_ts, title="COL WAR Brier Decomposition per Timestep (Test)", show=False)
    ))

    ShowPlotDropdown(plots)