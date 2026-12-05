using Db;
using Microsoft.EntityFrameworkCore;
using ShellProgressBar;
using static Db.DbEnums;

namespace DataAquisition.PitchModeling
{
    internal class PitchValues
    {
        private const string IN_PLAY_LOG_DIRECTORY = Constants.DATA_AQ_DIRECTORY + "/Logs/SmoothedInPlay/";

        private record struct GamePitchSituation(
            int outs,
            BaseOccupancy baseOccupancy,
            int balls,
            int strikes
        );

        private enum ExitVeloBucket
        {
            Unknown,
            _90,
            _90_95,
            _95_100,
            _100_105,
            _105
        };

        private enum LaunchAngleBucket
        {
            Unknown,
            _10,
            _10_20,
            _20_30,
            _30_40,
            _40
        }

        private enum PitchBallStrike
        {
            Strike,
            Ball,
        }

        private static readonly List<(float, float, ExitVeloBucket)> _exitVeloBuckets = new()
        {
            (0, 90, ExitVeloBucket._90),
            (90, 95, ExitVeloBucket._90_95),
            (95, 100, ExitVeloBucket._95_100),
            (100, 105, ExitVeloBucket._100_105),
            (105, 9999, ExitVeloBucket._105)
        };

        private static readonly List<(float, float, LaunchAngleBucket)> _launchAngleBuckets = new()
        {
            (-10000, 10, LaunchAngleBucket._10),
            (10, 20, LaunchAngleBucket._10_20),
            (20, 30, LaunchAngleBucket._20_30),
            (30, 40, LaunchAngleBucket._30_40),
            (40, 100000, LaunchAngleBucket._40)
        };

        private static ExitVeloBucket GetExitVeloBucket(float launchSpeed)
        {
            foreach (var bucket in _exitVeloBuckets)
            {
                if (launchSpeed >= bucket.Item1 && launchSpeed < bucket.Item2)
                {
                    return bucket.Item3;
                }
            }

            throw new ArgumentOutOfRangeException(
                nameof(launchSpeed),
                $"Launch speed {launchSpeed} does not fall into any defined ExitVeloBucket.");
        }

        private static LaunchAngleBucket GetLaunchAngleBucket(float launchAngle)
        {
            foreach (var bucket in _launchAngleBuckets)
            {
                if (launchAngle >= bucket.Item1 && launchAngle < bucket.Item2)
                {
                    return bucket.Item3;
                }
            }

            throw new ArgumentOutOfRangeException(
                nameof(launchAngle),
                $"Launch angle {launchAngle} does not fall into any defined LaunchAngleBucket.");
        }
        private static (ExitVeloBucket ExitVelo, LaunchAngleBucket LaunchAngle) GetBuckets(PitchStatcast pitch)
        {
            if (pitch.LaunchSpeed == null || pitch.LaunchAngle == null)
            {
                return (ExitVeloBucket.Unknown, LaunchAngleBucket.Unknown);
            }

            var evBucket = GetExitVeloBucket(pitch.LaunchSpeed.Value);
            var laBucket = GetLaunchAngleBucket(pitch.LaunchAngle.Value);

            return (evBucket, laBucket);
        }

        // PitchStatcast/PitchNonStatcast/GameEvent all become a ValueRow
        private record struct ValueRow(
            int GameId,
            int Inning,
            bool IsTop,
            int PitchOrder,
            int EventOrder,
            GamePitchSituation Before,
            GamePitchSituation After,
            int Runs,
            int RunsRestOfInning,
            object Source
        );

