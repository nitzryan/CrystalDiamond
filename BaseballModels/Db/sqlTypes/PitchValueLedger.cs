namespace Db
{
	public partial class PitchValueLedger
	{
		public required int Year {get; set;}
		public required int LevelId {get; set;}
		public required int LeagueId {get; set;}
		public required DbEnums.RunValueCategory Category {get; set;}
		public required int Occurrences {get; set;}
		public required float RunValue {get; set;}

		public PitchValueLedger Clone()
		{
			return new PitchValueLedger
			{
				Year = this.Year,
				LevelId = this.LevelId,
				LeagueId = this.LeagueId,
				Category = this.Category,
				Occurrences = this.Occurrences,
				RunValue = this.RunValue,
			};
		}
	}
}