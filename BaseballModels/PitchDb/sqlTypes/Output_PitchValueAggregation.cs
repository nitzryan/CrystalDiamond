namespace PitchDb
{
	public partial class Output_PitchValueAggregation
	{
		public required int Model {get; set;}
		public required int GameId {get; set;}
		public required int PitchId {get; set;}
		public required int ModelYear {get; set;}
		public required int Year {get; set;}
		public required int LevelId {get; set;}
		public required int MlbId {get; set;}
		public required float StuffCalledStrike {get; set;}
		public required float StuffBall {get; set;}
		public required float StuffHBP {get; set;}
		public required float StuffSwing {get; set;}
		public required float StuffWhiff {get; set;}
		public required float StuffFoul {get; set;}
		public required float StuffInPlay {get; set;}
		public required float StuffInPlayExpected {get; set;}
		public required float StuffWildPitch {get; set;}
		public required float CombinedCalledStrike {get; set;}
		public required float CombinedBall {get; set;}
		public required float CombinedHBP {get; set;}
		public required float CombinedSwing {get; set;}
		public required float CombinedWhiff {get; set;}
		public required float CombinedFoul {get; set;}
		public required float CombinedInPlay {get; set;}
		public required float CombinedInPlayExpected {get; set;}
		public required float CombinedWildPitch {get; set;}
		public required float StuffRuns {get; set;}
		public required float CombinedRuns {get; set;}
		public float? StuffBinRuns {get; set;}
		public float? LocBinRuns {get; set;}
		public float? SitBinRuns {get; set;}

		public Output_PitchValueAggregation Clone()
		{
			return new Output_PitchValueAggregation
			{
				Model = this.Model,
				GameId = this.GameId,
				PitchId = this.PitchId,
				ModelYear = this.ModelYear,
				Year = this.Year,
				LevelId = this.LevelId,
				MlbId = this.MlbId,
				StuffCalledStrike = this.StuffCalledStrike,
				StuffBall = this.StuffBall,
				StuffHBP = this.StuffHBP,
				StuffSwing = this.StuffSwing,
				StuffWhiff = this.StuffWhiff,
				StuffFoul = this.StuffFoul,
				StuffInPlay = this.StuffInPlay,
				StuffInPlayExpected = this.StuffInPlayExpected,
				StuffWildPitch = this.StuffWildPitch,
				CombinedCalledStrike = this.CombinedCalledStrike,
				CombinedBall = this.CombinedBall,
				CombinedHBP = this.CombinedHBP,
				CombinedSwing = this.CombinedSwing,
				CombinedWhiff = this.CombinedWhiff,
				CombinedFoul = this.CombinedFoul,
				CombinedInPlay = this.CombinedInPlay,
				CombinedInPlayExpected = this.CombinedInPlayExpected,
				CombinedWildPitch = this.CombinedWildPitch,
				StuffRuns = this.StuffRuns,
				CombinedRuns = this.CombinedRuns,
				StuffBinRuns = this.StuffBinRuns,
				LocBinRuns = this.LocBinRuns,
				SitBinRuns = this.SitBinRuns,
			};
		}
	}
}