        private static List<ValueRow> GetValueRows(List<PitchStatcast> statcast, List<PitchNonStatcast> nonStatcast, List<GameEvent> events)
        {
            var unordered = statcast
                .Select(f => new ValueRow(
                    f.GameId, f.Inning, f.IsTop, f.PitchId, -1,
                    new GamePitchSituation(f.Outs, f.BaseOccupancy, f.CountBalls, f.CountStrike),
                    new GamePitchSituation(f.PostOuts, f.PostOccupancy, f.PostBalls, f.PostStrike),
                    f.RunsOnPitch, 0, f))
                .Concat(nonStatcast.Select(f => new ValueRow(
                    f.GameId, f.Inning, f.IsTop, f.PitchId, -1,
                    new GamePitchSituation(f.Outs, f.BaseOccupancy, f.CountBalls, f.CountStrike),
                    new GamePitchSituation(f.PostOuts, f.PostOccupancy, f.PostBalls, f.PostStrike),
                    f.RunsOnPitch, 0, f)))
                .Concat(events.Select(f => new ValueRow(
                    f.GameId, f.Inning, f.IsTop, f.PitchId ?? -1, f.EventNum,
                    new GamePitchSituation(f.Outs, f.BaseOccupancy, f.CountBalls, f.CountStrike),
                    new GamePitchSituation(f.PostOuts, f.PostOccupancy, f.PostBalls, f.PostStrike),
                    f.RunsOnEvent, 0, f)));

            List<ValueRow> rows = new();
            foreach (var halfInning in unordered.GroupBy(f => (f.GameId, f.Inning, f.IsTop)))
            {
                // Walk backwards from the end of the half-inning, accumulating runs
                var ordered = halfInning.OrderBy(f => f.PitchOrder).ThenBy(f => f.EventOrder).ToList();
                int runsRemaining = ordered.Sum(f => f.Runs);
                foreach (ValueRow row in ordered)
                {
                    rows.Add(row with { RunsRestOfInning = runsRemaining });
                    runsRemaining -= row.Runs;
                }
            }

            return rows;
        }

        private static Dictionary<GamePitchSituation, float> GetRunExpectancyMatrix(List<ValueRow> rows, List<HalfInning> halfInnings)
        {
            var excluded = halfInnings
                .Where(f => f.IsWalkOffEligible || (f.EndType != HalfInningEnd.Completed))
                .Select(f => (f.GameId, f.Inning, f.IsTop))
                .ToHashSet();

            return rows
                .Where(f => !excluded.Contains((f.GameId, f.Inning, f.IsTop)) &&
                    (f.Before.outs < 3) &&
                    ((f.Before != f.After) || (f.Runs != 0)))
                .GroupBy(f => f.Before)
                .ToDictionary(f => f.Key, f => (float)f.Average(g => g.RunsRestOfInning));
        }

        private static float GetRunValue(ValueRow row, Dictionary<GamePitchSituation, float> runExpectancyMatrix)
        {
            return row.Runs + GetRunExpectancy(row.After, runExpectancyMatrix) - GetRunExpectancy(row.Before, runExpectancyMatrix);
        }

        private static float GetRunExpectancy(GamePitchSituation situation, Dictionary<GamePitchSituation, float> runExpectancyMatrix)
        {
            return situation.outs >= 3 ? 0 : runExpectancyMatrix[situation];
        }

        private static List<PitchValueLedger> GetPitchValueLedger(
            int year,
            int levelId,
            int leagueId,
            List<PitchNonStatcast> nonStatcast,
            List<GameEvent> events,
            List<HalfInning> halfInnings,
            List<ValueRow> rows,
            Dictionary<GamePitchSituation, float> runExpectancyMatrix)
        {
            var halfInningRows = rows.ToLookup(f => (f.GameId, f.Inning, f.IsTop));
            var leftovers = halfInnings
                .Select(f => (HalfInning: f, Rows: halfInningRows[(f.GameId, f.Inning, f.IsTop)].ToList()))
                .Where(f => f.Rows.Count > 0)
                .Select(f => (
                    Category: GetLeftoverCategory(f.HalfInning),
                    Value: GetRunExpectancy(f.Rows[0].Before, runExpectancyMatrix)
                        - f.Rows.Sum(g => g.Runs)
                        - GetRunExpectancy(f.Rows[^1].After, runExpectancyMatrix)));

            var eventValues = events.Select(f => (f.Category, Value: f.RunValueHitter));
            var nonStatcastValues = nonStatcast.Select(f => (Category: RunValueCategory.NonStatcastPitch, Value: f.RunValueHitter));

            return leftovers
                .Concat(eventValues)
                .Concat(nonStatcastValues)
                .GroupBy(f => f.Category)
                .Select(f => new PitchValueLedger
                {
                    Year = year,
                    LevelId = levelId,
                    LeagueId = leagueId,
                    Category = f.Key,
                    Occurrences = f.Count(),
                    RunValue = f.Sum(g => g.Value),
                })
                .ToList();
        }

