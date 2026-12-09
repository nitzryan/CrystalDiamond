namespace Db
{
	public partial class ProspectRanking
	{
		public required Db.DbEnums.RankingSourceType RankingSource {get; set;}
		public required int Year {get; set;}
		public required int Rank {get; set;}
		public required int MlbId {get; set;}

		public ProspectRanking Clone()
		{
			return new ProspectRanking
			{
				RankingSource = this.RankingSource,
				Year = this.Year,
				Rank = this.Rank,
				MlbId = this.MlbId,
			};
		}
	}
}