"""
Diagnostic: does bucketing the in-play run value (cross-entropy over BUCKET_INPLAY_VALUE) give a better
*mean* prediction than regressing the value directly with an L2 loss?

Two independent networks with identical architecture (same PitchModelArgs) train on the same batches,
one after the other within each epoch:
    CE network   : softmax over the run value buckets, trained with cross-entropy (what PitchModel does)
    L2 network   : single output, trained with MSE against RunValueInPlay

Each epoch the L2 error of three mean predictions is recorded on every dataset:
    "L2 net"     : the regression output
    "CE mean"    : sum(bucket probability * DataPrep.ip_bucket_value), evaluated only (never backpropagated)
    "Constant"   : the training set mean run value, as a floor

This is throwaway test code kept in one file on purpose. Nothing in PitchModel/Stuff is modified; the
continuous run value is not in PitchDataset, so it is looked up from the DB by (GameId, PitchId).
"""
import math
import os
from dataclasses import dataclass, field

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.optim.lr_scheduler import CosineAnnealingLR
from tqdm import tqdm

from PitchModel.Constants import device, tracking_db, BUCKET_INPLAY_VALUE, PITCH_RESULT_INPLAY
from PitchModel.Stuff.DataPrep.DataPrep import DataPrep
from PitchModel.Stuff.DataPrep.PitchDataset import PitchDataset, PitchDatasets
from PitchModel.Stuff.Model.Initialization import InitializeNetwork, GetActivationGain, OUTPUT_WEIGHT_SCALE
from PitchModel.Stuff.Model.ModelOutputType import ModelVariantType, ModelOutputType
from PitchModel.Stuff.Model.ModelTrain import GraphLoss, LogResults
from PitchModel.Stuff.Model.PitchModel import PitchModelArgs
from PitchModel.Stuff.Model.ResnetBlock import ResnetBlock

GRAD_CLIP_NORM = 0.05   # Same as ModelTrain.TrainTest

##############################################################################################
# Model

def _BuildLayers(input_size : int, output_size : int, args : PitchModelArgs) -> nn.ModuleList:
    """Same stack as PitchModel: [input Linear, ResnetBlock x N, output Linear]"""
    return nn.ModuleList(
        [nn.Linear(input_size, args.block_size)] +
        [ResnetBlock(dim=args.block_size, dropout=args.dropout, activation_function=args.activation_function)
         for _ in range(args.num_blocks)] +
        [nn.Linear(args.block_size, output_size)]
    )

def _InitializeRegressionNetwork(layers : nn.ModuleList, args : PitchModelArgs, target_mean : float, target_std : float) -> None:
    """InitializeNetwork with the output bias at the target mean and the output weights scaled to the target, not logits"""
    input_linear, *blocks, output_linear = layers
    nn.init.normal_(input_linear.weight, std=1.0 / math.sqrt(input_linear.in_features))
    nn.init.zeros_(input_linear.bias)
    
    activation_gain = GetActivationGain(args.activation_function)
    branch_scale = 1.0 / math.sqrt(max(len(blocks), 1))
    for block in blocks:
        block.ResetParameters(activation_gain, branch_scale)
    
    nn.init.normal_(output_linear.weight, std=OUTPUT_WEIGHT_SCALE * target_std / math.sqrt(output_linear.in_features))
    nn.init.constant_(output_linear.bias, target_mean)