        private static RunValueCategory GetLeftoverCategory(HalfInning halfInning)
        {
            if (halfInning.IsWalkOffEligible)
                return RunValueCategory.WalkOff;
            if (halfInning.EndType != HalfInningEnd.Completed)
                return RunValueCategory.Shortened;
            return RunValueCategory.InningResidual;
        }

        private static Dictionary<(ExitVeloBucket, LaunchAngleBucket), float> GetBallInPlayRunExpectancyMatrix(IEnumerable<PitchStatcast> pitches)
        {
            Dictionary<(ExitVeloBucket, LaunchAngleBucket), float> runDict = new();
            pitches = pitches.Where(f => f.Result == PitchResult.InPlay);

            var unknownPitches = pitches.Where(f => f.LaunchSpeed == null || f.LaunchAngle == null);
            runDict[(ExitVeloBucket.Unknown, LaunchAngleBucket.Unknown)] = unknownPitches.Select(f => f.RunValueHitter).Average();

            pitches = pitches.Where(f => f.LaunchAngle != null && f.LaunchSpeed != null);
            foreach (var evBucket in _exitVeloBuckets)
            {
                foreach (var laBucket in _launchAngleBuckets)
                {
                    var bucketPitches = pitches.Where(f =>
                        f.LaunchAngle != null &&
                        f.LaunchSpeed != null &&
                        GetExitVeloBucket(f.LaunchSpeed.Value) == evBucket.Item3 &&
                        GetLaunchAngleBucket(f.LaunchAngle.Value) == laBucket.Item3);
                    runDict[(evBucket.Item3, laBucket.Item3)] = bucketPitches.Select(f => f.RunValueHitter).Average();
                }
            }

            return runDict;
        }

        private static Dictionary<(int, int, PitchBallStrike), float> GetCountRunExpectancyMatrix(IEnumerable<PitchStatcast> pitches)
        {
            Dictionary<(int, int, PitchBallStrike), float> runDict = new();
            pitches = pitches.Where(f => f.Result != PitchResult.InPlay && f.Result != PitchResult.HBP);

            List<int> balls = [0, 1, 2, 3];
            List<int> strikes = [0, 1, 2];
            foreach (var ball in balls)
                foreach (var strike in strikes)
                {
                    var strikePitches = strike == 2 ?
                        pitches.Where(f => f.CountBalls == ball && f.CountStrike == strike &&
                            (f.Result == PitchResult.CalledStrike || f.Result == PitchResult.SwingingStrike))
                            :
                        pitches.Where(f => f.CountBalls == ball && f.CountStrike == strike &&
                            (f.Result == PitchResult.CalledStrike || f.Result == PitchResult.SwingingStrike || f.Result == PitchResult.Foul));

                    var ballPitches = pitches.Where(f => f.CountBalls == ball && f.CountStrike == strike && f.Result == PitchResult.Ball);

                    runDict[(ball, strike, PitchBallStrike.Strike)] = strikePitches.Select(f => f.RunValueHitter).Average();
                    runDict[(ball, strike, PitchBallStrike.Ball)] = ballPitches.Select(f => f.RunValueHitter).Average();
                }

            return runDict;
        }

