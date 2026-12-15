import torch
from Model.Constants import device, TOTAL_WAR_BUCKETS
from Model.Pro.Model.Player_Model import Recurrent_Model
from Model.Combined.Model.GetWarClassCounts import *
from Model.Combined.Utilities.Types import *
from Model.Combined.Utilities.BrierScore import Brier_Score
from Model.Pro.Model.Losses import *

from Model.Utilities import profiler

ELEMENT_LIST = ["WAR", "Level", "PA", "Stats", "Position", "PlayingTime", "MLBWar"]
NUM_ELEMENTS = len(ELEMENT_LIST)

@profiler
def GetLossesPro(
  network : Recurrent_Model, 
  data : tuple, 
  targets : tuple, 
  masks : tuple, 
  i0 : torch.Tensor, 
  shouldBackprop : bool, 
  is_hitter: bool) -> ProLossResult | None:
  
  # Get Model Output
  data, length, pt_levelYearGames, player_demo, player_bios, months = data
  mask_valid = length > 0
  if mask_valid.sum() == 0:
    return None
  
  data = data[mask_valid].to(device, non_blocking=True)
  length = length[mask_valid].to(device, non_blocking=True)
  pt_levelYearGames = pt_levelYearGames[mask_valid].to(device, non_blocking=True)
  i0 = i0[mask_valid].to(device, non_blocking=True)
  player_demo = player_demo[mask_valid].to(device, non_blocking=True)
  player_bios = player_bios[mask_valid].to(device, non_blocking=True)
  months = months[mask_valid].to(device, non_blocking=True)
  
  output_war, output_level, output_pa, output_stats, output_pos, output_pt, output_mlbwar = network(data, length, pt_levelYearGames, i0, player_demo, player_bios, months)
  
  # Move targets and masks to GPU
  target_war, target_level, target_pa, target_yearStats, target_yearPos, target_pt, target_mlbwar, target_war_value = targets
  mask_labels, mask_stats, mask_year, mask_mlbwar = masks
  
  target_war = target_war[mask_valid].to(device, non_blocking=True)
  target_level = target_level[mask_valid].to(device, non_blocking=True)
  target_pa = target_pa[mask_valid].to(device, non_blocking=True)
  target_yearStats = target_yearStats[mask_valid].to(device, non_blocking=True)
  target_yearPos = target_yearPos[mask_valid].to(device, non_blocking=True)
  target_pt = target_pt[mask_valid].to(device, non_blocking=True)
  target_mlbwar = target_mlbwar[mask_valid].to(device, non_blocking=True)
  
  mask_labels = mask_labels[mask_valid].to(device, non_blocking=True)
  mask_year = mask_year[mask_valid].to(device, non_blocking=True)
  mask_stats = mask_stats[mask_valid].to(device, non_blocking=True)
  mask_mlbwar = mask_mlbwar[mask_valid].to(device, non_blocking=True)
  
  # Track per-class WAR prediction/actual counts over valid timesteps
  with torch.no_grad():
    if network.war_regression:
      # Test-only L2 model has no class probabilities and these are never plotted for it, placeholders so TestOrTrain works
      num_war_classes = len(TOTAL_WAR_BUCKETS)
      war_predicted_counts = torch.zeros(num_war_classes)
      war_actual_counts = torch.ones(num_war_classes)
      brier_per_class_sum, brier_count = torch.zeros(num_war_classes), torch.tensor(1.0)
    else:
      war_predicted_counts, war_actual_counts = GetWarClassCounts(output_war, target_war, mask_labels)
      brier_per_class_sum, brier_count = Brier_Score(torch.softmax(output_war, dim=-1), target_war, mask_labels)

  # Get losses
  if network.war_regression:
    target_war_value = network.WarRegressionTarget(target_war_value[mask_valid].to(device, non_blocking=True))
    loss_war = Regression_Loss(output_war, target_war_value, mask_labels)
  else:
    loss_war = Classification_Loss(output_war, target_war, mask_labels)
  loss_level = Classification_Loss(output_level, target_level, mask_labels)
  loss_pa = Classification_Loss(output_pa, target_pa, mask_labels)
  
  loss_yearStats = Stats_Loss(output_stats, target_yearStats, mask_stats)
  loss_yearPt = Pt_Loss(output_pt, target_pt, length)
  loss_yearPos = Position_Classification_Loss(output_pos, target_yearPos, mask_year)
  loss_mlbWar = MLB_War_Loss(output_mlbwar, target_mlbwar, mask_mlbwar, MLB_WAR_HEAD_CLASSES_HITTER if is_hitter else MLB_WAR_HEAD_CLASSES_PITCHER)
  
  losses = [loss_war, loss_level, loss_pa, loss_yearStats, loss_yearPos, loss_yearPt, loss_mlbWar]
  
  if shouldBackprop:
    torch.autograd.backward(losses)
  
  return ProLossResult(
    losses=(loss_war, loss_level, loss_pa, loss_yearStats, loss_yearPos, loss_yearPt, loss_mlbWar),
    war_counts=WarClassCounts(predicted=war_predicted_counts, actual=war_actual_counts),
    brier=BrierAccumulator(per_class_sum=brier_per_class_sum, count=brier_count),
  )