import torch

from Model.Constants import db, TOTAL_WAR_BUCKETS

# Single place that converts WAR bucket probabilities into a WAR value.
# Bucket values are the actual average WAR of eligible players in each bucket (bucket means are not at the
# midpoint), with bucket 0 (<= 0 WAR) valued at 0.

def GetWarBucketAverages(is_hitter : bool) -> list[float]:
    war_col = "warHitter" if is_hitter else "warPitcher"
    eligible_col = "IsHitter" if is_hitter else "IsPitcher"

    base_db = db.cursor()
    war_bucket_averages = [0]
    for i in range(1, len(TOTAL_WAR_BUCKETS)):
        bucket_min = TOTAL_WAR_BUCKETS[i - 1].item()
        bucket_max = min(TOTAL_WAR_BUCKETS[i].item(), 100)
        war_bucket_averages.append(base_db.execute(f"SELECT AVG({war_col}) FROM Model_Players WHERE IsEligible=1 AND {eligible_col}=1 AND {war_col}>{bucket_min} AND {war_col}<={bucket_max}").fetchone()[0])
    return war_bucket_averages

def WarExpectedValue(
        probs : torch.Tensor,           # <..., Classes>, softmaxed
        war_bucket_averages : list[float],
          ) -> torch.Tensor:            # <...>
    expected = torch.zeros(probs.shape[:-1], dtype=probs.dtype, device=probs.device)
    for i in range(1, len(war_bucket_averages)):
        expected += probs[..., i] * war_bucket_averages[i]
    return expected