        private static Dictionary<(int, int), float> GetCountBallInPlayExpectancyMatrix(IEnumerable<PitchStatcast> pitches, Dictionary<(ExitVeloBucket, LaunchAngleBucket), float> bipMatrix)
        {
            Dictionary<(int, int), float> runDict = new();
            pitches = pitches.Where(f => f.Result == PitchResult.InPlay);

            List<int> balls = [0, 1, 2, 3];
            List<int> strikes = [0, 1, 2];
            foreach (int ball in balls)
                foreach (int strike in strikes)
                {
                    var countPitches = pitches.Where(f => f.CountBalls == ball && f.CountStrike == strike);
                    float avgValue = 0;
                    foreach (var pitch in countPitches)
                    {
                        var (evBucket, laBucket) = GetBuckets(pitch);
                        avgValue += bipMatrix[(evBucket, laBucket)];
                    }

                    runDict[(ball, strike)] = avgValue / countPitches.Count();
                }

            return runDict;
        }

        public static void UpdateUnsmoothed(int year, bool forceRefresh)
        {
            using SqliteDbContext db = new(Constants.DB_OPTIONS);

            // Check if there are pitches with run values, don't redo if they exist
            var pitches = db.PitchStatcast.Where(f => f.Year == year);
            if (!forceRefresh && db.PitchValueLedger.Any(f => f.Year == year))
                return;

            db.PitchValueLedger.Where(f => f.Year == year).ExecuteDelete();
            db.RunExpectancyMatrix.Where(f => f.Year == year).ExecuteDelete();
            pitches.ExecuteUpdate(f => f.SetProperty(g => g.RunValueSmoothedHitter, -100000f));

            // Only leagues with Statcast data are needed
            var leagues = pitches.Select(f => new { f.LevelId, f.LeagueId }).Distinct().ToList();
            using (ProgressBar progressBar = new(leagues.Count, $"Generating Statcast Pitch Values for {year}"))
            {
                foreach (var league in leagues)
                {
                    var statcast = pitches
                        .Where(f => (f.LevelId == league.LevelId) && (f.LeagueId == league.LeagueId))
                        .ToList();
                    var nonStatcast = db.PitchNonStatcast
                        .Where(f => (f.Year == year) && (f.LevelId == league.LevelId) && (f.LeagueId == league.LeagueId))
                        .ToList();
                    var events = db.GameEvent
                        .Where(f => (f.Year == year) && (f.LevelId == league.LevelId) && (f.LeagueId == league.LeagueId))
                        .ToList();
                    var halfInnings = db.HalfInning
                        .Where(f => (f.Year == year) && (f.LevelId == league.LevelId) && (f.LeagueId == league.LeagueId))
                        .ToList();

                    List<ValueRow> rows = GetValueRows(statcast, nonStatcast, events);
                    var runExpectancyMatrix = GetRunExpectancyMatrix(rows, halfInnings);

                    using (ChildProgressBar topChild = progressBar.Spawn(rows.Count, $"Getting Pitch Run Values for {league.LeagueId}"))
                    {
                        foreach (ValueRow row in rows)
                        {
                            float value = GetRunValue(row, runExpectancyMatrix);
                            switch (row.Source)
                            {
                                case PitchStatcast pitch:
                                    pitch.RunValueHitter = value;
                                    break;
                                case PitchNonStatcast pitch:
                                    pitch.RunValueHitter = value;
                                    break;
                                case GameEvent gameEvent:
                                    gameEvent.RunValueHitter = value;
                                    break;
                            }
                            topChild.Tick();
                        }
                    }

                    // Must follow the loop above, as it totals the assigned values
                    db.PitchValueLedger.AddRange(GetPitchValueLedger(year, league.LevelId, league.LeagueId, nonStatcast, events, halfInnings, rows, runExpectancyMatrix));
                    progressBar.Tick();
                }
            }

            db.SaveChanges();
            LogBalance(db, year);
        }

