import torch
import torch.nn as nn
import torch.nn.init as init
import torch.nn.functional as F
import json
from itertools import chain
from Model.Utilities import GetPropertyValue
import math

from Model.Pro.DataPrep.Data_Prep import Data_Prep
from Model.Pro.DataPrep.Output_StatAggregation import NUM_HITTER_STATS, NUM_HITTER_BUCKETS_PER_STAT, NUM_PITCHER_STATS, NUM_PITCHER_BUCKETS_PER_STAT
from Model.Constants import *

_FILE_VERSION = "1.0"

# Keeps activation variance constant across hidden layers
_NONLIN_GAIN = {
    F.relu:       init.calculate_gain('relu'),
    F.leaky_relu: init.calculate_gain('leaky_relu', 0.01),
    F.tanh:       init.calculate_gain('tanh'),
    F.silu:       1.68,
    F.gelu:       1.53,
}

class LayerArch(nn.Module):
    def __init__(self, layer_size: int, num_layers: int, nonlin=F.leaky_relu):
        super().__init__()
        self.layer_size = layer_size
        self.num_layers = num_layers
        self.nonlin = nonlin
        self.layers = None

    def Build(self, hidden_size: int, output_size: int) -> 'LayerArch':
        # Returns a new instance, the DEFAULT_*_ARCH objects are shared by every model so they must not hold layers
        layers = [nn.Linear(hidden_size, self.layer_size)]
        for _ in range(self.num_layers - 2):
            layers.append(nn.Linear(self.layer_size, self.layer_size))
        layers.append(nn.Linear(self.layer_size, output_size))
        built = LayerArch(self.layer_size, self.num_layers, self.nonlin)
        built.layers = nn.ModuleList(layers)
        return built

    def InitWeights(self, *, output_gain: float = 1.0, class_probs : list[float] | None = None):
        # Hidden layers: He-style normal, fan_in, scaled for this arch's nonlinearity
        gain = _NONLIN_GAIN[self.nonlin]
        for layer in self.layers[:-1]:
            init.normal_(layer.weight, mean=0.0, std=gain / math.sqrt(layer.in_features))
            init.zeros_(layer.bias)
            
        # Output layer
        if class_probs is not None:
            init.zeros_(self.layers[-1].weight)
        else:
            init.xavier_uniform_(self.layers[-1].weight, gain=output_gain)
        
        # Bias based on class probs, or equal if regression
        if class_probs is not None:
            probs = torch.as_tensor(class_probs, dtype=self.layers[-1].bias.dtype,
                                    device=self.layers[-1].bias.device)
            self.layers[-1].bias.data.copy_(probs.log())
        else:
            init.zeros_(self.layers[-1].bias)
        return self

    def ToDict(self):
        nonlin_dict = {
            F.leaky_relu : 'leaky_relu',
            F.relu : 'relu',
            F.tanh : "tanh",
            F.silu : "silu",
            F.gelu : "gilu",
        }
        return {
            "layer_size" : self.layer_size,
            "num_layers" : self.num_layers,
            "nonlin" : nonlin_dict[self.nonlin],
        }
        
    @classmethod
    def LoadFromDict(cls, args_dict : dict):
        nonlin_dict = {
            'leaky_relu' : F.leaky_relu,
            'relu' : F.relu,
            "tanh" : F.tanh,
            "silu" : F.silu,
            "gilu" : F.gelu
        }
        return cls(
            args_dict["layer_size"], 
            args_dict["num_layers"],
            nonlin_dict[args_dict["nonlin"]]
        )

    def forward(self, x):
        for i, layer in enumerate(self.layers):
            x = layer(x)
            if i < len(self.layers) - 1:
                x = self.nonlin(x)
        return x


DEFAULT_DATA_ARCH = LayerArch(layer_size=35, num_layers=2, nonlin=F.leaky_relu)
DEFAULT_WAR_ARCH = LayerArch(layer_size=64, num_layers=2, nonlin=F.leaky_relu)#LayerArch(layer_size=87, num_layers=2, nonlin=F.relu)
DEFAULT_INIT_STATE_ARCH = LayerArch(layer_size=65, num_layers=3, nonlin=F.relu)

