import gc
import itertools
import math
import warnings
import dataclasses
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Iterable

import optuna
import pandas as pd
import torch

from Model.Pro.DataPrep.Prep_Map import PrepMapConfig, BioEncoding, STANDARD_PREP_MAP_CONFIG
from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model
from Model.Combined.DataPrep.Data_Prep import Combined_Data_Prep, Combined_IO
from Model.Combined.DataPrep.FoldGeneration import GetDisjointTrainIndices
from Model.Combined.DataPrep.Player_Dataset import Create_Test_Train_Datasets, Combined_Player_Dataset
from Model.Combined.Model.Model_Train import TrainAndGraph
from Model.Combined.Tuning.ProPrepMapTuningData import ProPrepMapTuningData
from Model.Constants import device

class PrepMapTuneGroup(Enum):
    Bio = 0
    MeanRevert = 1
    PcaDrop = 2     # Main stat block of the player type being tuned (off for hitters, pit for pitchers)

@dataclass(frozen=True)
class _IntParameter:
    low : int
    high : int

@dataclass(frozen=True)
class _CategoricalParameter:
    choices : tuple[Any, ...]

_SEARCH_SPACE : dict[PrepMapTuneGroup, dict[str, _IntParameter | _CategoricalParameter]] = {
    PrepMapTuneGroup.Bio: {
        "bio": _CategoricalParameter(tuple(e.value for e in BioEncoding)),
    },
    PrepMapTuneGroup.MeanRevert: {
        "mean_revert_cutoff": _CategoricalParameter((0, 3, 4, 7)), # 0 is no reversion
    },
    PrepMapTuneGroup.PcaDrop: {
        "pca_drop": _IntParameter(0, 2),
    },
}

# A fold whose WAR loss ends above this blew up and is retrained (values from DevTesting/test_smoothing.ipynb)
_BLOWUP_LOSS = {True: 9.5, False: 10.0}

# Not relative to the working directory, so that this can be used from any folder
_MODELS_DIR = Path(__file__).resolve().parents[2] / "Models"
_MODEL_NAME_PRO = str(_MODELS_DIR / "no_name_pro")
_MODEL_NAME_COL = str(_MODELS_DIR / "no_name_col")

# train_idx, pro_network, col_network, train_dataset, test_dataset
FoldTrainedCallback = Callable[[int, Pro_Model, Col_Model, Combined_Player_Dataset, Combined_Player_Dataset], None]

def GetTunedParameterNames(groups : list[PrepMapTuneGroup]) -> list[str]:
    return [name for group in groups for name in _SEARCH_SPACE[group]]

def GetStudyName(is_hitter : bool, groups : list[PrepMapTuneGroup], tag : str = "") -> str:
    group_names = "+".join(group.name for group in groups)
    name = f"Pro_{'Hitter' if is_hitter else 'Pitcher'}_PrepMap_{group_names}"
    return f"{name}_{tag}" if tag != "" else name

def GetPrepMapGrid(groups : list[PrepMapTuneGroup]) -> list[dict[str, Any]]:
    """Every combination of the parameters in groups, as optuna params"""
    choices : dict[str, list[Any]] = {}
    for group in groups:
        for name, spec in _SEARCH_SPACE[group].items():
            match spec:
                case _IntParameter():
                    choices[name] = list(range(spec.low, spec.high + 1))
                case _CategoricalParameter():
                    choices[name] = list(spec.choices)

    return [dict(zip(choices, combo)) for combo in itertools.product(*choices.values())]

def EnqueuePrepMapGrid(
        study : optuna.Study,
        groups : list[PrepMapTuneGroup],
        evaluations_per_config : int = 1) -> int:

    # A RUNNING trial is left by a killed kernel, and a PRUNED one by a fold that kept blowing up, both need to be redone
    counted_states = (optuna.trial.TrialState.COMPLETE, optuna.trial.TrialState.WAITING)
    existing : dict[tuple, int] = {}
    for t in study.get_trials(deepcopy=False, states=counted_states):
        # Queued trials that have not run yet only have their params in fixed_params (same lookup optuna uses)
        params = t.system_attrs.get("fixed_params", t.params)
        key = tuple(sorted(params.items()))
        existing[key] = existing.get(key, 0) + 1

    for params in GetPrepMapGrid(groups):
        missing = evaluations_per_config - existing.get(tuple(sorted(params.items())), 0)
        for _ in range(missing):
            study.enqueue_trial(params)

    return len(study.get_trials(deepcopy=False, states=(optuna.trial.TrialState.WAITING,)))

