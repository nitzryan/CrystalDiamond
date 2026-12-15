import math
import pickle
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from Model.Calibration.Classes import WarCalibrationResult
from Model.Calibration.SummarizeWarCalibration import CalibrationDataset, CalibrationGroupBy, SummarizeResult
from Model.Calibration.TrainWarCalibration import TrainWarCalibration
from Model.Combined.Tuning.ProPrepMapTuningData import ProPrepMapTuningData
from Model.Pro.DataPrep.Prep_Map import BioEncoding, PrepMapConfig

@dataclass(frozen=True)
class CalibrationExperiment:
    name : str
    use_pick_by_type : bool = False         # BioEncoding.PickByType instead of BioEncoding.Full
    use_war_head_bio : bool = False         # Bio given directly to the WAR head
    use_war_head_timestep : bool = False    # Timestep given directly to the WAR head

    def GetPrepMapConfig(self) -> PrepMapConfig:
        if self.use_pick_by_type:
            print("Use Pick By Type does nothing for new models, kept for supporting old runs")
        if self.use_war_head_bio != self.use_war_head_timestep:
            print("War Head Split not supported, either enables both, kept for supporting old runs")
        return PrepMapConfig(bio=BioEncoding.Full)

@dataclass
class ExperimentResults:
    experiment : CalibrationExperiment
    repeats : list[WarCalibrationResult]

def LoadResults(results_file : Path) -> dict[str, ExperimentResults]:
    if not results_file.exists():
        return {}
    with open(results_file, 'rb') as file:
        return pickle.load(file)

def _SaveResults(results : dict[str, ExperimentResults], results_file : Path) -> None:
    # Written to another file first, so that stopping in the middle of a save can't lose the existing results
    results_file.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = results_file.with_suffix('.tmp')
    with open(tmp_file, 'wb') as file:
        pickle.dump(results, file)
    tmp_file.replace(results_file)

def RunExperiments(
    tuning_data : ProPrepMapTuningData,
    experiments : list[CalibrationExperiment],
    num_repeats : int,
    results_file : Path,
    num_epochs : int | None = None,
    blowup_loss : float | None = None,
) -> dict[str, ExperimentResults]:
    """
    Trains every experiment on the 4 disjoint folds, num_repeats times.
    Results are saved after each repeat and finished repeats are skipped, so this can be stopped and rerun.
    Use a new results_file after changing anything besides the experiments (data, cutoff, hyperparameters, epochs).
    """
    if len({e.name for e in experiments}) != len(experiments):
        raise ValueError("Every experiment needs a different name")

    results = LoadResults(results_file)
    for e in experiments:
        if e.name in results and results[e.name].experiment != e:
            raise ValueError(f"{results_file} already has different options saved as '{e.name}', rename the experiment")

    # Data only needs to be rebuilt when the PrepMap changes, so run the experiments that share one together
    for e in sorted(experiments, key=lambda e: e.GetPrepMapConfig().Describe()):
        result = results.setdefault(e.name, ExperimentResults(experiment=e, repeats=[]))
        while len(result.repeats) < num_repeats:
            print(f"{e.name}: repeat {len(result.repeats) + 1}/{num_repeats}")
            data_prep, io_list = tuning_data.Get(e.GetPrepMapConfig())
            result.repeats.append(TrainWarCalibration(
                data_prep=data_prep,
                io_list=io_list,
                is_hitter=tuning_data.is_hitter,
                model_kwargs={
                    # Insert temp pairs here
                    },
                num_epochs=num_epochs,
                blowup_loss=blowup_loss))
            _SaveResults(results, results_file)

    return results

def CompareLosses(results : dict[str, ExperimentResults], baseline : str) -> pd.DataFrame:
    """
    WAR loss of each experiment compared to the baseline on the same folds, negative delta is better.
    p_value only covers training noise (repeats of the same fold). It is for each experiment alone, so expect
    some low values by chance if many experiments are run.
    """
    from scipy import stats # type: ignore

    # One row per repeat, one column per fold
    losses = {name: pd.DataFrame([r.fold_losses for r in result.repeats])
              for name, result in results.items() if len(result.repeats) > 0}

    # Variation between repeats of the same experiment and fold
    sum_squares = sum(((l - l.mean()) ** 2).to_numpy().sum() for l in losses.values())
    noise_df = sum((len(l) - 1) * l.shape[1] for l in losses.values())
    noise_std = math.sqrt(sum_squares / noise_df) if noise_df > 0 else float('nan')

    base = losses[baseline]
    rows = []
    for name, l in losses.items():
        delta = (l.mean() - base.mean()).mean()
        row = {"experiment": name, "repeats": len(l), "mean_loss": l.mean().mean(), "delta": delta,
               "folds_better": int((l.mean() < base.mean()).sum())}
        if name != baseline and noise_df > 0:
            std_error = noise_std * math.sqrt((1 / len(l) + 1 / len(base)) / l.shape[1])
            row["std_error"] = std_error
            row["p_value"] = 2 * stats.t.sf(abs(delta / std_error), noise_df)
        rows.append(row)
    return pd.DataFrame(rows).set_index("experiment").sort_values("mean_loss")

def CompareCalibration(
    results : dict[str, ExperimentResults],
    value : str = "ratio",
    group_by : CalibrationGroupBy = 'timestep',
    dataset : CalibrationDataset = 'test',
) -> pd.DataFrame:
    """
    A column of WarCalibrationCell for every cell and experiment, as the mean and standard deviation across repeats.
    The standard deviation is how much a cell moves from training alone, smaller differences than that are not real.
    loss and rmse can only be grouped by timestep, see the error below.
    """
    if value in ("loss", "rmse") and group_by == 'prediction':
        raise ValueError(f"Each experiment has different player-timesteps in each prediction group, so their {value} can't be compared")

    summaries = pd.concat([
        SummarizeResult(r, group_by, dataset, num_resamples=0).assign(experiment=name)
        for name, result in results.items() for r in result.repeats])
    table = summaries.groupby(["group", "bucket", "experiment"])[value].agg(["mean", "std"]).unstack("experiment")

    # Put back in the original order
    rows = pd.MultiIndex.from_frame(summaries[["group", "bucket"]].drop_duplicates())
    columns = pd.MultiIndex.from_product([summaries["experiment"].unique(), ["mean", "std"]])
    return table.swaplevel(axis=1).reindex(index=rows, columns=columns)