DEFAULT_STATS_ARCH = LayerArch(layer_size=118, num_layers=5, nonlin=F.silu)
DEFAULT_PT_ARCH = LayerArch(layer_size=87, num_layers=3, nonlin=F.silu)
DEFAULT_POS_ARCH = LayerArch(layer_size=123, num_layers=7, nonlin=F.silu)
DEFAULT_LVL_ARCH = LayerArch(layer_size=112, num_layers=3, nonlin=F.gelu)
DEFAULT_PA_ARCH = LayerArch(layer_size=94, num_layers=2, nonlin=F.gelu)
DEFAULT_MLBWAR_ARCH = LayerArch(layer_size=64, num_layers=2, nonlin=F.leaky_relu)

DEFAULT_DATA_ARCH_P = LayerArch(layer_size=113, num_layers=2, nonlin=F.silu)
DEFAULT_WAR_ARCH_P = LayerArch(layer_size=52, num_layers=3, nonlin=F.tanh)
DEFAULT_INIT_STATE_ARCH_P = LayerArch(layer_size=128, num_layers=3, nonlin=F.leaky_relu)

DEFAULT_STATS_ARCH_P = LayerArch(layer_size=94, num_layers=2, nonlin=F.tanh)
DEFAULT_PT_ARCH_P = LayerArch(layer_size=126, num_layers=7, nonlin=F.relu)
DEFAULT_POS_ARCH_P = LayerArch(layer_size=78, num_layers=7, nonlin=F.relu)
DEFAULT_LVL_ARCH_P = LayerArch(layer_size=106, num_layers=3, nonlin=F.relu)
DEFAULT_PA_ARCH_P = LayerArch(layer_size=93, num_layers=5, nonlin=F.tanh)
DEFAULT_MLBWAR_ARCH_P = LayerArch(layer_size=64, num_layers=3, nonlin=F.silu)

DEFAULT_PRO_HIDDEN_SIZE = 139#100
DEFAULT_PRO_NUM_LAYERS = 2

DEFAULT_PRO_HIDDEN_SIZE_P = 39
DEFAULT_PRO_NUM_LAYERS_P = 2

DEFAULT_DROPOUT = 0.19#0.045
DEFAULT_DROPOUT_P = 0.252

DEFAULT_INIT_STATE_SIZE = 24
DEFAULT_INIT_STATE_SIZE_P = 24



DEFAULT_INPUT_NOISE = 0
DEFAULT_INPUT_NOISE_P = 0

LOSS_IDX_WAR = 0
LOSS_IDX_LEVEL = 1
LOSS_IDX_PA = 2
LOSS_IDX_STATS = 3
LOSS_IDX_POS = 4
LOSS_IDX_PT = 5
LOSS_IDX_MLBWAR = 6

VAR_IDX_SHARED = 0
VAR_IDX_DATAINIT = LOSS_IDX_MLBWAR + 2
VAR_IDX_PLAYERINIT = VAR_IDX_DATAINIT + 1

DEFAULT_HITTER_GRAD_SCALES = [1, 2.7, 0.9, 0.03, 0.01, 7.9, 0.025]
DEFAULT_PITCHER_GRAD_SCALES = [1, 0.005, 0.5, 0.01, 0.07, 0.88, 0.01]

def _InitModelHeadLists(
        *,
        shared : float,
        war : float,
        level : float,
        pa : float,
        stats : float,
        pos : float,
        pt : float,
        mlbwar : float,
        init : float,
        player : float) -> list[float]:
    
    vals = [0] * 10
    
    vals[VAR_IDX_SHARED] = shared
    vals[VAR_IDX_DATAINIT] = init
    vals[VAR_IDX_PLAYERINIT] = player
    
    vals[LOSS_IDX_WAR + 1] = war
    vals[LOSS_IDX_LEVEL + 1] = level
    vals[LOSS_IDX_PA + 1] = pa
    vals[LOSS_IDX_STATS + 1] = stats
    vals[LOSS_IDX_POS + 1] = pos
    vals[LOSS_IDX_PT + 1] = pt
    vals[LOSS_IDX_MLBWAR + 1] = mlbwar
    
    return vals

