import itertools
import math
import warnings
import optuna
import pandas as pd

from PitchModel.Stuff.Model.PitchModel import PitchModelArgs
from PitchModel.Stuff.DataPrep.PrepMap import PrepMapConfig, STANDARD_PREP_MAP_CONFIG
from PitchModel.Stuff.Model.ModelOutputType import ModelVariantType, ModelOutputType
from PitchModel.Stuff.Tuning.TuningData import TuningData
from PitchModel.Stuff.Tuning.TuneFunction import (
    TuneGroup, PREP_MAP_GROUPS, GetTunedParameterNames, BuildTrialArgs, BuildTrialPrepMapConfig, TrainFolds,
    _SEARCH_SPACE, _IntParameter, _CategoricalParameter)

def _CheckPrepMapGroups(groups : list[TuneGroup]) -> None:
    not_prep_map = [group.name for group in groups if group not in PREP_MAP_GROUPS]
    if len(not_prep_map) > 0:
        raise ValueError(f"{not_prep_map} are model hyperparameter groups, only "
                         f"{[group.name for group in PREP_MAP_GROUPS]} can be grid searched")

def GetPrepMapGrid(groups : list[TuneGroup]) -> list[dict[str, int | str]]:
    """Every combination of the parameters in groups, as optuna params"""
    _CheckPrepMapGroups(groups)
    
    choices : dict[str, list[int | str]] = {}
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
        groups : list[TuneGroup],
        evaluations_per_config : int = 1) -> int:
    
    # A RUNNING trial is left by a killed kernel and needs to be redone.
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

def RunPrepMapEvaluation(
            trial : optuna.trial.Trial,
            tuning_data : TuningData,
            model_variant_type : ModelVariantType,
            model_output_type : ModelOutputType,
            max_repeats : int,
            groups : list[TuneGroup],
            base_args : PitchModelArgs | None = None,
            base_prep_config : PrepMapConfig | None = None) -> float:
    
    _CheckPrepMapGroups(groups)
    args = BuildTrialArgs(trial, model_variant_type, model_output_type, [], base_args)
    prep_config = BuildTrialPrepMapConfig(trial, model_variant_type, groups, base_prep_config)
    data_prep, io_data = tuning_data.Get(prep_config)
    
    match model_variant_type:
        case ModelVariantType.Stuff:
            input_size = data_prep.GetStuffInputSize()
            variance_kept = data_prep.GetStuffVarianceKept()
        case ModelVariantType.Combined:
            input_size = data_prep.GetCombinedInputSize()
            variance_kept = data_prep.GetCombinedVarianceKept()
    
    fold_losses = TrainFolds(args, data_prep, io_data, model_output_type, max_repeats)
    
    # Folds are the same for every trial, so per-fold losses allow paired comparisons between configs
    trial.set_user_attr("prep_map", prep_config.Describe())
    trial.set_user_attr("input_size", input_size)
    trial.set_user_attr("pca_variance_kept", variance_kept)
    trial.set_user_attr("fold_losses", fold_losses)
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
        groups : list[TuneGroup],
        base_prep_config : PrepMapConfig | None = None,
        alpha : float = 0.01) -> pd.DataFrame:
    """
    One row per combination, best first. Losses are per fold (trial value / number of folds).
    
    Each combination is compared to base_prep_config (the standard PrepMap by default) with loss = fold + config + noise,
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
    base_name = (base_prep_config if base_prep_config is not None else STANDARD_PREP_MAP_CONFIG).Describe()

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
        row["pca_variance_kept"] = attrs_by_key[key]["pca_variance_kept"]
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
