using Db;
using EFCore.BulkExtensions;
using MathNet.Numerics;
using Microsoft.EntityFrameworkCore;
using PitchTrackingDb;
using ShellProgressBar;
using static Db.DbEnums;

namespace DataAquisition.PitchTracking
{
    internal class GenerateModelPitchData
    {
        public static void Generate()
        {
            using PitchTrackingDbContext pitchDb = new(PitchTrackingDb.Connection.PITCHTRACK_DB_OPTIONS);
            using SqliteDbContext db = new(Db.Connection.DB_READONLY_OPTIONS);

            pitchDb.PitchData.ExecuteDelete();

            // Fetch data that will need to be queried
            var pitchStatcastDict = db
                .PitchStatcast
                .Select(f => new {f.GameId, f.PitchId, f.Year, f.LevelId, f.HitterId,
                        f.PitIsR, f.PitcherId, f.CountBalls, f.CountStrike, f.HitIsR,
                        f.Result, f.HadSwing, f.HadContact, f.IsInPlay, f.RunValueSmoothedHitter,
                        f.Extension, f.SpinRate, f.SpinDirection, f.Month, f.RunValueHitter,
                        f.Scenario, f.PitchType, f.BaseOccupancy, f.IsWildPitch
                })
                .ToDictionary(
                    f => (f.GameId, f.PitchId),
                    f => f
                );

            Dictionary<(int year, int mlbId), (float zoneTop, float zoneBot)> hitterZoneDict = db
                .HitterYearZoneData
                .AsNoTracking()
                .ToDictionary(
                    f => (f.Year, f.MlbId),
                    f => (f.ZoneTop, f.ZoneBot)
                );

            var hitterAdvancedDict = GetHitterAdvancedDict(db);

            // Get flightpaths, skipping those that aren't actual pitch types
            var pitches = pitchDb.PitchFlightpath
                .AsNoTracking()
                .AsEnumerable()
                .Where(f => IsActualPitchType(f.PitchType))
                .ToList();
            if (pitches.Count == 0)
                return;

            // Determine a linear relationship between plateX/HAA and plateZ/VAA
            var haaaaDict = GetHAAAADict(pitches);
            var vaaaaDict = GetVAAAADict(pitches);

            // Go through each pitch that has a flightpath (those without have been filtered out)
            List<PitchData> pitchData = new(pitches.Count);
            using (ProgressBar progressBar = new(pitches.Count, $"Generating Pitch Data for model"))
            { 
                foreach (var pitch in pitches)
                {
                    #pragma warning disable CS8629 // Null values filtered out

                    // Get processed data for that pitch
                    var ps = pitchStatcastDict[(pitch.GameId, pitch.PitchId)];
                    if (ps.RunValueSmoothedHitter < -100)
                        throw new Exception($"Missing run values for GameId={ps.GameId} PitchId={ps.PitchId}");

                    (float zoneTop, float zoneBot) = hitterZoneDict[(ps.Year, ps.HitterId)];

                    // Hitter quality at the level the pitch was thrown at; missing data is a hard error.

                    if (!hitterAdvancedDict.TryGetValue((ps.Year - 1, ps.HitterId, ps.LevelId), out (float iso, float wrc, int pa) hitter))
                    {
                        hitter.iso = 0.1f;
                        hitter.wrc = 100.0f;
                        hitter.pa = 0;
                    }

                    // Get VAA/HAA above averge
                    float haaaa = pitch.HAA - EvaluateRegression(pitch.PlateX, haaaaDict[new HAAKey(ps.PitIsR, pitch.PitchClass)]);
                    float vaaaa = pitch.VAA - EvaluateRegression(pitch.PlateZ, vaaaaDict[pitch.PitchClass]);

                    // Aggregate data into 1 location
                    pitchData.Add(new PitchData
                    {
                        GameId = ps.GameId,
                        PitchId = ps.PitchId,
                        Year = ps.Year,
                        LevelId = ps.LevelId,
                        Month = ps.Month,
                        Scenario = ps.Scenario,
                        RunValueHitter = ps.RunValueHitter,
                        RunValueSmoothedHitter = ps.RunValueSmoothedHitter,
                        PitcherId = ps.PitcherId,
                        PitchClass = pitch.PitchClass,
                        PitchType = pitch.PitchType,
                        CountBalls = ps.CountBalls,
                        CountStrike = ps.CountStrike,
                        PitIsR = ps.PitIsR,
                        HitIsR = ps.HitIsR,
                        Result = ps.Result,
                        HadSwing = ps.HadSwing,
                        HadContact = ps.HadContact,
                        IsInPlay = ps.IsInPlay,
                        IsWildPitchOpportunity = (ps.BaseOccupancy != BaseOccupancy.Empty) && !ps.HadContact && (ps.Result != PitchResult.HBP),
                        IsWildPitch = ps.IsWildPitch,
                        RunValueInPlay = ps.IsInPlay ? ps.RunValueSmoothedHitter : 0,
                        Vel = pitch.Vel,
                        Extension = ps.Extension.Value,
                        BreakInduced = pitch.IVB,
                        BreakHorizontal = pitch.HB,
                        SpinRate = ps.SpinRate.Value,
                        SpinAxis = ps.SpinDirection.Value,
                        ActiveSpin = -1000,
                        Vaa = pitch.VAA,
                        Haa = pitch.HAA,
                        VaaAboveAverage = vaaaa,
                        HaaAboveAverage = haaaa,
                        PlateX = pitch.PlateX,
                        PlateZ = pitch.PlateZ,
                        ZoneTop = zoneTop,
                        ZoneBot = zoneBot,
                        ISO = hitter.iso,
                        WRC = hitter.wrc,
                        HitterPa = hitter.pa,
                    });
                    #pragma warning restore CS8629

                    progressBar.Tick();
                }
            }

            pitchDb.BulkInsert(pitchData);
        }

