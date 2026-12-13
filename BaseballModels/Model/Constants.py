import torch
import sqlite3
import numpy as np
from pathlib import Path

use_cuda = torch.cuda.is_available()
if (use_cuda):
  device = torch.device("cuda")
else:
  device = torch.device("cpu")
  
__BASE_DIR = Path(__file__).parent.resolve()
__DB_PATH = __BASE_DIR / '../Db/BaseballStats.db'
__EXP_DB_PATH = __BASE_DIR / '../Db/Experiment.db'
__MODEL_DB_PATH = __BASE_DIR / "../ModelDb/Model.db"
__EXP_MODEL_DB_PATH = "D:/ProspectEvaluation/ModelDb/Model.db"

db = sqlite3.connect(__DB_PATH)
model_db = sqlite3.connect(__MODEL_DB_PATH)
experimental_db = sqlite3.connect(__EXP_DB_PATH)

NUM_MODEL_VARIANTS = 12
TRAIN_TEST_RATIO = 3
assert NUM_MODEL_VARIANTS % (TRAIN_TEST_RATIO + 1) == 0

DTYPE = torch.float32
DTYPE_NUMPY = np.float32

# Timestep (months played, not calendar time) given to the WAR head if enabled
TIMESTEP_CAP = 50       # 99th percentile of timesteps where a player is still a prospect
TIMESTEP_SCALE = 10     # Gives roughly the same spread as the normalized inputs

TOTAL_WAR_BUCKETS = torch.tensor([0,1,5,10,20,30,np.inf], dtype=DTYPE)
HITTER_PEAK_WAR_BUCKETS = torch.tensor([0, 0.5, 1, 2, 3, 4, 5, 7, np.inf], dtype=DTYPE)
HITTER_LEVEL_BUCKETS = torch.tensor([1,2,3,4,5,6,7,8], dtype=DTYPE)
HITTER_PA_BUCKETS = torch.tensor([0, 100, 200, 500, 1000, 2000, np.inf], dtype=DTYPE)
OFF_RATE_BUCKETS = torch.tensor([-20, -10, -3, 3, 10, 20, np.inf], dtype=DTYPE)
DEF_RATE_BUCKETS = torch.tensor([-20, -10, -3, 3, 10, 20, np.inf], dtype=DTYPE)

PITCHER_PEAK_WAR_BUCKETS = torch.tensor([0, 0.5, 1, 2, 3, 4, 5, 7, np.inf], dtype=DTYPE)
PITCHER_LEVEL_BUCKETS = torch.tensor([1,2,3,4,5,6,7,8], dtype=DTYPE)
PITCHER_BF_BUCKETS = torch.tensor([0, 50, 200, 1000, 2000, np.inf], dtype=DTYPE)

# MLB Single YEAR WAR Buckets
MLB_WAR_ZERO_EPSILON = 1e-6

SEASON_END_MONTH = 9
SEASON_LENGTH_MONTHS = 6
MLB_WAR_ROW_COUNT = SEASON_END_MONTH + 1
MLB_WAR_AVERAGE_KEYS = [0] + list(range(4, 9))

MLB_YEAR_PA_BUCKETS_HITTER = torch.tensor([0, 30, 100, 200, 350, 600], dtype=DTYPE)
MLB_YEAR_WAR_BUCKETS_HITTER = torch.tensor([-MLB_WAR_ZERO_EPSILON, 0, 1, 2, 3, 4, 6], dtype=DTYPE)
NUM_MLB_YEAR_OFFSETS = 7

MLB_YEAR_OUTS_BUCKETS_SP = torch.tensor([0, 50, 150, 250, 400, 600], dtype=DTYPE)
MLB_YEAR_WAR_BUCKETS_SP = torch.tensor([-MLB_WAR_ZERO_EPSILON, 0, 1, 2, 3, 4, 6], dtype=DTYPE)
MLB_YEAR_OUTS_BUCKETS_RP = torch.tensor([0, 10, 50, 100, 150, 200], dtype=DTYPE)
MLB_YEAR_WAR_BUCKETS_RP = torch.tensor([-MLB_WAR_ZERO_EPSILON, 0, 0.3, 0.6, 1, 1.5, 2], dtype=DTYPE)

MLB_WAR_HEAD_CLASSES_HITTER = [len(MLB_YEAR_WAR_BUCKETS_HITTER) + 1, len(MLB_YEAR_PA_BUCKETS_HITTER) + 1]
MLB_WAR_HEAD_CLASSES_PITCHER = [len(MLB_YEAR_OUTS_BUCKETS_SP) + 1, len(MLB_YEAR_WAR_BUCKETS_SP) + 1,
                                len(MLB_YEAR_OUTS_BUCKETS_RP) + 1, len(MLB_YEAR_WAR_BUCKETS_RP) + 1]
MLB_WAR_HEAD_SUM_HITTER = sum(MLB_WAR_HEAD_CLASSES_HITTER)
MLB_WAR_HEAD_SUM_PITCHER = sum(MLB_WAR_HEAD_CLASSES_PITCHER)

# Draft buckets
_DRAFT_BUCKETS_LIST = [0, 5, 15, 50, 100, 615]
_DRAFT_MEANS_LIST = [_DRAFT_BUCKETS_LIST[i] + _DRAFT_BUCKETS_LIST[i + 1] for i in range(len(_DRAFT_BUCKETS_LIST) - 1)]
_DRAFT_MEANS_LIST = [4000] + _DRAFT_MEANS_LIST + [1000]
DRAFT_BUCKETS = torch.tensor(_DRAFT_BUCKETS_LIST + [np.inf], dtype=DTYPE)
DRAFT_MEANS = torch.tensor(_DRAFT_MEANS_LIST)

NUM_LEVELS = 8
NUM_POSITIONS = 9

DEFAULT_NUM_LAYERS_HITTER = 1
DEFAULT_HIDDEN_SIZE_HITTER = 150
DEFAULT_HITTER_BATCH_SIZE = 800
DEFAULT_HITTER_NUM_EPOCHS = 41

DEFAULT_NUM_LAYERS_PITCHER = 2
DEFAULT_HIDDEN_SIZE_PITCHER = 30
DEFAULT_PITCHER_BATCH_SIZE = 800
DEFAULT_PITCHER_NUM_EPOCHS = 41

def GetDataPrepBinaryFile(modelId : int) -> str:
  return f"Binaries/DataPrep_{modelId}.pkl"