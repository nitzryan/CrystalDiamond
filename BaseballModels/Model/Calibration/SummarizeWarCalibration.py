from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np
import pandas as pd
import torch

from Model.Calibration.Classes import WarCalibrationCell, WarCalibrationRecords, WarCalibrationResult
from Model.Combined.Model.GraphPlots.GetWarDistByDemo import PROSPECT_TYPES, TIMESTEP_BUCKETS, BUCKET_LABELS
from Model.Combined.Model.GraphPlots.GetWarValueByPrediction import WAR_PREDICTION_GROUPS, PREDICTION_GROUP_LABELS

CalibrationGroupBy = Literal['timestep', 'prediction']
CalibrationDataset = Literal['test', 'train']

_STAR_WAR = 10
_RANGE_PERCENTILES = (5, 95)

_ALL_TYPES = list(PROSPECT_TYPES)

@dataclass(frozen=True)
class _Grouping:
    buckets : list[tuple[float, float | None]]          # [lo, hi), None = no upper limit
    labels : list[str]
    targets : dict[str, tuple[str, list[int], list[int]]]   # name -> (bucket label, prospect types, indices of buckets)

# Targets were chosen before trying any changes, so that changes are not judged on whichever of the small cells happened to move
# Same buckets as the TrainAndGraph plots
_GROUPINGS : dict[CalibrationGroupBy, _Grouping] = {
    'timestep': _Grouping(
        buckets=TIMESTEP_BUCKETS,
        labels=BUCKET_LABELS,
        targets={
            "Target: HS + Intl early": ("0-19", [2, 3], [0, 1]),
            "Target: College": ("0-29", [1], [0, 1, 2]),
            "Target: Everyone late": ("30+", _ALL_TYPES, [3]),
            "Overall": ("All", _ALL_TYPES, [0, 1, 2, 3]),
        }),
    'prediction': _Grouping(
        buckets=WAR_PREDICTION_GROUPS,
        labels=PREDICTION_GROUP_LABELS,
        targets={
            "Target: College": ("0.1-6", [1], [0, 1, 2, 3]),    # Overpredicted by the baseline
            "Target: Intl": ("0.1-3", [3], [0, 1, 2]),          # Underpredicted by the baseline
        }),
}

@dataclass
class _PlayerSums:
    """Sums over the timesteps of each player in each bucket, all <P, Buckets>"""
    count : np.ndarray
    expected : np.ndarray
    loss : np.ndarray
    sq_err : np.ndarray     # (expected - actual) ** 2

def PoolFolds(records : list[WarCalibrationRecords]) -> WarCalibrationRecords:
    """Joins the test records of folds whose test sets share no players (see GetDisjointTrainIndices)"""
    seen : set[int] = set()
    for r in records:
        ids = set(r.mlb_ids.tolist())
        overlap = seen & ids
        if overlap:
            raise ValueError(f"{len(overlap)} players are in more than one fold, only folds with disjoint test sets can be pooled")
        seen |= ids
    return WarCalibrationRecords.Concat(records)

def SummarizeResult(
    result : WarCalibrationResult,
    group_by : CalibrationGroupBy = 'timestep',
    dataset : CalibrationDataset = 'test',
    num_resamples : int = 1000,
) -> pd.DataFrame:
    """
    Test folds are pooled, so every player is predicted once by a model that didn't train on them.
    Train folds share players, so each is summarized alone and the values (including the counts) are the mean of the folds.
    """
    if dataset == 'test':
        return SummarizeWarCalibration(PoolFolds(result.test_folds), group_by, num_resamples)

    folds = pd.concat([SummarizeWarCalibration(r, group_by, num_resamples) for r in result.train_folds])
    return folds.groupby(["group", "bucket"], sort=False).mean().reset_index()

