using Db;
using Microsoft.EntityFrameworkCore;
using ScottPlot;
using SiteDb;

namespace SitePrep.ProspectModelValidation
{
    //internal class ComparePublicRankings
    //{
    //    private const string OUTPUT_FOLDER = "PublicListComparisons";

    //    private record ComparisonData(
    //        Dictionary<int, Player_CareerStatus> CareerStatus,
    //        Dictionary<(int MlbId, bool IsHitter), (float War, float Actual)> Outcomes);

    //    private record RankPoint(int MlbId, int Rank, float War, float Actual);
    //    private record Series(string Name, List<int> MlbIds, List<RankPoint> Points, double? TrainingPct);

    //    public static void PlotRankVsWar()
    //    {
    //        using SqliteDbContext db = new(Constants.DB_OPTIONS);
    //        using SiteDbContext siteDb = new(Constants.SITEDB_OPTIONS);

    //        var data = new ComparisonData(
    //            db.Player_CareerStatus.AsNoTracking().ToDictionary(s => s.MlbId),
    //            LoadOutcomes(siteDb));

    //        var publicRankings = db.ProspectRanking.AsNoTracking().ToList();
    //        foreach (var r in publicRankings.Where(r => !data.CareerStatus.ContainsKey(r.MlbId)))
    //            Console.WriteLine($"No Player_CareerStatus: {r.RankingSource} {r.Year} #{r.Rank} ({r.MlbId})");

    //        var listYears = publicRankings.Select(r => r.Year).Distinct().Order().ToList();
    //        var sources = publicRankings.Select(r => r.RankingSource).Distinct().ToList();

    //        // Last month of each model/year, so each list year can use the final snapshot before it
    //        var snapshots = siteDb.PlayerRank
    //            .GroupBy(r => new { r.ModelId, r.Year })
    //            .Select(g => new { g.Key.ModelId, g.Key.Year, Month = g.Max(r => r.Month) })
    //            .ToList();
    //        var modelIds = snapshots.Select(s => s.ModelId).Distinct().Order().ToList();

    //        Directory.CreateDirectory(OUTPUT_FOLDER);

    //        foreach (int year in listYears)
    //        {
    //            foreach (bool isHitter in new[] { true, false })
    //            {
    //                string type = isHitter ? "Hitters" : "Pitchers";
    //                var series = new List<Series>();
    //                int positionCount = 0;

    //                foreach (var source in sources)
    //                {
    //                    var ordered = publicRankings
    //                        .Where(r => r.RankingSource == source && r.Year == year)
    //                        .OrderBy(r => r.Rank)
    //                        .Where(r => !IsIgnored(r.MlbId, data)
    //                                 && data.CareerStatus.TryGetValue(r.MlbId, out var s)
    //                                 && (isHitter ? s.IsHitter : s.IsPitcher))
    //                        .Select(r => r.MlbId)
    //                        .ToList();

    //                    positionCount = Math.Max(positionCount, ordered.Count);
    //                    series.Add(new Series(source.ToString(), ordered, BuildPoints(ordered, isHitter, data, $"{source} {year} {type}"), null));
    //                }

    //                foreach (int modelId in modelIds)
    //                {
    //                    var snapshot = snapshots
    //                        .Where(s => s.ModelId == modelId && s.Year < year)
    //                        .MaxBy(s => s.Year);
    //                    if (snapshot == null)
    //                    {
    //                        Console.WriteLine($"Model {modelId}: no rankings before {year}");
    //                        continue;
    //                    }

    //                    // Model gets as many players of this type as the largest public list has
    //                    var ordered = siteDb.PlayerRank
    //                        .AsNoTracking()
    //                        .Where(r => r.ModelId == modelId
    //                                 && r.Year == snapshot.Year
    //                                 && r.Month == snapshot.Month
    //                                 && r.IsHitter == isHitter)
    //                        .OrderBy(r => r.RankWar)
    //                        .Select(r => new { r.MlbId, r.TrainingBias })
    //                        .AsEnumerable()
    //                        .Where(r => !IsIgnored(r.MlbId, data))
    //                        .Take(positionCount)
    //                        .ToList();

