namespace Db
{
	public partial class GameEvent
	{
		public required int GameId {get; set;}
		public int? PitchId {get; set;}
		public required int EventNum {get; set;}
		public required int PaId {get; set;}
		public required int PitcherId {get; set;}
		public required int HitterId {get; set;}
		public required int Inning {get; set;}
		public required bool IsTop {get; set;}
		public required int LeagueId {get; set;}
		public required int LevelId {get; set;}
		public required int Year {get; set;}
		public required DbEnums.RunValueCategory Category {get; set;}
		public required int CountBalls {get; set;}
		public required int CountStrike {get; set;}
		public required int Outs {get; set;}
		public required DbEnums.BaseOccupancy BaseOccupancy {get; set;}
		public required int PostBalls {get; set;}
		public required int PostStrike {get; set;}
		public required int PostOuts {get; set;}
		public required DbEnums.BaseOccupancy PostOccupancy {get; set;}
		public required int RunsOnEvent {get; set;}
		public required float RunValueHitter {get; set;}

		public GameEvent Clone()
		{
			return new GameEvent
			{
				GameId = this.GameId,
				PitchId = this.PitchId,
				EventNum = this.EventNum,
				PaId = this.PaId,
				PitcherId = this.PitcherId,
				HitterId = this.HitterId,
				Inning = this.Inning,
				IsTop = this.IsTop,
				LeagueId = this.LeagueId,
				LevelId = this.LevelId,
				Year = this.Year,
				Category = this.Category,
				CountBalls = this.CountBalls,
				CountStrike = this.CountStrike,
				Outs = this.Outs,
				BaseOccupancy = this.BaseOccupancy,
				PostBalls = this.PostBalls,
				PostStrike = this.PostStrike,
				PostOuts = this.PostOuts,
				PostOccupancy = this.PostOccupancy,
				RunsOnEvent = this.RunsOnEvent,
				RunValueHitter = this.RunValueHitter,
			};
		}
	}
}