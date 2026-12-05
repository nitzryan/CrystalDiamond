namespace PitchTrackingDb
{
	public partial class PitchData
	{
		public required int GameId {get; set;}
		public required int PitchId {get; set;}
		public required int Year {get; set;}
		public required int LevelId {get; set;}
		public required int Month {get; set;}
		public required float RunValueSmoothedHitter {get; set;}
		public required float RunValueHitter {get; set;}
		public required Db.DbEnums.PitchScenario Scenario {get; set;}
		public required int PitcherId {get; set;}
		public required Db.DbEnums.PitchType PitchType {get; set;}
		public required Db.DbEnums.PitchClass PitchClass {get; set;}
		public required int CountBalls {get; set;}
		public required int CountStrike {get; set;}
		public required bool PitIsR {get; set;}
		public required bool HitIsR {get; set;}
		public required float ISO {get; set;}
		public required float WRC {get; set;}
		public required int HitterPa {get; set;}
		public required Db.DbEnums.PitchResult Result {get; set;}
		public required bool HadSwing {get; set;}
		public required bool HadContact {get; set;}
		public required bool IsInPlay {get; set;}
		public required float RunValueInPlay {get; set;}
		public required bool IsWildPitchOpportunity {get; set;}
		public required bool IsWildPitch {get; set;}
		public required float Vel {get; set;}
		public required float Extension {get; set;}
		public required float BreakInduced {get; set;}
		public required float BreakHorizontal {get; set;}
		public required float SpinRate {get; set;}
		public required float SpinAxis {get; set;}
		public required float ActiveSpin {get; set;}
		public required float Vaa {get; set;}
		public required float Haa {get; set;}
		public required float VaaAboveAverage {get; set;}
		public required float HaaAboveAverage {get; set;}
		public required float PlateX {get; set;}
		public required float PlateZ {get; set;}
		public required float ZoneTop {get; set;}
		public required float ZoneBot {get; set;}

		public PitchData Clone()
		{
			return new PitchData
			{
				GameId = this.GameId,
				PitchId = this.PitchId,
				Year = this.Year,
				LevelId = this.LevelId,
				Month = this.Month,
				RunValueSmoothedHitter = this.RunValueSmoothedHitter,
				RunValueHitter = this.RunValueHitter,
				Scenario = this.Scenario,
				PitcherId = this.PitcherId,
				PitchType = this.PitchType,
				PitchClass = this.PitchClass,
				CountBalls = this.CountBalls,
				CountStrike = this.CountStrike,
				PitIsR = this.PitIsR,
				HitIsR = this.HitIsR,
				ISO = this.ISO,
				WRC = this.WRC,
				HitterPa = this.HitterPa,
				Result = this.Result,
				HadSwing = this.HadSwing,
				HadContact = this.HadContact,
				IsInPlay = this.IsInPlay,
				RunValueInPlay = this.RunValueInPlay,
				IsWildPitchOpportunity = this.IsWildPitchOpportunity,
				IsWildPitch = this.IsWildPitch,
				Vel = this.Vel,
				Extension = this.Extension,
				BreakInduced = this.BreakInduced,
				BreakHorizontal = this.BreakHorizontal,
				SpinRate = this.SpinRate,
				SpinAxis = this.SpinAxis,
				ActiveSpin = this.ActiveSpin,
				Vaa = this.Vaa,
				Haa = this.Haa,
				VaaAboveAverage = this.VaaAboveAverage,
				HaaAboveAverage = this.HaaAboveAverage,
				PlateX = this.PlateX,
				PlateZ = this.PlateZ,
				ZoneTop = this.ZoneTop,
				ZoneBot = this.ZoneBot,
			};
		}
	}
}