    //                    var orderedIds = ordered.Select(r => r.MlbId).ToList();
    //                    double trainingPct = ordered.Count == 0 ? 0 : 100.0 * ordered.Count(r => r.TrainingBias) / ordered.Count;

    //                    string name = $"Model {modelId} ({snapshot.Year}-{snapshot.Month})";
    //                    series.Add(new Series(name, orderedIds, BuildPoints(orderedIds, isHitter, data, $"{name} {year} {type}"), trainingPct));
    //                }

    //                SavePlot(series, $"{year} {type}", Path.Combine(OUTPUT_FOLDER, $"{year}_{type}.png"));
    //            }
    //        }
    //    }

    //    private static Dictionary<(int MlbId, int ModelId, bool IsHitter), (float War, float Actual)> LatestPostProspectWar(SiteDbContext siteDb)
    //    {
    //        // Keep only the most recent entry (lowest MonthsProjected) per player/model/isHitter
    //        var latest = new Dictionary<(int MlbId, int ModelId, bool IsHitter), (int MonthsProjected, float War, float Actual)>();

    //        var rows = siteDb.PostProspectPlayerModel
    //            .AsNoTracking()
    //            .Select(r => new { r.MlbId, r.ModelId, r.IsHitter, r.MonthsProjected, r.War, r.WarAccumulated });

    //        foreach (var row in rows)
    //        {
    //            var key = (row.MlbId, row.ModelId, row.IsHitter);
    //            if (!latest.TryGetValue(key, out var existing) || row.MonthsProjected < existing.MonthsProjected)
    //                latest[key] = (row.MonthsProjected, row.War, row.WarAccumulated);
    //        }

    //        return latest.ToDictionary(kv => kv.Key, kv => (kv.Value.War, kv.Value.Actual));
    //    }

    //    private static Dictionary<(int MlbId, int ModelId, bool IsHitter), float> LatestPlayerRankWar(SiteDbContext siteDb)
    //    {
    //        // Most recent prospect projection per player/model/isHitter, used when no post-prospect value exists
    //        var latest = new Dictionary<(int MlbId, int ModelId, bool IsHitter), (int Period, float War)>();

    //        var rows = siteDb.PlayerRank
    //            .AsNoTracking()
    //            .Select(r => new { r.MlbId, r.ModelId, r.IsHitter, r.Year, r.Month, r.War });

    //        foreach (var row in rows)
    //        {
    //            var key = (row.MlbId, row.ModelId, row.IsHitter);
    //            int period = row.Year * 12 + row.Month;
    //            if (!latest.TryGetValue(key, out var existing) || period > existing.Period)
    //                latest[key] = (period, row.War);
    //        }

    //        return latest.ToDictionary(kv => kv.Key, kv => kv.Value.War);
    //    }

    //    private static Dictionary<(int MlbId, bool IsHitter), (float War, float Actual)> LoadOutcomes(SiteDbContext siteDb)
    //    {
    //        // Per model: post-prospect WAR when it exists, otherwise the last prospect projection (all projected, none actual)
    //        var perModel = LatestPlayerRankWar(siteDb)
    //            .ToDictionary(kv => kv.Key, kv => (War: kv.Value, Actual: 0f));
    //        foreach (var (key, outcome) in LatestPostProspectWar(siteDb))
    //            perModel[key] = outcome;

    //        // Average across models so every player has a single outcome value
    //        return perModel
    //            .GroupBy(kv => (kv.Key.MlbId, kv.Key.IsHitter))
    //            .ToDictionary(g => g.Key, g => (War: g.Average(kv => kv.Value.War), Actual: g.Average(kv => kv.Value.Actual)));
    //    }

    //    private static bool IsIgnored(int mlbId, ComparisonData data)
    //    {
    //        return data.CareerStatus.TryGetValue(mlbId, out var status) && status.IgnorePlayer != null;
    //    }