        private static void LogBalance(SqliteDbContext db, int year)
        {
            double pitchTotal = db.PitchStatcast
                .Where(f => (f.Year == year) && (f.LevelId == 1))
                .Sum(f => (double)f.RunValueHitter);
            double ledgerTotal = db.PitchValueLedger
                .Where(f => (f.Year == year) && (f.LevelId == 1))
                .Sum(f => (double)f.RunValue);

            double difference = pitchTotal + ledgerTotal;
            if (Math.Abs(difference) > 1e-3)
                Console.WriteLine($"Pitch values for {year} are out of balance by {difference}");
        }

        public static void UpdateSmoothed(int year, bool forceRefresh)
        {
            using SqliteDbContext db = new(Constants.DB_OPTIONS);

            // Skip if every pitch already has a value
            var pitches = db.PitchStatcast.Where(f => f.Year == year);
            if (!forceRefresh && !pitches.Any(f => f.RunValueSmoothedHitter < -100))
                return;

            // Clear old results first
            db.RunExpectancyMatrix.Where(f => f.Year == year).ExecuteDelete();
            pitches.ExecuteUpdate(f => f.SetProperty(g => g.RunValueSmoothedHitter, -100000f));

            // Track to see how balls in play differ between counts, with agnostic and count-adjusted
            List<string> inPlayLines = ["Year,LevelId,LeagueId,Balls,Strikes,BallsInPlay,ActualRuns,CountAgnosticRuns,CountRunExpectancy"];

            var leagues = pitches.Select(f => new { f.LevelId, f.LeagueId }).Distinct().ToList();
            using (ProgressBar progressBar = new(leagues.Count, $"Generating Statcast Smoothed Pitch Values for {year}"))
            {
                foreach (var league in leagues)
                {
                    if (!db.PitchValueLedger.Any(f => (f.Year == year) && (f.LevelId == league.LevelId) && (f.LeagueId == league.LeagueId)))
                        throw new Exception($"No pitch value ledger for year={year} level={league.LevelId} league={league.LeagueId}");

                    var allPitches = pitches
                         .Where(f => (f.LevelId == league.LevelId) && (f.LeagueId == league.LeagueId))
                         .ToList();

                    // Only pitch types that are actual pitches (not pitchout/automatic) are used
                    var lp = allPitches.Where(f => IsActualPitchType(f.PitchType)).ToList();
                    foreach (var pitch in allPitches.Where(f => !IsActualPitchType(f.PitchType)))
                        pitch.RunValueSmoothedHitter = 0;

                    var countBallStrikeRunExpectancyMatrix = GetCountRunExpectancyMatrix(lp);
                    var bipRunExpectancyMatrix = GetBallInPlayRunExpectancyMatrix(lp);
                    var countBIPRunExpectancyMatrix = GetCountBallInPlayExpectancyMatrix(lp, bipRunExpectancyMatrix);
                    var countHBPRunExpectancyMatrix = GetCountHBPRunExpectancyMatrix(lp);

                    var countInPlayRunValueMatrix = GetCountInPlayRunValueMatrix(lp);
                    var runExpectancyMatrix = GetLeagueRunExpectancyMatrix(db, year, league.LevelId, league.LeagueId, allPitches);
                    inPlayLines.AddRange(GetInPlayCheckLines(
                        year, league.LevelId, league.LeagueId, lp, countInPlayRunValueMatrix, countBIPRunExpectancyMatrix, runExpectancyMatrix));
                    using (ChildProgressBar topChild = progressBar.Spawn(lp.Count, $"Getting Pitch Run Values for {league.LeagueId}"))
                    {
                        foreach (var pitch in lp)
                        {
                            // Smoothed run values
                            if (IsTwoStrikeFoul(pitch))
                                pitch.RunValueSmoothedHitter = 0;
                            else if (pitch.Result == PitchResult.HBP)
                                pitch.RunValueSmoothedHitter = countHBPRunExpectancyMatrix[(pitch.CountBalls, pitch.CountStrike)];
                            else if (pitch.Result == PitchResult.InPlay)
                            {
                                (var exitVeloBucket, var launchAngleBucket) = GetBuckets(pitch);
                                float bipExpectedRuns = bipRunExpectancyMatrix[(exitVeloBucket, launchAngleBucket)];
                                float countBipExpectedRuns = countBIPRunExpectancyMatrix[(pitch.CountBalls, pitch.CountStrike)];

                                float countActualRuns = countInPlayRunValueMatrix[(pitch.CountBalls, pitch.CountStrike)];
                                pitch.RunValueSmoothedHitter = bipExpectedRuns - countBipExpectedRuns + countActualRuns;
                            }
                            else
                            {
                                PitchBallStrike pbs = pitch.Result == PitchResult.Ball ? PitchBallStrike.Ball : PitchBallStrike.Strike;
                                pitch.RunValueSmoothedHitter = countBallStrikeRunExpectancyMatrix[(pitch.CountBalls, pitch.CountStrike, pbs)];
                            }
                            topChild.Tick();
                        }
                    }

                    var countAdjustments = GetCountAdjustments(lp);
                    foreach (var pitch in lp.Where(f => !IsTwoStrikeFoul(f)))
                        pitch.RunValueSmoothedHitter += countAdjustments[(pitch.CountBalls, pitch.CountStrike)];

                    // Log Run Expectancy Matrix
                    if (year >= 2017)
                    {
                        float wildPitchValue = lp.Where(f => f.IsWildPitch).Average(f => f.RunValueHitter - f.RunValueSmoothedHitter);
                        db.RunExpectancyMatrix.AddRange(GetRunExpectancyLog(
                            year, league.LeagueId, countBallStrikeRunExpectancyMatrix, countHBPRunExpectancyMatrix, countInPlayRunValueMatrix, countAdjustments, wildPitchValue));
                    }
                    progressBar.Tick();
                }
            }

            db.SaveChanges();

            Directory.CreateDirectory(IN_PLAY_LOG_DIRECTORY);
            File.WriteAllLines(IN_PLAY_LOG_DIRECTORY + $"SmoothedInPlay_{year}.csv", inPlayLines);
        }