DEFAULT_LEARNING_RATES = _InitModelHeadLists(
    shared=1.9e-3,#1.04e-3,
    war=1.2e-3,#5.8e-3,
    level=8.2e-3,
    pa=3.8e-4,
    stats=3.6e-3,
    pos=1.07e-2,
    pt=2.1e-3,
    mlbwar=4e-3,
    init=0.0055,
    player=4.4e-4,
)
DEFAULT_PRO_WEIGHT_DECAY = _InitModelHeadLists(
    shared=7.9e-2,#5.3e-2,
    war=2.4e-5,#1.5e-5,
    level=2.4e-7,
    pa=5.9e-7,
    stats=1.26e-3,
    pos=2.1e-7,
    pt=5.7e-3,
    mlbwar=0,
    init=4.8e-4,
    player=1.2e-6
)

DEFAULT_LEARNING_RATES_P = _InitModelHeadLists(
    shared=4.1e-3,
    war=1.7e-3,
    level=2.7e-2,
    pa=1.0e-3,
    stats=1.3e-2,
    pos=3.0e-2,
    pt=2.3e-3,
    mlbwar=1e-3,
    init=0.017,
    player=1e-7
)
DEFAULT_PRO_WEIGHT_DECAY_P = _InitModelHeadLists(
    shared=3.6e-3,
    war=1.4e-3,
    level=7.5e-7,
    pa=9.5e-7,
    stats=2.1e-6,
    pos=1.0e-3,
    pt=1.9e-5,
    mlbwar=0,
    init=4.1e-7,
    player=1e-7
)

DEFAULT_RNN_NONLINEARITY = 'tanh'#'relu'
DEFAULT_RNN_NONLINEARITY_P = 'relu'

NUM_MONTH_SLOTS = 13
MONTH_EMB_SIZE = 8



def GetTimestepFeature(num_timesteps : int, device : torch.device | str = 'cpu') -> torch.Tensor:
    """<num_timesteps>, 0 for the initialization step.  Capped since few players reach the highest timesteps"""
    return torch.arange(num_timesteps, dtype=DTYPE, device=device).clamp(max=TIMESTEP_CAP) / TIMESTEP_SCALE

class _ScaleBackboneGradient(torch.autograd.Function):
    @staticmethod
    def forward(ctx, backbone_features, backbone_grad_scale):
        ctx.backbone_grad_scale = backbone_grad_scale
        return backbone_features.view_as(backbone_features)
    @staticmethod
    def backward(ctx, grad_from_head):
        return grad_from_head * ctx.backbone_grad_scale, None
def ScaleBackboneGradient(backbone_features: torch.Tensor,
                            backbone_grad_scale: float) -> torch.Tensor:
    if backbone_grad_scale == 1.0:
        return backbone_features
    return _ScaleBackboneGradient.apply(backbone_features, backbone_grad_scale)