    //    private static List<RankPoint> BuildPoints(
    //        List<int> orderedIds,
    //        bool isHitter,
    //        ComparisonData data,
    //        string label)
    //    {
    //        var points = new List<RankPoint>();
    //        var missingOutcome = new List<int>();

    //        for (int i = 0; i < orderedIds.Count; i++)
    //        {
    //            int mlbId = orderedIds[i];
    //            if (data.Outcomes.TryGetValue((mlbId, isHitter), out var outcome))
    //                points.Add(new RankPoint(mlbId, i + 1, outcome.War, outcome.Actual));
    //            else
    //                missingOutcome.Add(mlbId);
    //        }

    //        if (missingOutcome.Count > 0)
    //            Console.WriteLine($"{label}: no outcome WAR for {missingOutcome.Count} players, excluded: {string.Join(", ", missingOutcome)}");

    //        return points;
    //    }

    //    private static void SavePlot(List<Series> series, string title, string path)
    //    {
    //        var plot = new Plot();
    //        var palette = new ScottPlot.Palettes.Category10();

    //        for (int i = 0; i < series.Count; i++)
    //        {
    //            if (series[i].Points.Count < 3)
    //            {
    //                Console.WriteLine($"Skipping series, only {series[i].Points.Count} points: {title} {series[i].Name}");
    //                continue;
    //            }
    //            AddSeries(plot, series[i], palette.GetColor(i));
    //        }

    //        string shared = DescribeShared(series);
    //        plot.Title(shared.Length == 0 ? title : $"{title} | {shared}");
    //        plot.XLabel("Positional rank");
    //        plot.YLabel("WAR");
    //        plot.Axes.Right.Label.Text = "Cumulative WAR";
    //        plot.ShowLegend(Edge.Bottom);
    //        plot.SavePng(path, 1400, 900);
    //    }

    //    private static void AddSeries(Plot plot, Series series, ScottPlot.Color color)
    //    {
    //        // Points arrive in rank order from BuildPoints, so xs is ascending
    //        double[] xs = series.Points.Select(p => (double)p.Rank).ToArray();
    //        double[] ys = series.Points.Select(p => (double)p.War).ToArray();

    //        var scatter = plot.Add.Scatter(xs, ys);
    //        scatter.LineWidth = 0;
    //        scatter.MarkerSize = 5;
    //        scatter.Color = color;

    //        var regression = new ScottPlot.Statistics.LinearRegression(xs, ys);
    //        double r = Math.Sign(regression.Slope) * Math.Sqrt(regression.Rsquared);
    //        scatter.LegendText = DescribeSeries(series, r);

    //        var fit = plot.Add.Line(
    //            new Coordinates(xs.Min(), regression.GetValue(xs.Min())),
    //            new Coordinates(xs.Max(), regression.GetValue(xs.Max())));
    //        fit.LineWidth = 2;
    //        fit.MarkerSize = 0;
    //        fit.LineColor = color;
    //        fit.LinePattern = LinePattern.Dashed;

    //        double[] cumulative = new double[ys.Length];
    //        double running = 0;
    //        for (int i = 0; i < ys.Length; i++)
    //        {
    //            running += ys[i];
    //            cumulative[i] = running;
    //        }

    //        var cdf = plot.Add.Scatter(xs, cumulative);
    //        cdf.LineWidth = 2;
    //        cdf.MarkerSize = 0;
    //        cdf.Color = color;
    //        cdf.Axes.YAxis = plot.Axes.Right;
    //    }

    //    private static string DescribeShared(List<Series> series)
    //    {
    //        var parts = new List<string>();

    //        for (int i = 0; i < series.Count; i++)
    //        {
    //            for (int j = i + 1; j < series.Count; j++)
    //            {
    //                var a = series[i];
    //                var b = series[j];
    //                int smaller = Math.Min(a.MlbIds.Count, b.MlbIds.Count);
    //                if (smaller == 0)
    //                    continue;

    //                int shared = a.MlbIds.Intersect(b.MlbIds).Count();
    //                parts.Add($"{a.Name} / {b.Name}: {100.0 * shared / smaller:0}% shared");
    //            }
    //        }