        private static Dictionary<(int, int), float> GetCountInPlayRunValueMatrix(List<PitchStatcast> pitches)
        {
            return pitches
                .Where(f => f.Result == PitchResult.InPlay)
                .GroupBy(f => (f.CountBalls, f.CountStrike))
                .ToDictionary(f => f.Key, f => f.Average(g => g.RunValueHitter));
        }

        private static bool IsTwoStrikeFoul(PitchStatcast pitch)
        {
            return (pitch.CountStrike == 2) && (pitch.Result == PitchResult.Foul);
        }

        private static Dictionary<(int, int), float> GetCountHBPRunExpectancyMatrix(List<PitchStatcast> pitches)
        {
            return pitches
                .Where(f => f.Result == PitchResult.HBP)
                .GroupBy(f => (f.CountBalls, f.CountStrike))
                .ToDictionary(f => f.Key, f => f.Average(g => g.RunValueHitter));
        }

        private static Dictionary<(int, int), float> GetCountAdjustments(List<PitchStatcast> pitches)
        {
            // Two strike fouls are already zero, so each count's total is spread over its other pitches
            return pitches
                .Where(f => !IsTwoStrikeFoul(f))
                .GroupBy(f => (f.CountBalls, f.CountStrike))
                .ToDictionary(f => f.Key, f => (float)-f.Average(g => (double)g.RunValueSmoothedHitter));
        }

