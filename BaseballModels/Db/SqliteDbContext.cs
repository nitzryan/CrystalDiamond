using Microsoft.EntityFrameworkCore;

namespace Db
{
	public class SqliteDbContext : DbContext
	{
		public DbSet<League_HitterStats> League_HitterStats {get; set;}
		public DbSet<League_HitterYearStats> League_HitterYearStats {get; set;}
		public DbSet<League_PitcherStats> League_PitcherStats {get; set;}
		public DbSet<League_PitcherYearStats> League_PitcherYearStats {get; set;}
		public DbSet<Model_HitterValue> Model_HitterValue {get; set;}
		public DbSet<Model_PitcherValue> Model_PitcherValue {get; set;}
		public DbSet<Model_PlayerWar> Model_PlayerWar {get; set;}
		public DbSet<Model_LevelYearGames> Model_LevelYearGames {get; set;}
		public DbSet<Model_HitterLevelStats> Model_HitterLevelStats {get; set;}
		public DbSet<Model_LeagueHittingBaselines> Model_LeagueHittingBaselines {get; set;}
		public DbSet<Model_PitcherLevelStats> Model_PitcherLevelStats {get; set;}
		public DbSet<Model_LeaguePitchingBaselines> Model_LeaguePitchingBaselines {get; set;}
		public DbSet<Park_Factors> Park_Factors {get; set;}
		public DbSet<Player> Player {get; set;}
		public DbSet<Player_CareerStatus> Player_CareerStatus {get; set;}
		public DbSet<Player_Hitter_GameLog> Player_Hitter_GameLog {get; set;}
		public DbSet<Player_Fielder_GameLog> Player_Fielder_GameLog {get; set;}
		public DbSet<Player_Hitter_MonthAdvanced> Player_Hitter_MonthAdvanced {get; set;}
		public DbSet<Player_Hitter_MonthStats> Player_Hitter_MonthStats {get; set;}
		public DbSet<Player_Fielder_MonthStats> Player_Fielder_MonthStats {get; set;}
		public DbSet<Player_Fielder_YearStats> Player_Fielder_YearStats {get; set;}
		public DbSet<Player_Hitter_MonthBaserunning> Player_Hitter_MonthBaserunning {get; set;}
		public DbSet<Player_Hitter_YearBaserunning> Player_Hitter_YearBaserunning {get; set;}
		public DbSet<Player_Hitter_MonthlyRatios> Player_Hitter_MonthlyRatios {get; set;}
		public DbSet<Player_Hitter_YearAdvanced> Player_Hitter_YearAdvanced {get; set;}
		public DbSet<Player_OrgMap> Player_OrgMap {get; set;}
		public DbSet<Player_Pitcher_GameLog> Player_Pitcher_GameLog {get; set;}
		public DbSet<Player_Pitcher_MonthAdvanced> Player_Pitcher_MonthAdvanced {get; set;}
		public DbSet<Player_Pitcher_MonthlyRatios> Player_Pitcher_MonthlyRatios {get; set;}
		public DbSet<Player_Pitcher_YearAdvanced> Player_Pitcher_YearAdvanced {get; set;}
		public DbSet<Player_ServiceLapse> Player_ServiceLapse {get; set;}
		public DbSet<Player_ServiceTime> Player_ServiceTime {get; set;}
		public DbSet<Player_YearlyWar> Player_YearlyWar {get; set;}
		public DbSet<Player_MonthlyWar> Player_MonthlyWar {get; set;}
		public DbSet<Pre05_Players> Pre05_Players {get; set;}
		public DbSet<Team_League_Map> Team_League_Map {get; set;}
		public DbSet<Team_OrganizationMap> Team_OrganizationMap {get; set;}
		public DbSet<Team_Parents> Team_Parents {get; set;}
		public DbSet<Leagues> Leagues {get; set;}
		public DbSet<Ranking_Prospect> Ranking_Prospect {get; set;}
		public DbSet<Site_PlayerBio> Site_PlayerBio {get; set;}
		public DbSet<LeagueStats> LeagueStats {get; set;}
		public DbSet<LeagueRunMatrix> LeagueRunMatrix {get; set;}
		public DbSet<GamePlayByPlay> GamePlayByPlay {get; set;}
		public DbSet<GamePlayByPlay_GameFielders> GamePlayByPlay_GameFielders {get; set;}
		public DbSet<College_TeamMap> College_TeamMap {get; set;}
		public DbSet<College_ParkFactors> College_ParkFactors {get; set;}
		public DbSet<College_ConfMap> College_ConfMap {get; set;}
		public DbSet<College_ConferenceRank> College_ConferenceRank {get; set;}
		public DbSet<College_HitterStats> College_HitterStats {get; set;}
		public DbSet<College_ConfHitterAvg> College_ConfHitterAvg {get; set;}
		public DbSet<Model_College_HitterYear> Model_College_HitterYear {get; set;}
		public DbSet<College_PitcherStats> College_PitcherStats {get; set;}
		public DbSet<College_ConfPitcherAvg> College_ConfPitcherAvg {get; set;}
		public DbSet<Model_College_PitcherYear> Model_College_PitcherYear {get; set;}
		public DbSet<Model_College_HitterProStats> Model_College_HitterProStats {get; set;}
		public DbSet<Model_College_PitcherProStats> Model_College_PitcherProStats {get; set;}
		public DbSet<PitcherStatcastGame> PitcherStatcastGame {get; set;}
		public DbSet<PitchDateAverages> PitchDateAverages {get; set;}
		public DbSet<HitterStatcastMonth> HitterStatcastMonth {get; set;}
		public DbSet<Model_Players> Model_Players {get; set;}
		public DbSet<RunExpectancyMatrix> RunExpectancyMatrix {get; set;}
		public DbSet<HitterYearZoneData> HitterYearZoneData {get; set;}
		public DbSet<Player_YearlyWPA> Player_YearlyWPA {get; set;}
		public DbSet<College_Player> College_Player {get; set;}
		public DbSet<LeagueAverageAge> LeagueAverageAge {get; set;}
		public DbSet<Model_HitterStats> Model_HitterStats {get; set;}
		public DbSet<Model_PitcherStats> Model_PitcherStats {get; set;}
		public DbSet<League_GameCounts> League_GameCounts {get; set;}
		public DbSet<DraftPickValues> DraftPickValues {get; set;}
		public DbSet<Transaction_Log> Transaction_Log {get; set;}
		public DbSet<Player_Pitcher_MonthStats> Player_Pitcher_MonthStats {get; set;}
		public DbSet<Player_MlbFielding> Player_MlbFielding {get; set;}
		public DbSet<Draft_Results> Draft_Results {get; set;}
		public DbSet<Model_HitterWarValues> Model_HitterWarValues {get; set;}
		public DbSet<Model_PitcherWarValues> Model_PitcherWarValues {get; set;}
		public DbSet<HalfInning> HalfInning {get; set;}
		public DbSet<PitchValueLedger> PitchValueLedger {get; set;}
		public DbSet<GameEvent> GameEvent {get; set;}
		public DbSet<PitchNonStatcast> PitchNonStatcast {get; set;}
		public DbSet<PitchStatcast> PitchStatcast {get; set;}
		public DbSet<ProspectRanking> ProspectRanking {get; set;}