def BuildTrialPrepMapConfig(
        trial : optuna.trial.Trial,
        is_hitter : bool,
        groups : Iterable[PrepMapTuneGroup],
        base_config : PrepMapConfig | None = None) -> PrepMapConfig:

    # Anything not being tuned keeps its base value
    config = base_config if base_config is not None else STANDARD_PREP_MAP_CONFIG
    for group in groups:
        for name, spec in _SEARCH_SPACE[group].items():
            match spec:
                case _IntParameter():
                    value = trial.suggest_int(name, spec.low, spec.high)
                case _CategoricalParameter():
                    value = trial.suggest_categorical(name, list(spec.choices))

            match name:
                case "bio":
                    config = dataclasses.replace(config, bio=BioEncoding(value))
                case "mean_revert_cutoff":
                    config = dataclasses.replace(config, mean_revert_cutoff=value)
                case "pca_drop" if is_hitter:
                    config = dataclasses.replace(config, off_pca_drop=value)
                case "pca_drop":
                    config = dataclasses.replace(config, pit_pca_drop=value)

    return config

def _GetStatVarianceKept(data_prep : Combined_Data_Prep, is_hitter : bool) -> float:
    pca = getattr(data_prep.pro_data_prep, "__off_pca" if is_hitter else "__pit_pca")
    return float(pca.explained_variance_ratio_.sum())

def TrainFolds(
            data_prep : Combined_Data_Prep,
            io_list : list[Combined_IO],
            is_hitter : bool,
            max_repeats : int,
            model_kwargs : dict[str, Any] | None = None,
            batch_size : int | None = None,
            num_epochs : int | None = None,
            blowup_loss : float | None = None,
            max_retries : int = 3,
            on_fold_trained : FoldTrainedCallback | None = None) -> tuple[list[float], int]:
    """
    WAR loss of each fold, and how many retrains blown up folds needed.
    A fold that is still blown up after max_retries is returned as is, for the caller to handle.
    on_fold_trained is called once for each fold that didn't blow up, while its networks still exist.
    """
    model_kwargs = model_kwargs if model_kwargs is not None else {}
    blowup_loss = blowup_loss if blowup_loss is not None else _BLOWUP_LOSS[is_hitter]

    fold_losses : list[float] = []
    retries = 0
    # Repeats use folds whose test sets share no players, so they are independent samples
    for train_idx in GetDisjointTrainIndices(max_repeats):
        train_dataset, test_dataset = Create_Test_Train_Datasets(
            player_list=io_list,
            is_hitter=is_hitter,
            train_idx=train_idx)

        for attempt in range(max_retries + 1):
            pro_network = Pro_Model(
                input_size=data_prep.GetProIOSize(is_hitter),
                data_prep=data_prep.pro_data_prep,
                is_hitter=is_hitter,
                **model_kwargs,
            ).to(device)
            col_network = Col_Model(
                input_size=data_prep.GetColIOSize(is_hitter),
                data_prep=data_prep.college_data_prep,
                is_hitter=is_hitter,
                output_init_state_size=pro_network.GetInitStateSize(),
            ).to(device)

            result = TrainAndGraph(
                pro_network=pro_network,
                col_network=col_network,
                train_dataset=train_dataset,
                test_dataset=test_dataset,
                is_hitter=is_hitter,
                should_output=False,
                show_progress_bar=False,
                batch_size=batch_size,
                num_epochs=num_epochs,
                pro_model_name=_MODEL_NAME_PRO,
                col_model_name=_MODEL_NAME_COL,
            )
            loss = result.best_loss_war

            if on_fold_trained is not None and loss <= blowup_loss:
                on_fold_trained(train_idx, pro_network, col_network, train_dataset, test_dataset)

            del result
            del pro_network
            del col_network
            torch.cuda.empty_cache()
            gc.collect()

            if loss <= blowup_loss:
                break
            if attempt < max_retries:
                retries += 1
                
        fold_losses.append(loss)

        del train_dataset
        del test_dataset
        torch.cuda.empty_cache()
        gc.collect()

    return fold_losses, retries