def SummarizeWarCalibration(
    records : WarCalibrationRecords,
    group_by : CalibrationGroupBy = 'timestep',
    num_resamples : int = 1000, # 0 to skip the range of the ratio, which is most of the runtime
    seed : int = 0,
) -> pd.DataFrame:
    """One row for each prospect type and bucket, followed by the targets"""
    grouping = _GROUPINGS[group_by]
    sums = _SumByPlayer(records, records.timesteps if group_by == 'timestep' else records.expected, grouping.buckets)

    groups : list[tuple[str, str, list[int], list[int]]] = []
    for types, name in [([d], name) for d, name in PROSPECT_TYPES.items()] + [(_ALL_TYPES, "All")]:
        for b, label in enumerate(grouping.labels):
            groups.append((name, label, types, [b]))
    for name, (label, types, buckets) in grouping.targets.items():
        groups.append((name, label, types, buckets))

    return pd.DataFrame([
        asdict(_SummarizeCell(records, sums, name, label, types, buckets, num_resamples, seed))
        for name, label, types, buckets in groups])

def _SumByPlayer(
    records : WarCalibrationRecords,
    values : torch.Tensor,  # <N>, what the buckets are of
    buckets : list[tuple[float, float | None]],
) -> _PlayerSums:
    bucket_idx = torch.full((values.size(0),), -1, dtype=torch.long) # Stays -1 if not in any bucket
    for b, (lo, hi) in enumerate(buckets):
        mask = values >= lo
        if hi is not None:
            mask &= values < hi
        bucket_idx[mask] = b

    in_bucket = bucket_idx >= 0
    num_players = records.mlb_ids.size(0)
    flat_idx = (records.player_idx.long() * len(buckets) + bucket_idx)[in_bucket]

    def sum_values(v : torch.Tensor) -> np.ndarray:
        return torch.bincount(flat_idx, weights=v[in_bucket].double(), minlength=num_players * len(buckets)) \
            .reshape(num_players, len(buckets)).numpy()

    return _PlayerSums(
        count=sum_values(torch.ones_like(records.expected)),
        expected=sum_values(records.expected),
        loss=sum_values(records.loss),
        sq_err=sum_values((records.expected - records.actual[records.player_idx.long()]) ** 2))

def _SummarizeCell(
    records : WarCalibrationRecords,
    sums : _PlayerSums,
    group : str,
    bucket : str,
    prospect_types : list[int],
    buckets : list[int],
    num_resamples : int,
    seed : int,
) -> WarCalibrationCell:

    # Combine the buckets of each player, since all of a player's timesteps share the same outcome
    count = sums.count[:, buckets].sum(axis=1)
    mask = np.isin(records.prospect_types.numpy(), prospect_types) & (count > 0)
    if not mask.any():
        nan = float('nan')
        return WarCalibrationCell(
            group=group, bucket=bucket, players=0, players_over_10=0, count=0, expected=nan, actual=nan,
            ratio=nan, ratio_low=nan, ratio_high=nan, model_gap=nan, bucket_gap=nan, loss=nan, rmse=nan)

    count = count[mask]
    expected = sums.expected[:, buckets].sum(axis=1)[mask]
    loss = sums.loss[:, buckets].sum(axis=1)[mask]
    sq_err = sums.sq_err[:, buckets].sum(axis=1)[mask]
    player_war = records.actual.numpy()[mask]
    actual = player_war * count
    true_bucket = records.true_bucket.numpy()[mask] * count

    total = count.sum()
    ratio_low, ratio_high = _ResampleRatio(expected, actual, num_resamples, seed)
    return WarCalibrationCell(
        group=group,
        bucket=bucket,
        players=int(mask.sum()),
        players_over_10=int((player_war > _STAR_WAR).sum()),
        count=int(total),
        expected=expected.sum() / total,
        actual=actual.sum() / total,
        ratio=expected.sum() / actual.sum() if actual.sum() > 0 else float('nan'),
        ratio_low=ratio_low,
        ratio_high=ratio_high,
        model_gap=(expected.sum() - true_bucket.sum()) / total,
        bucket_gap=(true_bucket.sum() - actual.sum()) / total,
        loss=loss.sum() / total,
        rmse=float(np.sqrt(sq_err.sum() / total)),
    )

def _ResampleRatio(expected : np.ndarray, actual : np.ndarray, num_resamples : int, seed : int) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(expected)
    ratios : list[float] = []
    for _ in range(num_resamples):
        sample = rng.integers(0, n, n)
        actual_sum = actual[sample].sum()
        if actual_sum > 0:
            ratios.append(expected[sample].sum() / actual_sum)
    if len(ratios) == 0:
        return float('nan'), float('nan')
    low, high = np.percentile(ratios, _RANGE_PERCENTILES)
    return float(low), float(high)