        private static Dictionary<(int year, int mlbId, int levelId), (float iso, float wrc, int pa)> GetHitterAdvancedDict(SqliteDbContext db)
        {
            var rows = db.Player_Hitter_YearAdvanced
                .AsNoTracking()
                .Select(f => new { f.Year, f.MlbId, f.LevelId, f.PA, f.ISO, f.WRC })
                .ToList();

            return rows
                .GroupBy(f => (f.Year, f.MlbId, f.LevelId))
                .ToDictionary(
                    g => g.Key,
                    g =>
                    {
                        int pa = g.Sum(f => f.PA);

                        // PA-weighted mean across the rows, basic value if no PA
                        float iso = pa > 0 ? g.Sum(f => f.ISO * f.PA) / pa : 0.100f;
                        float wrc = pa > 0 ? g.Sum(f => f.WRC * f.PA) / pa : 100.0f;

                        return (iso, wrc, pa);
                    });
        }

        // Use to calculate VAA/HAA above average for that pitch class and location
        public record HAAKey(bool pitIsR, PitchClass pitchClass);
        public record RegressionValues(float a, float b); // y = Ax + b

        private static Dictionary<HAAKey, RegressionValues> GetHAAAADict(IEnumerable<PitchFlightpath> flightpaths)
        {
            Dictionary<HAAKey, RegressionValues> d = new();

            var keys = flightpaths.GroupBy(f => new HAAKey(f.PitIsR, f.PitchClass));
            foreach(var k in keys)
            {
                double[] xs = k.Select(f => (double)f.PlateX).ToArray();
                double[] haa = k.Select(f => (double)f.HAA).ToArray();

                var (intercept, slope) = Fit.Line(xs, haa);
                d[new HAAKey(k.Key.pitIsR, k.Key.pitchClass)] = new RegressionValues((float)slope, (float)intercept);
            }

            return d;
        }

        private static Dictionary<PitchClass, RegressionValues> GetVAAAADict(IEnumerable<PitchFlightpath> flightpaths)
        {
            Dictionary<PitchClass, RegressionValues> d = new();

            var keys = flightpaths.GroupBy(f => f.PitchClass);
            foreach (var k in keys)
            {
                double[] zs = k.Select(f => (double)f.PlateZ).ToArray();
                double[] vaa = k.Select(f => (double)f.VAA).ToArray();

                var (intercept, slope) = Fit.Line(zs, vaa);
                d[k.Key] = new RegressionValues((float)slope, (float)intercept);
            }

            return d;
        }

        private static float EvaluateRegression(float x, RegressionValues rv)
        {
            return (rv.a * x) + rv.b;
        }
    }
}
