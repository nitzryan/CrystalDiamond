import gc
from dataclasses import dataclass

from Model.Combined.DataPrep.Data_Prep import Combined_Data_Prep, Combined_IO
from Model.Pro.DataPrep.Data_Prep import Data_Prep
from Model.Pro.DataPrep.Prep_Map import PrepMapConfig, CreatePrepMap
from Model.Pro.DataPrep.Output_Map import base_output_map
from Model.College.DataPrep.Data_Prep import College_Data_Prep, College_IO
from Model.College.DataPrep.Prep_Map import college_base_prep_map
from Model.College.DataPrep.Output_Map import college_output_map

@dataclass
class _PreparedData:
    config : PrepMapConfig
    data_prep : Combined_Data_Prep
    io_list : list[Combined_IO]

class ProPrepMapTuningData:
    """
    Builds the training data for one pro PrepMapConfig at a time.
    Only the pro side changes between configs, so the college data is built once and reused.
    """
    def __init__(self, is_hitter : bool):
        self.is_hitter = is_hitter
        self._conditions = Combined_Data_Prep.GetIOConditions(is_hitter=is_hitter, is_training=True)

        self._college_data_prep = College_Data_Prep(prep_map=college_base_prep_map, output_map=college_output_map)
        self._college_io : list[College_IO] = self._college_data_prep.Generate_IO_Hitters(self._conditions, (), True) if is_hitter \
            else self._college_data_prep.Generate_IO_Pitchers(self._conditions, (), True)

        self._current : _PreparedData | None = None

    def Get(self, config : PrepMapConfig) -> tuple[Combined_Data_Prep, list[Combined_IO]]:
        if self._current is None or self._current.config != config:
            # Free the old data before building the new data so both are never in memory together
            self.Clear()
            pro_data_prep = Data_Prep(prep_map=CreatePrepMap(config), output_map=base_output_map)
            data_prep = Combined_Data_Prep.BuildFromProAndCollege(pro_data_prep, self._college_data_prep)
            if self.is_hitter:
                pro_io = pro_data_prep.Generate_IO_Hitters(self._conditions, (), True)
                io_list = data_prep._Load_IO_Hitters(pro_io, self._college_io)
            else:
                pro_io = pro_data_prep.Generate_IO_Pitchers(self._conditions, (), True)
                io_list = data_prep._Load_IO_Pitchers(pro_io, self._college_io)
            self._current = _PreparedData(config=config, data_prep=data_prep, io_list=io_list)

        return self._current.data_prep, self._current.io_list

    def Clear(self) -> None:
        if self._current is not None:
            self._current = None
            gc.collect()