def RunPrepMapEvaluation(
            trial : optuna.trial.Trial,
            tuning_data : ProPrepMapTuningData,
            max_repeats : int,
            groups : list[PrepMapTuneGroup],
            base_config : PrepMapConfig | None = None,
            model_kwargs : dict[str, Any] | None = None,
            batch_size : int | None = None,
            num_epochs : int | None = None,
            blowup_loss : float | None = None,
            max_retries : int = 3) -> float:
    """
    Trains the default model (overridable through model_kwargs, batch_size, num_epochs) on the trial's PrepMap.
    model_kwargs are passed to the pro model, e.g. {"hidden_size": 64}.
    """
    is_hitter = tuning_data.is_hitter
    prep_config = BuildTrialPrepMapConfig(trial, is_hitter, groups, base_config)
    data_prep, io_list = tuning_data.Get(prep_config)

    fold_losses, retries = TrainFolds(
        data_prep, io_list, is_hitter, max_repeats, model_kwargs, batch_size, num_epochs, blowup_loss, max_retries)

    # Folds are the same for every trial, so per-fold losses allow paired comparisons between configs
    trial.set_user_attr("prep_map", prep_config.Describe())
    trial.set_user_attr("input_size", data_prep.GetProIOSize(is_hitter))
    trial.set_user_attr("stat_pca_variance_kept", _GetStatVarianceKept(data_prep, is_hitter))
    trial.set_user_attr("fold_losses", fold_losses)
    trial.set_user_attr("fold_retries", retries)

    # Kept out of the results, and re-enqueued by the next EnqueuePrepMapGrid
    blowup_loss = blowup_loss if blowup_loss is not None else _BLOWUP_LOSS[is_hitter]
    if any(not math.isfinite(x) or x > blowup_loss for x in fold_losses):
        raise optuna.TrialPruned(f"A fold was still blown up after {max_retries} retries: {fold_losses}")

    return sum(fold_losses)