        private static List<RunExpectancyMatrix> GetRunExpectancyLog(
            int year,
            int leagueId,
            Dictionary<(int, int, PitchBallStrike), float> countBallStrikeMatrix,
            Dictionary<(int, int), float> countHBPMatrix,
            Dictionary<(int, int), float> countInPlayMatrix,
            Dictionary<(int, int), float> countAdjustments,
            float wildPitchValue)
        {
            List<RunExpectancyMatrix> log = new();
            for (int balls = 0; balls < 4; balls++)
            {
                for (int strikes = 0; strikes < 3; strikes++)
                {
                    float adjustment = countAdjustments[(balls, strikes)];
                    float strikeValue = countBallStrikeMatrix[(balls, strikes, PitchBallStrike.Strike)] + adjustment;
                    (PitchResult Result, float DeltaRuns)[] results =
                    [
                        (PitchResult.Ball, countBallStrikeMatrix[(balls, strikes, PitchBallStrike.Ball)] + adjustment),
                        (PitchResult.CalledStrike, strikeValue),
                        (PitchResult.Foul, strikes == 2 ? 0 : strikeValue),
                        (PitchResult.HBP, countHBPMatrix[(balls, strikes)] + adjustment),
                        (PitchResult.InPlay, countInPlayMatrix[(balls, strikes)] + adjustment),
                        (PitchResult.WildPitch, wildPitchValue),
                        // TODO : We track the value of a Wild Pitch, but we also need the frequency
                        // Of them, since the value of wild pitches is already spread amongst the smoothed
                        // values, so we have to reward pitchers who don't throw them as well as punish
                        // those that do.
                    ];

                    log.AddRange(results.Select(f => new RunExpectancyMatrix
                    {
                        Year = year,
                        LeagueId = leagueId,
                        CountBalls = balls,
                        CountStrikes = strikes,
                        Result = f.Result,
                        DeltaRuns = f.DeltaRuns,
                    }));
                }
            }

            return log;
        }

        private static Dictionary<GamePitchSituation, float> GetLeagueRunExpectancyMatrix(SqliteDbContext db, int year, int levelId, int leagueId, List<PitchStatcast> statcast)
        {
            var nonStatcast = db.PitchNonStatcast.AsNoTracking()
                .Where(f => (f.Year == year) && (f.LevelId == levelId) && (f.LeagueId == leagueId))
                .ToList();
            var events = db.GameEvent.AsNoTracking()
                .Where(f => (f.Year == year) && (f.LevelId == levelId) && (f.LeagueId == leagueId))
                .ToList();
            var halfInnings = db.HalfInning.AsNoTracking()
                .Where(f => (f.Year == year) && (f.LevelId == levelId) && (f.LeagueId == leagueId))
                .ToList();

            return GetRunExpectancyMatrix(GetValueRows(statcast, nonStatcast, events), halfInnings);
        }

        private static List<string> GetInPlayCheckLines(
            int year,
            int levelId,
            int leagueId,
            List<PitchStatcast> pitches,
            Dictionary<(int, int), float> countInPlayMatrix,
            Dictionary<(int, int), float> countAgnosticMatrix,
            Dictionary<GamePitchSituation, float> runExpectancyMatrix)
        {
            return pitches
                .Where(f => f.Result == PitchResult.InPlay)
                .GroupBy(f => (f.CountBalls, f.CountStrike))
                .OrderBy(f => f.Key.CountBalls)
                .ThenBy(f => f.Key.CountStrike)
                .Select(f =>
                {
                    float countRunExpectancy = f.Average(g =>
                        runExpectancyMatrix[new GamePitchSituation(g.Outs, g.BaseOccupancy, g.CountBalls, g.CountStrike)] -
                        runExpectancyMatrix[new GamePitchSituation(g.Outs, g.BaseOccupancy, 0, 0)]);

                    return FormattableString.Invariant(
                        $"{year},{levelId},{leagueId},{f.Key.CountBalls},{f.Key.CountStrike},{f.Count()},{countInPlayMatrix[f.Key]},{countAgnosticMatrix[f.Key]},{countRunExpectancy}");
                })
                .ToList();
        }
    }
}