    //        return string.Join(", ", parts);
    //    }

    //    private static string DescribeSeries(Series series, double r)
    //    {
    //        var parts = new List<string>
    //        {
    //            $"n = {series.Points.Count}",
    //            $"r = {r:0.000}",
    //        };

    //        double totalWar = series.Points.Sum(p => p.War);
    //        double actualWar = series.Points.Sum(p => p.Actual);
    //        if (totalWar != 0)
    //            parts.Add($"actual WAR = {100 * actualWar / totalWar:0}%");

    //        if (series.TrainingPct is double trainingPct)
    //            parts.Add($"in training = {trainingPct:0}%");

    //        return $"{series.Name} ({string.Join(", ", parts)})";
    //    }
    //}

    internal class ComparePublicRankings
    {
        private const string OUTPUT_FOLDER = "PublicListComparisons";

        private record ComparisonData(
            Dictionary<int, Player_CareerStatus> CareerStatus,
            Dictionary<(int MlbId, bool IsHitter), Outcome> Outcomes);

        private record Outcome(float War, float WarAccumulated);
        private record RankPoint(int MlbId, int Rank, float War, float WarAccumulated);
        private record Series(string Name, List<RankPoint> Points, double? TrainingShare);

        public static void PlotRankVsWar()
        {
            using SqliteDbContext db = new(Constants.DB_OPTIONS);
            using SiteDbContext siteDb = new(Constants.SITEDB_OPTIONS);

            var data = new ComparisonData(
                db.Player_CareerStatus.AsNoTracking().ToDictionary(s => s.MlbId),
                LoadOutcomes(siteDb));

            var publicRankings = db.ProspectRanking.AsNoTracking().ToList();
            foreach (var r in publicRankings.Where(r => !data.CareerStatus.ContainsKey(r.MlbId)))
                Console.WriteLine($"No Player_CareerStatus: {r.RankingSource} {r.Year} #{r.Rank} ({r.MlbId})");

            var listYears = publicRankings.Select(r => r.Year).Distinct().Order().ToList();
            var sources = publicRankings.Select(r => r.RankingSource).Distinct().ToList();

            // Last month of each model/year, so each list year can use the final snapshot before it
            var snapshots = siteDb.PlayerRank
                .GroupBy(r => new { r.ModelId, r.Year })
                .Select(g => new { g.Key.ModelId, g.Key.Year, Month = g.Max(r => r.Month) })
                .ToList();
            var modelIds = snapshots.Select(s => s.ModelId).Distinct().Order().ToList();

            Directory.CreateDirectory(OUTPUT_FOLDER);

            foreach (int year in listYears)
            {
                foreach (bool isHitter in new[] { true, false })
                {
                    string type = isHitter ? "Hitters" : "Pitchers";
                    var series = new List<Series>();
                    int positionCount = 0;

                    foreach (var source in sources)
                    {
                        var ordered = publicRankings
                            .Where(r => r.RankingSource == source && r.Year == year)
                            .OrderBy(r => r.Rank)
                            .Where(r => !IsIgnored(r.MlbId, data)
                                     && data.CareerStatus.TryGetValue(r.MlbId, out var s)
                                     && (isHitter ? s.IsHitter : s.IsPitcher))
                            .Select(r => r.MlbId)
                            .ToList();

                        positionCount = Math.Max(positionCount, ordered.Count);
                        series.Add(new Series(source.ToString(), BuildPoints(ordered, isHitter, data, $"{source} {year} {type}"), null));
                    }

                    foreach (int modelId in modelIds)
                    {
                        var snapshot = snapshots
                            .Where(s => s.ModelId == modelId && s.Year < year)
                            .MaxBy(s => s.Year);
                        if (snapshot == null)
                        {
                            Console.WriteLine($"Model {modelId}: no rankings before {year}");
                            continue;
                        }

                        // Model gets as many players of this type as the largest public list has
                        var ranked = siteDb.PlayerRank
                            .AsNoTracking()
                            .Where(r => r.ModelId == modelId
                                     && r.Year == snapshot.Year
                                     && r.Month == snapshot.Month
                                     && r.IsHitter == isHitter)
                            .OrderBy(r => r.RankWar)
                            .Select(r => new { r.MlbId, r.TrainingBias })
                            .AsEnumerable()
                            .Where(r => !IsIgnored(r.MlbId, data))
                            .Take(positionCount)
                            .ToList();

                        var ordered = ranked.Select(r => r.MlbId).ToList();
                        double trainingShare = ranked.Count == 0
                            ? 0
                            : ranked.Count(r => r.TrainingBias) / (double)ranked.Count;

                        string name = $"Model {modelId} ({snapshot.Year}-{snapshot.Month})";
                        series.Add(new Series(name, BuildPoints(ordered, isHitter, data, $"{name} {year} {type}"), trainingShare));
                    }

                    SavePlot(series, $"{year} {type}", Path.Combine(OUTPUT_FOLDER, $"{year}_{type}.png"));
                }
            }
        }