class _SubNetwork(nn.Module):
    def __init__(self, layers : nn.ModuleList, args : PitchModelArgs):
        super().__init__()
        self.layers = layers
        self.optimizer = torch.optim.AdamW(params=self.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    
    def forward(self, data : torch.Tensor) -> torch.Tensor:
        for layer in self.layers:
            data = layer(data)
        return data

class InPlayDiagnosticModel(nn.Module):
    """
    Two non-interacting networks. args.model_output_type must be InPlay; args.model_variant_type picks the
    stuff/combined inputs for both. target_mean/target_std (see GetInPlayTargetStats) set where the L2 network
    starts: predicting the training mean, which is the constant floor on the graph.
    """
    def __init__(self, args : PitchModelArgs, data_prep : DataPrep, target_mean : float = 0.0, target_std : float = 1.0):
        super().__init__()
        if args.model_output_type != ModelOutputType.InPlay:
            raise ValueError(f"InPlayDiagnosticModel is only for ModelOutputType.InPlay, got {args.model_output_type.name}")
        
        self.model_variant_type = args.model_variant_type
        self.model_output_type = args.model_output_type
        
        match args.model_variant_type:
            case ModelVariantType.Stuff:
                input_size = data_prep.GetStuffInputSize()
            case ModelVariantType.Combined:
                input_size = data_prep.GetCombinedInputSize()
        
        num_buckets = BUCKET_INPLAY_VALUE.size(0) + 1
        ce_layers = _BuildLayers(input_size, num_buckets, args)
        l2_layers = _BuildLayers(input_size, 1, args)
        if args.custom_init:
            InitializeNetwork(ce_layers, args.activation_function, ModelOutputType.InPlay)
            _InitializeRegressionNetwork(l2_layers, args, target_mean, target_std)
        
        self.ce_network = _SubNetwork(ce_layers, args)
        self.l2_network = _SubNetwork(l2_layers, args)
        
        # Bucket averages used to turn CE probabilities into a mean, same as Eval_Pitches
        self.register_buffer("bucket_values", data_prep.ip_bucket_value.to(torch.float32))
    
    def SelectInput(self, data_stuff : torch.Tensor, data_combined : torch.Tensor) -> torch.Tensor:
        match self.model_variant_type:
            case ModelVariantType.Stuff:
                return data_stuff
            case ModelVariantType.Combined:
                return data_combined
    
    def CEMean(self, ce_logits : torch.Tensor) -> torch.Tensor:
        return (F.softmax(ce_logits, dim=-1) * self.bucket_values).sum(dim=-1)

##############################################################################################
# Continuous targets (RunValueInPlay is not carried in PitchDataset)

def _LoadRunValues() -> dict[tuple[int, int], float]:
    rows = tracking_db.cursor().execute(
        "SELECT GameId, PitchId, RunValueInPlay FROM PitchData WHERE Result=?", (PITCH_RESULT_INPLAY,)).fetchall()
    return {(game_id, pitch_id): value for game_id, pitch_id, value in rows}

def _RunValueTensor(dataset : PitchDataset, run_values : dict[tuple[int, int], float]) -> torch.Tensor:
    """RunValueInPlay for each row of the dataset (0 where not in play), on the dataset's device"""
    game_ids = dataset.mapping_game_ids.tolist()
    pitch_nums = dataset.mapping_pitch_nums.tolist()
    inplay = (dataset.mask_inplay > 0).tolist()
    values = [run_values[(g, p)] if is_inplay else 0.0 for g, p, is_inplay in zip(game_ids, pitch_nums, inplay)]
    return torch.tensor(values, dtype=torch.float32, device=dataset.mask_inplay.device)

##############################################################################################
# Train / evaluate

@dataclass
class _EpochLosses:
    ce : float
    l2_net : float
    l2_ce_mean : float

@dataclass
class InPlayDiagnosticResult:
    epochs : list[int] = field(default_factory=list)
    train : list[_EpochLosses] = field(default_factory=list)
    test : list[_EpochLosses] = field(default_factory=list)
    val_seen : list[_EpochLosses] | None = None
    val_unseen : list[_EpochLosses] | None = None
    constant_l2 : dict[str, float] = field(default_factory=dict)   # dataset name -> L2 of predicting the training mean

def _InPlayIndices(dataset : PitchDataset, indices : torch.Tensor) -> torch.Tensor:
    keep = (dataset.mask_inplay[indices] > 0).to(indices.device)
    return indices[keep]

def _RunEpoch(
        network : InPlayDiagnosticModel,
        dataset : PitchDataset,
        run_values : torch.Tensor,
        batch_size : int,
        is_train : bool) -> _EpochLosses:
    
    total = len(dataset)
    indices = torch.randperm(total, device='cpu') if is_train else torch.arange(total, device='cpu')
    
    sums = torch.zeros(3, dtype=torch.float64)
    count = 0
    for i in range(0, total, batch_size):
        batch_idx = _InPlayIndices(dataset, indices[i:i + batch_size])
        if batch_idx.numel() == 0:
            continue
        input_data = network.SelectInput(dataset.data_stuff[batch_idx], dataset.data_combined[batch_idx]).to(device)
        bucket_target = dataset.output_inplay[batch_idx].to(device)
        value_target = run_values[batch_idx].to(device)
        
        # The two networks never share a loss, only the batch
        for sub_network, loss_fn in (
                (network.ce_network, lambda out: F.cross_entropy(out, bucket_target)),
                (network.l2_network, lambda out: F.mse_loss(out.squeeze(-1), value_target))):
            if is_train:
                sub_network.train()
                sub_network.optimizer.zero_grad()
                loss = loss_fn(sub_network(input_data))
                loss.backward()
                torch.nn.utils.clip_grad_norm_(sub_network.parameters(), max_norm=GRAD_CLIP_NORM)
                sub_network.optimizer.step()
            else:
                sub_network.eval()
        
        # Evaluate everything with the post-step weights so the three L2 values are comparable
        network.eval()
        with torch.no_grad():
            ce_logits = network.ce_network(input_data)
            l2_pred = network.l2_network(input_data).squeeze(-1)
            n = batch_idx.numel()
            sums[0] += F.cross_entropy(ce_logits, bucket_target).item() * n
            sums[1] += F.mse_loss(l2_pred, value_target).item() * n
            sums[2] += F.mse_loss(network.CEMean(ce_logits), value_target).item() * n
            count += n
    
    if count == 0:
        raise RuntimeError("Dataset has no in-play pitches")
    sums /= count
    return _EpochLosses(ce=sums[0].item(), l2_net=sums[1].item(), l2_ce_mean=sums[2].item())

def GetInPlayTargetStats(dataset : PitchDataset, run_values : dict[tuple[int, int], float] | None = None) -> tuple[float, float]:
    """(mean, std) of RunValueInPlay over the in-play pitches in a dataset, for InPlayDiagnosticModel's init"""
    values = _RunValueTensor(dataset, run_values if run_values is not None else _LoadRunValues())
    inplay_values = values[dataset.mask_inplay > 0]
    return inplay_values.mean().item(), inplay_values.std().item()

def TrainAndGraphInPlayDiagnostic(
        network : InPlayDiagnosticModel,
        datasets : PitchDatasets,
        batch_size : int = 30000,
        num_epochs : int = 101,
        logging_interval : int = 50,
        
        should_output : bool = True,
        show_progress : bool = True,
        model_name : str = "no_name",
        save_model : bool = False,
) -> InPlayDiagnosticResult:
    """Mirrors ModelTrain.TrainAndGraph. datasets do not need SetOutputType, in-play rows are selected here."""
    
    if num_epochs <= 0:
        raise Exception("num_epochs must be positive")
    
    run_values = _LoadRunValues()
    value_tensors = {name: _RunValueTensor(ds, run_values)
                     for name, ds in (("train", datasets.train), ("test", datasets.test),
                                      ("val_seen", datasets.val_seen), ("val_unseen", datasets.val_unseen))
                     if ds is not None}
    
    result = InPlayDiagnosticResult(
        val_seen=[] if datasets.val_seen is not None else None,
        val_unseen=[] if datasets.val_unseen is not None else None)
    
    # Floor: predict the training mean everywhere
    train_values = value_tensors["train"][datasets.train.mask_inplay > 0]
    train_mean = train_values.mean()
    for name, values in value_tensors.items():
        ds = getattr(datasets, name)
        inplay_values = values[ds.mask_inplay > 0]
        result.constant_l2[name] = F.mse_loss(torch.full_like(inplay_values, train_mean.item()), inplay_values).item()
    
    schedulers = [CosineAnnealingLR(sub.optimizer, T_max=num_epochs) for sub in (network.ce_network, network.l2_network)]
    
    iterable = range(num_epochs)
    if not should_output and show_progress:
        iterable = tqdm(iterable, leave=False, desc="Training")
    for epoch in iterable:
        train_losses = _RunEpoch(network, datasets.train, value_tensors["train"], batch_size, is_train=True)
        with torch.no_grad():
            test_losses = _RunEpoch(network, datasets.test, value_tensors["test"], batch_size, is_train=False)
            if result.val_seen is not None:
                result.val_seen.append(_RunEpoch(network, datasets.val_seen, value_tensors["val_seen"], batch_size, is_train=False))
            if result.val_unseen is not None:
                result.val_unseen.append(_RunEpoch(network, datasets.val_unseen, value_tensors["val_unseen"], batch_size, is_train=False))
        
        if should_output and epoch % logging_interval == 0:
            print(f"Epoch [{epoch + 1}/{num_epochs}]  CE train/test: {train_losses.ce:.4f}/{test_losses.ce:.4f}  "
                  f"L2 net train/test: {train_losses.l2_net:.4f}/{test_losses.l2_net:.4f}  "
                  f"L2 CE-mean train/test: {train_losses.l2_ce_mean:.4f}/{test_losses.l2_ce_mean:.4f}")
        for scheduler in schedulers:
            scheduler.step()
        
        result.epochs.append(epoch)
        result.train.append(train_losses)
        result.test.append(test_losses)
        
        # Same blow-up guard as TrainAndGraph, on either head
        if epoch == 0:
            first_ce, first_l2 = test_losses.ce, test_losses.l2_net
        elif (test_losses.ce > 1.2 * first_ce or not math.isfinite(test_losses.ce)
              or test_losses.l2_net > 1.2 * first_l2 or not math.isfinite(test_losses.l2_net)):
            print(f"Stopping early at epoch {epoch + 1}: test loss blew up")
            break
    
    if save_model:
        model_path = f"{model_name}_{network.model_variant_type.name}_InPlayDiagnostic.pt"
        model_dir = os.path.dirname(model_path)
        if model_dir != "":
            os.makedirs(model_dir, exist_ok=True)
        torch.save(network.state_dict(), model_path)
    
    if should_output:
        last = result.test[-1]
        print(f"End result: test L2 net={last.l2_net:.5f}, L2 CE-mean={last.l2_ce_mean:.5f}, "
              f"constant={result.constant_l2['test']:.5f}, CE={last.ce:.4f}")
        GraphL2Comparison(result, title=f"{network.model_variant_type.name}_InPlay L2 comparison", start=1)
        GraphLoss(result.epochs, [e.ce for e in result.train], [e.ce for e in result.test],
                  [e.ce for e in result.val_seen] if result.val_seen else None,
                  [e.ce for e in result.val_unseen] if result.val_unseen else None,
                  loss_name="Cross Entropy", title=f"{network.model_variant_type.name}_InPlay CE network", start=1)
    
    return result

##############################################################################################
# Graph

def GraphL2Comparison(result : InPlayDiagnosticResult, title : str = "", start : int = 0) -> None:
    """
    One axis with every L2 series. Colour = prediction method (L2 net vs CE mean), line style = dataset.
    Constant-mean floors are dotted horizontal lines.
    """
    epochs = result.epochs[start:]
    methods = (("L2 net", "l2_net", "tab:blue"), ("CE mean", "l2_ce_mean", "tab:red"))
    splits = (("train", result.train, "--"), ("test", result.test, "-"),
              ("val_seen", result.val_seen, "-."), ("val_unseen", result.val_unseen, ":"))
    
    plt.figure(figsize=(10, 6))
    for method_name, attr, color in methods:
        for split_name, history, style in splits:
            if history is None:
                continue
            values = [getattr(e, attr) for e in history][start:]
            plt.plot(epochs[:len(values)], values, style, color=color, label=f"{method_name} ({split_name})")
    
    for split_name, color in (("test", "black"), ("val_unseen", "gray")):
        if split_name in result.constant_l2:
            plt.axhline(result.constant_l2[split_name], color=color, linestyle=":", linewidth=1,
                        label=f"Constant mean ({split_name})")
    
    plt.title(title)
    plt.legend(loc="upper right", fontsize=8)
    plt.xlabel("#Epochs")
    plt.ylabel("L2 (MSE of predicted run value)")
    plt.gca().yaxis.set_major_formatter(mticker.ScalarFormatter())
    plt.gca().yaxis.get_major_formatter().set_scientific(False)
    plt.gca().yaxis.get_major_formatter().set_useOffset(False)
    plt.show()
    plt.clf()