def _HolmAdjust(p_values : list[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values, controls the chance of any false positive across all comparisons"""
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [0.0] * len(p_values)
    running_max = 0.0
    for rank, i in enumerate(order):
        running_max = max(running_max, (len(p_values) - rank) * p_values[i])
        adjusted[i] = min(running_max, 1.0)
    return adjusted

def SummarizePrepMapStudy(
        study : optuna.Study,
        groups : list[PrepMapTuneGroup],
        base_config : PrepMapConfig | None = None,
        alpha : float = 0.01) -> pd.DataFrame:
    """
    One row per combination, best first. Losses are per fold (trial value / number of folds).
    
    Each combination is compared to base_config (the standard PrepMap by default) with loss = fold + config + noise,
    since a fold's test set shifts the loss of every config the same way. The noise std is pooled across every
    (combination, fold) cell, as all trials share the same model and training noise.
        delta_vs_base       Fold-adjusted difference in loss from the base, negative is better
        delta_noise_stds    delta_vs_base in units of the noise std of a single trial's fold loss
        t_stat              delta_vs_base in standard errors, how far from the base relative to the measurement precision
        p_value             Two-sided, for this combination alone
        p_adjusted          Holm-Bonferroni across every combination compared to the base, to not reward running many
        verdict             Better/Worse if p_adjusted < alpha, Inconclusive otherwise
    """
    from scipy import stats # type: ignore
    
    names = GetTunedParameterNames(groups)
    base_name = (base_config if base_config is not None else STANDARD_PREP_MAP_CONFIG).Describe()

    # Fold losses of every complete trial, grouped by combination
    folds_by_key : dict[tuple, list[list[float]]] = {}
    attrs_by_key : dict[tuple, dict] = {}
    base_key : tuple | None = None
    for t in study.get_trials(deepcopy=False, states=(optuna.trial.TrialState.COMPLETE,)):
        fold_losses = t.user_attrs.get("fold_losses")
        if fold_losses is None or not all(math.isfinite(x) for x in fold_losses):
            continue
        key = tuple(t.params[n] for n in names)
        folds_by_key.setdefault(key, []).append(fold_losses)
        attrs_by_key[key] = t.user_attrs
        if t.user_attrs["prep_map"] == base_name:
            base_key = key
    
    if len(folds_by_key) == 0:
        return pd.DataFrame(columns=names)
    if base_key is None:
        warnings.warn(f"No complete trial uses the base PrepMap ({base_name}), so nothing is compared to it")
    
    # Losses by fold for each combination: cells[key][fold] = losses of that fold over the trials
    num_folds = min(len(folds) for trials in folds_by_key.values() for folds in trials)
    cells = {key: [[folds[f] for folds in trials] for f in range(num_folds)] for key, trials in folds_by_key.items()}
    
    # Pooled within-cell variance
    sum_squares = 0.0
    noise_df = 0
    for fold_cells in cells.values():
        for losses in fold_cells:
            mean = sum(losses) / len(losses)
            sum_squares += sum((x - mean) ** 2 for x in losses)
            noise_df += len(losses) - 1
    noise_std = math.sqrt(sum_squares / noise_df) if noise_df > 0 else float("nan")
    
    def compare_to_base(key : tuple) -> tuple[float, float, float]:
        """delta, standard error, p-value"""
        # Per-fold difference of means, weighted by the information in each fold
        weights = []
        deltas = []
        for config_losses, base_losses in zip(cells[key], cells[base_key]):
            weights.append(1 / (1 / len(config_losses) + 1 / len(base_losses)))
            deltas.append(sum(config_losses) / len(config_losses) - sum(base_losses) / len(base_losses))
        delta = sum(w * d for w, d in zip(weights, deltas)) / sum(weights)
        std_error = noise_std / math.sqrt(sum(weights))
        p_value = 2 * stats.t.sf(abs(delta / std_error), noise_df)
        return delta, std_error, p_value

    rows = []
    for key, trials in folds_by_key.items():
        trial_means = [sum(folds) / len(folds) for folds in trials]
        row = dict(zip(names, key))
        row["trials"] = len(trials)
        row["mean_loss"] = sum(trial_means) / len(trial_means)
        row["trial_std"] = pd.Series(trial_means).std()
        row["input_size"] = attrs_by_key[key]["input_size"]
        row["stat_pca_variance_kept"] = attrs_by_key[key]["stat_pca_variance_kept"]
        if base_key is not None and noise_df > 0:
            if key == base_key:
                row.update(delta_vs_base=0.0, delta_noise_stds=0.0, t_stat=0.0, p_value=float("nan"))
            else:
                delta, std_error, p_value = compare_to_base(key)
                row.update(delta_vs_base=delta, delta_noise_stds=delta / noise_std, t_stat=delta / std_error, p_value=p_value)
        rows.append(row)
    
    summary = pd.DataFrame(rows)
    if "p_value" in summary.columns:
        tested = summary["p_value"].notna()
        summary["p_adjusted"] = float("nan")
        summary.loc[tested, "p_adjusted"] = _HolmAdjust(summary.loc[tested, "p_value"].tolist())
        summary["verdict"] = "Inconclusive"
        significant = summary["p_adjusted"] < alpha
        summary.loc[significant & (summary["delta_vs_base"] < 0), "verdict"] = "Better"
        summary.loc[significant & (summary["delta_vs_base"] > 0), "verdict"] = "Worse"
        summary.loc[~tested, "verdict"] = "Base"
    
    return summary.sort_values("mean_loss").reset_index(drop=True)
