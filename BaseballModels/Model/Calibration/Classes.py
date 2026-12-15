from dataclasses import dataclass

import torch

@dataclass
class WarCalibrationRecords:
    """Every prediction of a dataset. Nothing is grouped, so the groups can be changed without retraining"""
    # One row per player
    mlb_ids : torch.Tensor          # (P,) long
    prospect_types : torch.Tensor   # (P,) long, keys of PROSPECT_TYPES
    actual : torch.Tensor           # (P,) Actual WAR, floored at 0
    true_bucket : torch.Tensor      # (P,) Average WAR of the bucket the player actually ended up in

    # One row per valid player-timestep
    player_idx : torch.Tensor       # (N,) int, index into the player rows
    timesteps : torch.Tensor        # (N,) short
    expected : torch.Tensor         # (N,) WAR predicted by the model
    loss : torch.Tensor             # (N,) WAR cross entropy

    @staticmethod
    def Concat(records : list['WarCalibrationRecords']) -> 'WarCalibrationRecords':
        player_idx : list[torch.Tensor] = []
        num_players = 0
        for r in records:
            player_idx.append(r.player_idx + num_players)
            num_players += r.mlb_ids.size(0)

        return WarCalibrationRecords(
            mlb_ids=torch.cat([r.mlb_ids for r in records]),
            prospect_types=torch.cat([r.prospect_types for r in records]),
            actual=torch.cat([r.actual for r in records]),
            true_bucket=torch.cat([r.true_bucket for r in records]),
            player_idx=torch.cat(player_idx),
            timesteps=torch.cat([r.timesteps for r in records]),
            expected=torch.cat([r.expected for r in records]),
            loss=torch.cat([r.loss for r in records]))

@dataclass
class WarCalibrationCell:
    group : str             # Prospect type, or name of the target
    bucket : str            # Timesteps or predicted WAR, depending on what the table is grouped by
    players : int
    players_over_10 : int   # Players with > 10 WAR, how few there are limits how precise the ratio can be
    count : int             # Player-timesteps

    # Means per player-timestep, nan if the cell is empty
    expected : float
    actual : float
    ratio : float           # expected / actual, > 1 is overpredicted
    ratio_low : float       # 90% range from resampling players
    ratio_high : float
    model_gap : float       # expected - true_bucket, what the network is responsible for
    bucket_gap : float      # true_bucket - actual, from using the same bucket averages for every player
    loss : float
    rmse : float            # Root mean squared error of expected vs actual WAR, same as the TrainAndGraph classification vs L2 comparison

@dataclass
class WarCalibrationResult:
    fold_losses : list[float]                   # WAR loss of each fold, same as TrainFolds
    retries : int
    test_folds : list[WarCalibrationRecords]    # No players are shared between folds
    train_folds : list[WarCalibrationRecords]   # Each player is in all of the folds except the one that they are tested in
