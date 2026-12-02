namespace Db
{
	public partial class PitchNonStatcast
	{
		public required int GameId {get; set;}
		public required int PitchId {get; set;}
		public required int PitcherId {get; set;}
		public required int PaId {get; set;}
		public required int Inning {get; set;}
		public required bool IsTop {get; set;}
		public required int HitterId {get; set;}
		public required int LeagueId {get; set;}
		public required int LevelId {get; set;}
		public required DbEnums.PitchType PitchType {get; set;}
		public required int Year {get; set;}
		public required int Month {get; set;}
		public required int PitcherPitchNum {get; set;}
		public required int CountBalls {get; set;}
		public required int CountStrike {get; set;}
		public required int Outs {get; set;}
		public required DbEnums.BaseOccupancy BaseOccupancy {get; set;}
		public required int PostBalls {get; set;}
		public required int PostStrike {get; set;}
		public required int PostOuts {get; set;}
		public required DbEnums.BaseOccupancy PostOccupancy {get; set;}
		public required int RunsOnPitch {get; set;}
		public required int RunsRestOfInning {get; set;}
		public required DbEnums.StealBase StolenBaseResult {get; set;}
		public required DbEnums.PitchPaResult PaResult {get; set;}
		public required DbEnums.PitchResult Result {get; set;}
		public required bool HadSwing {get; set;}
		public required bool HadContact {get; set;}
		public required bool IsInPlay {get; set;}
		public required bool HitIsR {get; set;}
		public required bool PitIsR {get; set;}
		public required float RunValueHitter {get; set;}
		public required DbEnums.PitchScenario Scenario {get; set;}

		public PitchNonStatcast Clone()
		{
			return new PitchNonStatcast
			{
				GameId = this.GameId,
				PitchId = this.PitchId,
				PitcherId = this.PitcherId,
				PaId = this.PaId,
				Inning = this.Inning,
				IsTop = this.IsTop,
				HitterId = this.HitterId,
				LeagueId = this.LeagueId,
				LevelId = this.LevelId,
				PitchType = this.PitchType,
				Year = this.Year,
				Month = this.Month,
				PitcherPitchNum = this.PitcherPitchNum,
				CountBalls = this.CountBalls,
				CountStrike = this.CountStrike,
				Outs = this.Outs,
				BaseOccupancy = this.BaseOccupancy,
				PostBalls = this.PostBalls,
				PostStrike = this.PostStrike,
				PostOuts = this.PostOuts,
				PostOccupancy = this.PostOccupancy,
				RunsOnPitch = this.RunsOnPitch,
				RunsRestOfInning = this.RunsRestOfInning,
				StolenBaseResult = this.StolenBaseResult,
				PaResult = this.PaResult,
				Result = this.Result,
				HadSwing = this.HadSwing,
				HadContact = this.HadContact,
				IsInPlay = this.IsInPlay,
				HitIsR = this.HitIsR,
				PitIsR = this.PitIsR,
				RunValueHitter = this.RunValueHitter,
				Scenario = this.Scenario,
			};
		}
	}
}