        private static Dictionary<(int MlbId, int ModelId, bool IsHitter), Outcome> LatestPostProspectWar(SiteDbContext siteDb)
        {
            // Keep only the most recent entry (lowest MonthsProjected) per player/model/isHitter
            var latest = new Dictionary<(int MlbId, int ModelId, bool IsHitter), (int MonthsProjected, Outcome Outcome)>();

            var rows = siteDb.PostProspectPlayerModel
                .AsNoTracking()
                .Select(r => new { r.MlbId, r.ModelId, r.IsHitter, r.MonthsProjected, r.War, r.WarAccumulated });

            foreach (var row in rows)
            {
                var key = (row.MlbId, row.ModelId, row.IsHitter);
                if (!latest.TryGetValue(key, out var existing) || row.MonthsProjected < existing.MonthsProjected)
                    latest[key] = (row.MonthsProjected, new Outcome(row.War, row.WarAccumulated));
            }

            return latest.ToDictionary(kv => kv.Key, kv => kv.Value.Outcome);
        }

        private static Dictionary<(int MlbId, int ModelId, bool IsHitter), float> LatestPlayerRankWar(SiteDbContext siteDb)
        {
            // Most recent prospect projection per player/model/isHitter, used when no post-prospect value exists
            var latest = new Dictionary<(int MlbId, int ModelId, bool IsHitter), (int Period, float War)>();

            var rows = siteDb.PlayerRank
                .AsNoTracking()
                .Select(r => new { r.MlbId, r.ModelId, r.IsHitter, r.Year, r.Month, r.War });

            foreach (var row in rows)
            {
                var key = (row.MlbId, row.ModelId, row.IsHitter);
                int period = row.Year * 12 + row.Month;
                if (!latest.TryGetValue(key, out var existing) || period > existing.Period)
                    latest[key] = (period, row.War);
            }

            return latest.ToDictionary(kv => kv.Key, kv => kv.Value.War);
        }

        private static Dictionary<(int MlbId, bool IsHitter), Outcome> LoadOutcomes(SiteDbContext siteDb)
        {
            // A prospect projection has nothing accumulated, so all of its WAR counts as projected
            var perModel = LatestPlayerRankWar(siteDb)
                .ToDictionary(kv => kv.Key, kv => new Outcome(kv.Value, 0));
            foreach (var (key, outcome) in LatestPostProspectWar(siteDb))
                perModel[key] = outcome;


            // Average across models so every player has a single outcome value
            return perModel
                .GroupBy(kv => (kv.Key.MlbId, kv.Key.IsHitter))
                .ToDictionary(
                    g => g.Key,
                    g => new Outcome(g.Average(kv => kv.Value.War), g.Average(kv => kv.Value.WarAccumulated)));
        }

        private static bool IsIgnored(int mlbId, ComparisonData data)
        {
            return data.CareerStatus.TryGetValue(mlbId, out var status) && status.IgnorePlayer != null;
        }