class Recurrent_Model(nn.Module):
    def __init__(self, 
                 
                input_size : int,  
                data_prep : Data_Prep, 
                is_hitter : bool, 
                save_name : str | None = None,
                
                recurrent_dropout : float | None = None,
                num_layers : int | None = None,
                hidden_size : int | None = None,
                
                rnn_nonlinearity : str | None = None,
                
                input_noise : float | None = None,
                
                data_arch : LayerArch | None = None,
                stats_arch : LayerArch | None = None,
                war_arch : LayerArch | None = None,
                pt_arch : LayerArch | None = None,
                pos_arch : LayerArch | None = None,
                lvl_arch : LayerArch | None = None,
                pa_arch : LayerArch | None = None,
                mlbwar_arch : LayerArch | None = None,
                
                weight_decay : list[float] | None = None,
                learning_rates : list[float] | None = None,
                
                init_state_size : float | None = None,
                init_state_arch : LayerArch | None = None,
                
                trunk_grad_scales : list[float] | None = None,

                # Test-only: WAR head as L2 regression instead of bucket classification, to periodically recheck that
                # classification is better. Only meant for TrainAndGraph(war_regression_networks=...), can't be loaded
                war_regression : bool = False,
                ):
        super().__init__()

        # Insert default hyperparameters
        recurrent_dropout = GetPropertyValue(recurrent_dropout, is_hitter, DEFAULT_DROPOUT, DEFAULT_DROPOUT_P)
        num_layers = GetPropertyValue(num_layers, is_hitter, DEFAULT_PRO_NUM_LAYERS, DEFAULT_PRO_NUM_LAYERS_P)
        hidden_size = GetPropertyValue(hidden_size, is_hitter, DEFAULT_PRO_HIDDEN_SIZE, DEFAULT_PRO_HIDDEN_SIZE_P)
        rnn_nonlinearity = GetPropertyValue(rnn_nonlinearity, is_hitter, DEFAULT_RNN_NONLINEARITY, DEFAULT_RNN_NONLINEARITY_P)
        input_noise = GetPropertyValue(input_noise, is_hitter, DEFAULT_INPUT_NOISE, DEFAULT_INPUT_NOISE_P)

        data_arch = GetPropertyValue(data_arch, is_hitter, DEFAULT_DATA_ARCH, DEFAULT_DATA_ARCH_P)
        stats_arch = GetPropertyValue(stats_arch, is_hitter, DEFAULT_STATS_ARCH, DEFAULT_STATS_ARCH_P)
        war_arch = GetPropertyValue(war_arch, is_hitter, DEFAULT_WAR_ARCH, DEFAULT_WAR_ARCH_P)
        pt_arch = GetPropertyValue(pt_arch, is_hitter, DEFAULT_PT_ARCH, DEFAULT_PT_ARCH_P)
        pos_arch = GetPropertyValue(pos_arch, is_hitter, DEFAULT_POS_ARCH, DEFAULT_POS_ARCH_P)
        lvl_arch = GetPropertyValue(lvl_arch, is_hitter, DEFAULT_LVL_ARCH, DEFAULT_LVL_ARCH_P)
        pa_arch = GetPropertyValue(pa_arch, is_hitter, DEFAULT_PA_ARCH, DEFAULT_PA_ARCH_P)
        mlbwar_arch = GetPropertyValue(mlbwar_arch, is_hitter, DEFAULT_MLBWAR_ARCH, DEFAULT_MLBWAR_ARCH_P)

        weight_decay = GetPropertyValue(weight_decay, is_hitter, DEFAULT_PRO_WEIGHT_DECAY, DEFAULT_PRO_WEIGHT_DECAY_P)
        learning_rates = GetPropertyValue(learning_rates, is_hitter, DEFAULT_LEARNING_RATES, DEFAULT_LEARNING_RATES_P)

        init_state_size = GetPropertyValue(init_state_size, is_hitter, DEFAULT_INIT_STATE_SIZE, DEFAULT_INIT_STATE_SIZE_P)
        init_state_arch = GetPropertyValue(init_state_arch, is_hitter, DEFAULT_INIT_STATE_ARCH, DEFAULT_INIT_STATE_ARCH_P)
        
        self.trunk_grad_scales = GetPropertyValue(trunk_grad_scales, is_hitter, DEFAULT_HITTER_GRAD_SCALES, DEFAULT_PITCHER_GRAD_SCALES)
        
        if save_name is not None:
            with open(save_name, "w") as f:
                config = {
                    "version": _FILE_VERSION,
                    
                    "input_size": input_size,
                    "is_hitter": is_hitter,
                    
                    # RNN parameters
                    "recurrent_dropout": recurrent_dropout,
                    "num_layers": num_layers,
                    "hidden_size": hidden_size,
                    "rnn_nonlinearity": rnn_nonlinearity,
                    "input_noise": input_noise,
                    
                    # Initial Hidden State Calculation
                    "init_state_size" : init_state_size,
                    "init_state_arch" : init_state_arch.ToDict(),
                    
                    # LayerArch definitions
                    "data_arch" : data_arch.ToDict(),
                    "stats_arch": stats_arch.ToDict(),
                    "war_arch": war_arch.ToDict(),
                    "pt_arch": pt_arch.ToDict(),
                    "pos_arch": pos_arch.ToDict(),
                    "lvl_arch": lvl_arch.ToDict(),
                    "pa_arch": pa_arch.ToDict(),
                    "mlbwar_arch": mlbwar_arch.ToDict(),
                    
                    # Training / other hyperparameters
                    "weight_decay": weight_decay,
                    "learning_rates": learning_rates,
                    "trunk_grad_scales": self.trunk_grad_scales,

                    # Test-only, LoadFromFile refuses these
                    "war_regression": war_regression,
                }
                json.dump(config, f, indent=2)
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.input_noise = input_noise
        self.init_state_size = init_state_size
        
        # Converting Initial State to RNN initial hidden state
        self.init_hidden = init_state_arch.Build(init_state_size + data_prep.prep_map.bio_size, hidden_size * num_layers)
        
        output_map = data_prep.output_map
        stats_size = output_map.hitter_stats_size if is_hitter else output_map.pitcher_stats_size
        
        self.recurrent = nn.RNN(input_size=input_size, hidden_size=hidden_size, num_layers=num_layers, batch_first=False, dropout=recurrent_dropout, nonlinearity=rnn_nonlinearity)
        
        
        # Taking RNN output and making predictions
        num_war_classes = len(output_map.buckets_hitter_war)
        self.data_init = data_arch.Build(input_size, input_size)
        war_input_size = hidden_size + data_prep.prep_map.bio_size + 1 # Bio and Timestep fed at every step
        
        self.war_regression = war_regression
        self.war = war_arch.Build(war_input_size, 1 if war_regression else num_war_classes)

        # Used to convert L2 regression output back to WAR
        war_prefix = "__hit" if is_hitter else "__pit"
        self.war_mean = getattr(data_prep, war_prefix + "_prospect_value_means").item()
        self.war_std = getattr(data_prep, war_prefix + "_prospect_value_devs").item()
        self.level = lvl_arch.Build(hidden_size, len(HITTER_LEVEL_BUCKETS))
        self.pa = pa_arch.Build(hidden_size, len(HITTER_PA_BUCKETS))
        self.yearStats = stats_arch.Build(hidden_size, NUM_LEVELS * stats_size)
        self.pos = pos_arch.Build(hidden_size, NUM_LEVELS * (output_map.hitter_positions_size if is_hitter else output_map.pitcher_positions_size))
        self.pt = pt_arch.Build(hidden_size + NUM_LEVELS, NUM_LEVELS * output_map.hitter_pt_size if is_hitter else NUM_LEVELS * output_map.pitcher_pt_size)
        
        # MLB WAR/PA class logits, one block of bucket-sum size per prediction offset
        self.month_emb = nn.Embedding(NUM_MONTH_SLOTS, MONTH_EMB_SIZE)
        mlbwar_classes_sum = MLB_WAR_HEAD_SUM_HITTER if is_hitter else MLB_WAR_HEAD_SUM_PITCHER
        self.mlbwar = mlbwar_arch.Build(hidden_size + MONTH_EMB_SIZE, NUM_MLB_YEAR_OFFSETS * mlbwar_classes_sum)
        
        self.yearStats_output_transform = nn.Softplus(threshold=0.25)
        self.register_buffer('pt_offset', data_prep.Get_HitPt_Offset() if is_hitter else data_prep.Get_PitPt_Offset())
        
        # Range of stats to restrict quantile predictions
        self.war_min = data_prep.minHitWar if is_hitter else data_prep.minPitWar
        self.war_max = data_prep.maxHitWar if is_hitter else data_prep.maxPitWar
        
        # Initialize hidden state for players HS and international players
        self.init_hidden_hs = nn.Parameter(torch.zeros(init_state_size))
        self.init_hidden_intl = nn.Parameter(torch.zeros(init_state_size))
        
        self.softplus = nn.Softplus()
        
        self.pa_offset1, self.pa_offset2, self.pa_offset3 = data_prep.Get_Pa_Offsets()
        self.register_buffer('ip_offsets', data_prep.Get_Ip_Offsets())
        self.is_hitter = is_hitter
        
        # Initialize weights
        self.data_init.InitWeights()
        self.init_hidden.InitWeights()
        if war_regression:
            self.war.InitWeights()
        else:
            self.war.InitWeights(class_probs=[0.919, 0.028, 0.021, 0.013, 0.013, 0.003, 0.002] if is_hitter else \
                                             [0.899, 0.051, 0.031, 0.012, 0.006, 0.001, 0.001])
        self.level.InitWeights(class_probs=[0.162, 0.176, 0.140, 0.143, 0.105, 0.047, 0.093, 0.134] if is_hitter else \
                                           [0.194, 0.165, 0.123, 0.147, 0.103, 0.048, 0.103, 0.117])
        self.pa.InitWeights(class_probs=[0.890, 0.026, 0.009, 0.017, 0.013, 0.016, 0.029] if is_hitter else \
                                        [0.0863, 0.015, 0.030, 0.046, 0.025, 0.021, 0.001])
        self.yearStats.InitWeights()
        self.pos.InitWeights()
        hitter_war_probs = [0.035, 0.904, 0.026, 0.013, 0.009, 0.006, 0.006, 0.003, \
                            0.902, 0.012, 0.015, 0.015, 0.023, 0.020, 0.014] * NUM_MLB_YEAR_OFFSETS
        pitcher_war_probs = [0.0963, 0.008, 0.007, 0.005, 0.006, 0.020, 0.004, \
                             0.009, 0.963, 0.013, 0.006, 0.004, 0.002, 0.002, 0.001, \
                             0.930, 0.006, 0.020, 0.014, 0.011, 0.012, 0.008,  \
                             0.029, 0.930, 0.020, 0.008, 0.006, 0.004, 0.002, 0.002] * NUM_MLB_YEAR_OFFSETS
        self.mlbwar.InitWeights(class_probs=hitter_war_probs if is_hitter else pitcher_war_probs)
        self.pt.InitWeights(output_gain=init.calculate_gain('tanh'))
        init.constant_(self.pt.layers[-1].bias, -self.pt_offset.mean() * 0.75)
    
        # Create parameter groups for differentiating learning rates
        self.optimizer = torch.optim.AdamW([{'params': self.recurrent.parameters(), 'lr': learning_rates[VAR_IDX_SHARED], 'weight_decay': weight_decay[VAR_IDX_SHARED]},
                                            {'params': self.war.parameters(), 'lr': learning_rates[LOSS_IDX_WAR + 1], 'weight_decay': weight_decay[LOSS_IDX_WAR + 1]},
                                            {'params': self.level.parameters(), 'lr': learning_rates[LOSS_IDX_LEVEL + 1], 'weight_decay': weight_decay[LOSS_IDX_LEVEL + 1]},
                                            {'params': self.pa.parameters(), 'lr': learning_rates[LOSS_IDX_PA + 1], 'weight_decay': weight_decay[LOSS_IDX_PA + 1]},
                                            {'params': self.yearStats.parameters(), 'lr': learning_rates[LOSS_IDX_STATS + 1], 'weight_decay': weight_decay[LOSS_IDX_STATS + 1]},
                                            {'params': self.pos.parameters(), 'lr': learning_rates[LOSS_IDX_POS + 1], 'weight_decay': weight_decay[LOSS_IDX_POS + 1]},
                                            {'params': self.pt.parameters(), 'lr': learning_rates[LOSS_IDX_PT + 1], 'weight_decay': weight_decay[LOSS_IDX_PT + 1]},
                                            {'params': list(self.mlbwar.parameters()) + list(self.month_emb.parameters()), 'lr': learning_rates[LOSS_IDX_MLBWAR + 1], 'weight_decay': weight_decay[LOSS_IDX_MLBWAR + 1]},
                                            {'params': self.data_init.parameters(), 'lr': learning_rates[VAR_IDX_DATAINIT], 'weight_decay': weight_decay[VAR_IDX_DATAINIT]},
                                            {'params': chain([self.init_hidden_hs, self.init_hidden_intl], self.init_hidden.parameters()), 'lr': learning_rates[VAR_IDX_PLAYERINIT], 'weight_decay': weight_decay[VAR_IDX_PLAYERINIT]}])

        self.AssertAllParameterGroupsAssigned()

        
    def AssertAllParameterGroupsAssigned(self) -> None:
        # Get Parameters in optimizer
        optimized_ids = {
            id(p)
            for group in self.optimizer.param_groups
            for p in group["params"]
        }
        
        # Get parameters not in optimizer
        missing = [
            name
            for name, p in self.named_parameters()
            if id(p) not in optimized_ids and p.requires_grad
        ]
        if missing:
            raise RuntimeError(
                "Parameters not assigned to any optimizer group:\n"
                + "\n  ".join(missing)
            )
        
    def to(self, *args, **kwargs):
        return super().to(*args, **kwargs)
    
    def GetInitStateSize(self) -> int:
        return self.init_state_size

    def WarRegressionToWar(self, output_war : torch.Tensor) -> torch.Tensor:
        """L2 regression output <N, T, 1> -> WAR <N, T>, floored at 0 to match the regression target"""
        return (output_war.squeeze(-1) * self.war_std + self.war_mean).clamp(min=0)

    def WarRegressionTarget(self, war_values : torch.Tensor) -> torch.Tensor:
        """Normalized WAR <N, 1> -> normalized WAR floored at 0 <N>.  Matches classification, where bucket 0 is valued at 0"""
        war = (war_values.squeeze(-1) * self.war_std + self.war_mean).clamp(min=0)
        return (war - self.war_mean) / self.war_std
    
    def forward(self, x, lengths, pt_levelYearGames, i0, player_demo, player_bios, months):
        # Get entries for valid length
        lengths = lengths.to(torch.device("cpu")).long()
        
        # Need to get the correct initial state based on player type
        hs_mask = player_demo == 2
        num_hs = hs_mask.sum()
        if num_hs > 0:
            i0[hs_mask, :] = (
                self.init_hidden_hs
                .expand(num_hs, -1)
            )
            
        intl_mask = player_demo == 3
        num_intl = intl_mask.sum()
        if num_intl > 0:
            i0[intl_mask, :] = (
                self.init_hidden_intl
                .expand(num_intl, -1)
            )
        
        i0 = torch.cat((i0, player_bios), dim=-1)
        
        # Transform initial state to hidden state for RNN
        h0 = self.init_hidden(i0)
        h0 = h0.reshape(h0.shape[0], self.num_layers, self.hidden_size)
        h0 = h0.transpose(0, 1)
        
        # Allow data to be transformed before entering RNN
        x = self.data_init(x)
        packedInput = nn.utils.rnn.pack_padded_sequence(x, lengths, batch_first=True, enforce_sorted=False)
        
        # Generate Player State
        packedOutput, _ = self.recurrent(packedInput, h0)
        output, _ = nn.utils.rnn.pad_packed_sequence(packedOutput, batch_first=True)
            
        # Output heads
        war_input = ScaleBackboneGradient(output, self.trunk_grad_scales[LOSS_IDX_WAR])
        # Without these the RNN has to remember the bio and count timesteps for the WAR head to use them
        batch_size, num_timesteps, _ = output.shape
        
        # Attach bio, timestep for war loss to help fix calibration
        bios = player_bios.unsqueeze(1).expand(-1, num_timesteps, -1)
        war_input = torch.cat((war_input, bios), dim=-1)
        timesteps = GetTimestepFeature(num_timesteps, output.device).view(1, -1, 1).expand(batch_size, -1, -1)
        war_input = torch.cat((war_input, timesteps), dim=-1)
        
        output_war          = self.war(war_input)
        output_level        = self.level(ScaleBackboneGradient(output, self.trunk_grad_scales[LOSS_IDX_LEVEL]))
        output_pa           = self.pa(ScaleBackboneGradient(output, self.trunk_grad_scales[LOSS_IDX_PA]))
        output_yearStats    = self.yearStats(ScaleBackboneGradient(output, self.trunk_grad_scales[LOSS_IDX_STATS]))
        output_yearPositions= self.pos(ScaleBackboneGradient(output, self.trunk_grad_scales[LOSS_IDX_POS]))
        
        month_emb = self.month_emb(months[:, :output.size(1)])
        output_mlbWar = self.mlbwar(torch.cat((
            ScaleBackboneGradient(output, self.trunk_grad_scales[LOSS_IDX_MLBWAR]),
            month_emb), dim=-1))
        
        # Generate PT Predictions
        pt_shared = ScaleBackboneGradient(output, self.trunk_grad_scales[LOSS_IDX_PT])
        pt_levelYearGames = pt_levelYearGames[:, :output.size(1), :]
        output_pt = torch.cat((pt_shared, pt_levelYearGames), dim=-1)
        for layer in self.pt.layers[:-1]:
            output_pt = F.tanh(layer(output_pt))
        output_pt = self.softplus(self.pt.layers[-1](output_pt)) + self.pt_offset
        
        return output_war, output_level, output_pa, output_yearStats, output_yearPositions, output_pt, output_mlbWar
    
    @classmethod
    def LoadFromFile(cls, args_file : str, data_prep : Data_Prep):
        with open(args_file) as file:
            args_dict = json.load(file)
            
            # Validate current
            file_version = "0" if not "version" in args_dict else args_dict["version"]
            if file_version != _FILE_VERSION:
                raise ValueError(f"Invalid File Version: {_FILE_VERSION} expected, {file_version} found")

            if args_dict.get("war_regression", False):
                raise ValueError("Test-Only model loaded: war_regression=True")

            return cls(
                input_size=args_dict["input_size"],
                data_prep=data_prep,
                is_hitter=args_dict["is_hitter"],
                
                # RNN parameters
                recurrent_dropout=args_dict["recurrent_dropout"],
                num_layers=args_dict["num_layers"],
                hidden_size=args_dict["hidden_size"],
                rnn_nonlinearity=args_dict["rnn_nonlinearity"],
                input_noise=args_dict["input_noise"],
                
                # Initial Hidden State Calculation
                init_state_size=args_dict["init_state_size"],
                init_state_arch=LayerArch.LoadFromDict(args_dict["init_state_arch"]),
                
                # LayerArch (reconstructed)
                data_arch=LayerArch.LoadFromDict(args_dict["data_arch"]),
                stats_arch=LayerArch.LoadFromDict(args_dict["stats_arch"]),
                war_arch=LayerArch.LoadFromDict(args_dict["war_arch"]),
                pt_arch=LayerArch.LoadFromDict(args_dict["pt_arch"]),
                pos_arch=LayerArch.LoadFromDict(args_dict["pos_arch"]),
                lvl_arch=LayerArch.LoadFromDict(args_dict["lvl_arch"]),
                pa_arch=LayerArch.LoadFromDict(args_dict["pa_arch"]),
                mlbwar_arch=LayerArch.LoadFromDict(args_dict["mlbwar_arch"]),
                
                # Training hyperparameters
                weight_decay=args_dict["weight_decay"],
                learning_rates=args_dict["learning_rates"],
                trunk_grad_scales=args_dict["trunk_grad_scales"],
        )
    
    