		public SqliteDbContext(DbContextOptions<SqliteDbContext> options) : base(options) { }

		protected override void OnModelCreating(ModelBuilder modelBuilder)
		{
			modelBuilder.Entity<League_HitterStats>().HasKey(f => new {f.LeagueId,f.Year,f.Month});
			modelBuilder.Entity<League_HitterYearStats>().HasKey(f => new {f.LeagueId,f.Year,f.Month});
			modelBuilder.Entity<League_PitcherStats>().HasKey(f => new {f.LeagueId,f.Year,f.Month});
			modelBuilder.Entity<League_PitcherYearStats>().HasKey(f => new {f.LeagueId,f.Year,f.Month});
			modelBuilder.Entity<Model_HitterValue>().HasKey(f => new {f.MlbId,f.Year,f.Month});
			modelBuilder.Entity<Model_PitcherValue>().HasKey(f => new {f.MlbId,f.Year,f.Month});
			modelBuilder.Entity<Model_PlayerWar>().HasKey(f => new {f.MlbId,f.Year,f.IsHitter});
			modelBuilder.Entity<Model_LevelYearGames>().HasKey(f => new {f.Year,f.Month});
			modelBuilder.Entity<Model_HitterLevelStats>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId});
			modelBuilder.Entity<Model_LeagueHittingBaselines>().HasKey(f => new {f.Year,f.Month,f.LeagueId});
			modelBuilder.Entity<Model_PitcherLevelStats>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId});
			modelBuilder.Entity<Model_LeaguePitchingBaselines>().HasKey(f => new {f.Year,f.Month,f.LeagueId});
			modelBuilder.Entity<Park_Factors>().HasKey(f => new {f.StadiumId,f.Year});
			modelBuilder.Entity<Player>().HasKey(f => new {f.MlbId});
			modelBuilder.Entity<Player_CareerStatus>().HasKey(f => new {f.MlbId});
			modelBuilder.Entity<Player_Hitter_GameLog>().HasKey(f => new {f.GameLogId});
			modelBuilder.Entity<Player_Fielder_GameLog>().HasKey(f => new {f.GameLogId});
			modelBuilder.Entity<Player_Hitter_MonthAdvanced>().HasKey(f => new {f.MlbId,f.LevelId,f.Year,f.Month,f.TeamId,f.LeagueId});
			modelBuilder.Entity<Player_Hitter_MonthStats>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId,f.LeagueId});
			modelBuilder.Entity<Player_Fielder_MonthStats>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId,f.LeagueId,f.TeamId,f.Position});
			modelBuilder.Entity<Player_Fielder_YearStats>().HasKey(f => new {f.MlbId,f.Year,f.LevelId,f.LeagueId,f.TeamId,f.Position});
			modelBuilder.Entity<Player_Hitter_MonthBaserunning>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId,f.LeagueId,f.TeamId});
			modelBuilder.Entity<Player_Hitter_YearBaserunning>().HasKey(f => new {f.MlbId,f.Year,f.LevelId,f.LeagueId,f.TeamId});
			modelBuilder.Entity<Player_Hitter_MonthlyRatios>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId,f.LeagueId});
			modelBuilder.Entity<Player_Hitter_YearAdvanced>().HasKey(f => new {f.MlbId,f.LevelId,f.Year,f.TeamId,f.LeagueId});
			modelBuilder.Entity<Player_OrgMap>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.Day});
			modelBuilder.Entity<Player_Pitcher_GameLog>().HasKey(f => new {f.GameLogId});
			modelBuilder.Entity<Player_Pitcher_MonthAdvanced>().HasKey(f => new {f.MlbId,f.LevelId,f.Year,f.Month,f.TeamId,f.LeagueId});
			modelBuilder.Entity<Player_Pitcher_MonthlyRatios>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId,f.LeagueId});
			modelBuilder.Entity<Player_Pitcher_YearAdvanced>().HasKey(f => new {f.MlbId,f.LevelId,f.Year,f.TeamId,f.LeagueId});
			modelBuilder.Entity<Player_ServiceLapse>().HasKey(f => new {f.MlbId});
			modelBuilder.Entity<Player_ServiceTime>().HasKey(f => new {f.MlbId,f.Year});
			modelBuilder.Entity<Player_YearlyWar>().HasKey(f => new {f.MlbId,f.Year,f.IsHitter});
			modelBuilder.Entity<Player_MonthlyWar>().HasKey(f => new {f.MlbId,f.Year,f.Month});
			modelBuilder.Entity<Pre05_Players>().HasKey(f => new {f.MlbId});
			modelBuilder.Entity<Team_League_Map>().HasKey(f => new {f.TeamId,f.LeagueId,f.Year});
			modelBuilder.Entity<Team_OrganizationMap>().HasKey(f => new {f.TeamId,f.Year});
			modelBuilder.Entity<Team_Parents>().HasKey(f => new {f.Id});
			modelBuilder.Entity<Leagues>().HasKey(f => new {f.Id});
			modelBuilder.Entity<Ranking_Prospect>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.ModelIdx,f.IsHitter});
			modelBuilder.Entity<Site_PlayerBio>().HasKey(f => new {f.Id});
			modelBuilder.Entity<LeagueStats>().HasKey(f => new {f.LeagueId,f.Year});
			modelBuilder.Entity<LeagueRunMatrix>().HasKey(f => new {f.LeagueId,f.Year});
			modelBuilder.Entity<GamePlayByPlay>().HasKey(f => new {f.EventId});
			modelBuilder.Entity<GamePlayByPlay_GameFielders>().HasKey(f => new {f.GameId,f.IsHome});
			modelBuilder.Entity<College_TeamMap>().HasKey(f => new {f.TeamId});
			modelBuilder.Entity<College_ParkFactors>().HasKey(f => new {f.TeamId,f.Year});
			modelBuilder.Entity<College_ConfMap>().HasKey(f => new {f.ConfId});
			modelBuilder.Entity<College_ConferenceRank>().HasKey(f => new {f.ConfId,f.Year});
			modelBuilder.Entity<College_HitterStats>().HasKey(f => new {f.TBCId,f.Year});
			modelBuilder.Entity<College_ConfHitterAvg>().HasKey(f => new {f.ConfId,f.Year});
			modelBuilder.Entity<Model_College_HitterYear>().HasKey(f => new {f.TBCId,f.Year});
			modelBuilder.Entity<College_PitcherStats>().HasKey(f => new {f.TBCId,f.Year});
			modelBuilder.Entity<College_ConfPitcherAvg>().HasKey(f => new {f.ConfId,f.Year});
			modelBuilder.Entity<Model_College_PitcherYear>().HasKey(f => new {f.TBCId,f.Year});
			modelBuilder.Entity<Model_College_HitterProStats>().HasKey(f => new {f.TBCId});
			modelBuilder.Entity<Model_College_PitcherProStats>().HasKey(f => new {f.TBCId});
			modelBuilder.Entity<PitcherStatcastGame>().HasKey(f => new {f.MlbId,f.GameId});
			modelBuilder.Entity<PitchDateAverages>().HasKey(f => new {f.Year,f.Month});
			modelBuilder.Entity<HitterStatcastMonth>().HasKey(f => new {f.MlbId,f.Year,f.Month});
			modelBuilder.Entity<Model_Players>().HasKey(f => new {f.MlbId});
			modelBuilder.Entity<RunExpectancyMatrix>().HasKey(f => new {f.Year,f.LeagueId,f.CountBalls,f.CountStrikes,f.Result});
			modelBuilder.Entity<HitterYearZoneData>().HasKey(f => new {f.Year,f.MlbId});
			modelBuilder.Entity<Player_YearlyWPA>().HasKey(f => new {f.MlbId,f.Year,f.IsHitter,f.IsStarter});
			modelBuilder.Entity<College_Player>().HasKey(f => new {f.TBCId});
			modelBuilder.Entity<LeagueAverageAge>().HasKey(f => new {f.LeagueId,f.Year,f.Month});
			modelBuilder.Entity<Model_HitterStats>().HasKey(f => new {f.MlbId,f.Year,f.Month});
			modelBuilder.Entity<Model_PitcherStats>().HasKey(f => new {f.MlbId,f.Year,f.Month});
			modelBuilder.Entity<League_GameCounts>().HasKey(f => new {f.LeagueId,f.Year,f.Month});
			modelBuilder.Entity<DraftPickValues>().HasKey(f => new {f.Pick});
			modelBuilder.Entity<Transaction_Log>().HasKey(f => new {f.TransactionId});
			modelBuilder.Entity<Player_Pitcher_MonthStats>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.LevelId,f.LeagueId});
			modelBuilder.Entity<Player_MlbFielding>().HasKey(f => new {f.MlbId,f.Year,f.Position});
			modelBuilder.Entity<Draft_Results>().HasKey(f => new {f.Year,f.Pick});
			modelBuilder.Entity<Model_HitterWarValues>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.Offset});
			modelBuilder.Entity<Model_PitcherWarValues>().HasKey(f => new {f.MlbId,f.Year,f.Month,f.Offset});
			modelBuilder.Entity<HalfInning>().HasKey(f => new {f.GameId,f.Inning,f.IsTop});
			modelBuilder.Entity<PitchValueLedger>().HasKey(f => new {f.Year,f.LevelId,f.LeagueId,f.Category});
			modelBuilder.Entity<GameEvent>().HasKey(f => new {f.GameId,f.EventNum});
			modelBuilder.Entity<PitchNonStatcast>().HasKey(f => new {f.GameId,f.PitchId});
			modelBuilder.Entity<PitchStatcast>().HasKey(f => new {f.GameId,f.PitchId});
			modelBuilder.Entity<ProspectRanking>().HasKey(f => new {f.RankingSource,f.Year,f.Rank});
		}
	}
}