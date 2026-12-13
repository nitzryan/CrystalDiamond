from typing import Any

from Model.Calibration.Classes import WarCalibrationRecords, WarCalibrationResult
from Model.Calibration.CollectWarCalibration import CollectWarCalibration
from Model.Combined.DataPrep.Data_Prep import Combined_Data_Prep, Combined_IO
from Model.Combined.DataPrep.Player_Dataset import Combined_Player_Dataset
from Model.Combined.Tuning.ProPrepMapTune import TrainFolds
from Model.Constants import TRAIN_TEST_RATIO
from Model.Pro.Model.Player_Model import Recurrent_Model as Pro_Model
from Model.College.Model.College_Model import RNN_Model as Col_Model

# Enough disjoint folds for every player to be in exactly one test set
_NUM_FOLDS = TRAIN_TEST_RATIO + 1

def TrainWarCalibration(
    data_prep : Combined_Data_Prep,
    io_list : list[Combined_IO],
    is_hitter : bool,
    model_kwargs : dict[str, Any] | None = None,
    batch_size : int | None = None,
    num_epochs : int | None = None,
    blowup_loss : float | None = None,
    max_retries : int = 3,
) -> WarCalibrationResult:
    """Trains one model per disjoint fold, and collects the WAR predictions of each model on its test and train players"""
    test_folds : list[WarCalibrationRecords] = []
    train_folds : list[WarCalibrationRecords] = []

    def collect(
            train_idx : int,
            pro_network : Pro_Model,
            col_network : Col_Model,
            train_dataset : Combined_Player_Dataset,
            test_dataset : Combined_Player_Dataset) -> None:
        test_folds.append(CollectWarCalibration(pro_network, col_network, test_dataset, is_hitter))
        train_folds.append(CollectWarCalibration(pro_network, col_network, train_dataset, is_hitter))

    fold_losses, retries = TrainFolds(
        data_prep=data_prep,
        io_list=io_list,
        is_hitter=is_hitter,
        max_repeats=_NUM_FOLDS,
        model_kwargs=model_kwargs,
        batch_size=batch_size,
        num_epochs=num_epochs,
        blowup_loss=blowup_loss,
        max_retries=max_retries,
        on_fold_trained=collect)

    if len(test_folds) != _NUM_FOLDS:
        raise RuntimeError(f"Only {len(test_folds)} of {_NUM_FOLDS} folds trained without blowing up, "
                           f"so some players have no prediction: {fold_losses}")

    return WarCalibrationResult(
        fold_losses=fold_losses,
        retries=retries,
        test_folds=test_folds,
        train_folds=train_folds)
