namespace Db
{
	public partial class HalfInning
	{
		public required int GameId {get; set;}
		public required int Inning {get; set;}
		public required bool IsTop {get; set;}
		public required int LeagueId {get; set;}
		public required int LevelId {get; set;}
		public required int Year {get; set;}
		public required DbEnums.BaseOccupancy StartOccupancy {get; set;}
		public required int Runs {get; set;}
		public required bool IsWalkOffEligible {get; set;}
		public required DbEnums.HalfInningEnd EndType {get; set;}

		public HalfInning Clone()
		{
			return new HalfInning
			{
				GameId = this.GameId,
				Inning = this.Inning,
				IsTop = this.IsTop,
				LeagueId = this.LeagueId,
				LevelId = this.LevelId,
				Year = this.Year,
				StartOccupancy = this.StartOccupancy,
				Runs = this.Runs,
				IsWalkOffEligible = this.IsWalkOffEligible,
				EndType = this.EndType,
			};
		}
	}
}