        private static List<RankPoint> BuildPoints(
            List<int> orderedIds,
            bool isHitter,
            ComparisonData data,
            string label)
        {
            var points = new List<RankPoint>();
            var missingOutcome = new List<int>();

            for (int i = 0; i < orderedIds.Count; i++)
            {
                int mlbId = orderedIds[i];
                if (data.Outcomes.TryGetValue((mlbId, isHitter), out var outcome))
                    points.Add(new RankPoint(mlbId, i + 1, outcome.War, outcome.WarAccumulated));
                else
                    missingOutcome.Add(mlbId);
            }

            if (missingOutcome.Count > 0)
                Console.WriteLine($"{label}: no outcome WAR for {missingOutcome.Count} players, excluded: {string.Join(", ", missingOutcome)}");

            return points;
        }

        private static void SavePlot(List<Series> series, string title, string path)
        {
            var plot = new Plot();
            var palette = new ScottPlot.Palettes.Category10();

            for (int i = 0; i < series.Count; i++)
            {
                if (series[i].Points.Count < 3)
                {
                    Console.WriteLine($"Skipping series, only {series[i].Points.Count} points: {title} {series[i].Name}");
                    continue;
                }
                AddSeries(plot, series[i], palette.GetColor(i));
            }

            plot.Title($"{title} | {DescribeSharedPlayers(series)}");
            plot.YLabel("WAR");
            plot.Axes.Right.Label.Text = "Cumulative WAR";
            plot.ShowLegend(Edge.Bottom);
            plot.SavePng(path, 1200, 800);
        }

        private static void AddSeries(Plot plot, Series series, ScottPlot.Color color)
        {
            // Points arrive in rank order from BuildPoints, so xs is ascending
            double[] xs = series.Points.Select(p => (double)p.Rank).ToArray();
            double[] ys = series.Points.Select(p => (double)p.War).ToArray();

            var scatter = plot.Add.Scatter(xs, ys);
            scatter.LineWidth = 0;
            scatter.MarkerSize = 5;
            scatter.Color = color;

            var regression = new ScottPlot.Statistics.LinearRegression(xs, ys);
            double r = Math.Sign(regression.Slope) * Math.Sqrt(regression.Rsquared);

            double totalWar = ys.Sum();
            double actualShare = totalWar == 0
                    ? 0
                    : series.Points.Sum(p => (double)p.WarAccumulated) / totalWar;
            string training = series.TrainingShare is double trainingShare
                    ? $", in training = {trainingShare:P0}"
                    : "";
            scatter.LegendText = $"{series.Name} (n = {series.Points.Count}, r = {r:0.000}, actual WAR = {actualShare:P0}{training})";

            var fit = plot.Add.Line(
                new Coordinates(xs.Min(), regression.GetValue(xs.Min())),
                new Coordinates(xs.Max(), regression.GetValue(xs.Max())));
            fit.LineWidth = 2;
            fit.MarkerSize = 0;
            fit.LineColor = color;
            fit.LinePattern = LinePattern.Dashed;

            double[] cumulative = new double[ys.Length];
            double running = 0;
            for (int i = 0; i < ys.Length; i++)
            {
                running += ys[i];
                cumulative[i] = running;
            }

            var cdf = plot.Add.Scatter(xs, cumulative);
            cdf.LineWidth = 2;
            cdf.MarkerSize = 0;
            cdf.Color = color;
            cdf.Axes.YAxis = plot.Axes.Right;
        }

        private static string DescribeSharedPlayers(List<Series> series)
        {
            var parts = new List<string>();

            for (int i = 0; i < series.Count; i++)
            {
                for (int j = i + 1; j < series.Count; j++)
                {
                    var first = series[i].Points.Select(p => p.MlbId).ToHashSet();
                    var second = series[j].Points.Select(p => p.MlbId).ToHashSet();

                    int larger = Math.Max(first.Count, second.Count);
                    if (larger == 0)
                        continue;

                    double shared = first.Intersect(second).Count() / (double)larger;
                    parts.Add($"{series[i].Name} / {series[j].Name}: {shared:P0}");
                }
            }

            return "Shared players: " + string.Join(", ", parts);
        }
    }
}
