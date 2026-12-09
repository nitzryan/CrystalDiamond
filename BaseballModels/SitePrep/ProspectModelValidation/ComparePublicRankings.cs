using Db;
using Microsoft.EntityFrameworkCore;
using ScottPlot;
using SiteDb;
using static Db.DbEnums;

namespace SitePrep.ProspectModelValidation
{
    internal class ComparePublicRankings
    {
        private const string OUTPUT_FOLDER = "PublicListComparisons";
        private const string PROSPECT_TYPE_FOLDER = "ProspectType";
        private const int POOLED_BEFORE_YEAR = 2022;

        private record ComparisonData(
            Dictionary<int, Player_CareerStatus> CareerStatus,
            Dictionary<int, ProspectType> ProspectTypes,
            Dictionary<(int MlbId, bool IsHitter), Outcome> Outcomes);

        private record Outcome(float War, float WarAccumulated);
        private record RankPoint(int Year, int MlbId, int Rank, float War, float WarAccumulated);
        private record Series(string Name, List<RankPoint> Points, double? TrainingShare);
        private record RankedList(string Name, bool IsModel, List<(int MlbId, bool TrainingBias)> Players);
        private record RankFit(double Intercept, double Slope);

        public static void PlotRankVsWar()
        {
            using SqliteDbContext db = new(Constants.DB_OPTIONS);
            using SiteDbContext siteDb = new(Constants.SITEDB_OPTIONS);

            var data = new ComparisonData(
                db.Player_CareerStatus.AsNoTracking().ToDictionary(s => s.MlbId),
                db.Model_Players.AsNoTracking().ToDictionary(p => p.MlbId, p => p.ProspectType),
                LoadOutcomes(siteDb));

            var publicRankings = db.ProspectRanking.AsNoTracking().ToList();
            var missingStatus = publicRankings.Where(r => !data.CareerStatus.ContainsKey(r.MlbId)).ToList();
            if (missingStatus.Count > 0)
                throw new InvalidOperationException("Public list players missing from Player_CareerStatus: "
                    + string.Join(", ", missingStatus.Select(r => $"{r.RankingSource} {r.Year} #{r.Rank} ({r.MlbId})")));

            // Ignored players never go through the model, so they're not expected in Model_Players
            var missingModelPlayer = publicRankings
                .Where(r => !IsIgnored(r.MlbId, data) && !data.ProspectTypes.ContainsKey(r.MlbId))
                .ToList();
            if (missingModelPlayer.Count > 0)
                throw new InvalidOperationException("Public list players missing from Model_Players: "
                    + string.Join(", ", missingModelPlayer.Select(r => $"{r.RankingSource} {r.Year} #{r.Rank} ({r.MlbId})")));

            var listYears = publicRankings.Select(r => r.Year).Distinct().Order().ToList();
            var sources = publicRankings.Select(r => r.RankingSource).Distinct().ToList();

            // Last month of each model/year, so each list year can use the final snapshot before it
            var snapshots = siteDb.PlayerRank
                .GroupBy(r => new { r.ModelId, r.Year })
                .Select(g => new { g.Key.ModelId, g.Key.Year, Month = g.Max(r => r.Month) })
                .ToList();
            var modelIds = snapshots.Select(s => s.ModelId).Distinct().Order().ToList();

            // null = all players together, then one group per prospect type
            var groups = new List<ProspectType?> { null };
            groups.AddRange(Enum.GetValues<ProspectType>().Cast<ProspectType?>());

            string typeFolder = Path.Combine(OUTPUT_FOLDER, PROSPECT_TYPE_FOLDER);
            Directory.CreateDirectory(typeFolder);

            var pooled = new List<(int Year, ProspectType? Group, bool IsHitter, Series Series)>();

            foreach (int year in listYears)
            {
                foreach (bool isHitter in new[] { true, false })
                {
                    string type = isHitter ? "Hitters" : "Pitchers";
                    var rankedLists = new List<RankedList>();

                    foreach (var source in sources)
                    {
                        var players = publicRankings
                            .Where(r => r.RankingSource == source && r.Year == year)
                            .OrderBy(r => r.Rank)
                            .Where(r => !IsIgnored(r.MlbId, data)
                                     && data.CareerStatus.TryGetValue(r.MlbId, out var s)
                                     && (isHitter ? s.IsHitter : s.IsPitcher))
                            .Select(r => (r.MlbId, TrainingBias: false))
                            .ToList();

                        rankedLists.Add(new RankedList(source.ToString(), false, players));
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

                        // Whole ranking for this type; BuildSeries cuts it to the size of the public list
                        var players = siteDb.PlayerRank
                            .AsNoTracking()
                            .Where(r => r.ModelId == modelId
                                     && r.Year == snapshot.Year
                                     && r.Month == snapshot.Month
                                     && r.IsHitter == isHitter)
                            .OrderBy(r => r.RankWar)
                            .Select(r => new { r.MlbId, r.TrainingBias })
                            .AsEnumerable()
                            .Where(r => !IsIgnored(r.MlbId, data))
                            .Select(r => (r.MlbId, r.TrainingBias))
                            .ToList();

                        rankedLists.Add(new RankedList($"Model {modelId}", true, players));
                    }

                    bool completeYear = rankedLists.Count == sources.Count + modelIds.Count
                        && rankedLists.All(l => l.Players.Count > 0);

                    foreach (var group in groups)
                    {
                        string folder = group == null ? OUTPUT_FOLDER : typeFolder;
                        string suffix = group == null ? "" : $"_{group}";
                        string title = group == null ? $"{year} {type}" : $"{year} {type} {group}";

                        var series = BuildSeries(rankedLists, group, year, isHitter, data, title);
                        SavePlot(series, title, Path.Combine(folder, $"{year}_{type}{suffix}.png"));

                        if (completeYear)
                            pooled.AddRange(series.Select(s => (year, group, isHitter, s)));
                    }
                }
            }

            // Pool the years before the cutoff for the combined plots and the rank -> expected WAR fit
            string period = POOLED_BEFORE_YEAR == int.MaxValue ? "all years" : $"lists before {POOLED_BEFORE_YEAR}";
            foreach (var pool in pooled.Where(p => p.Year < POOLED_BEFORE_YEAR).GroupBy(p => (p.Group, p.IsHitter)))
            {
                string type = pool.Key.IsHitter ? "Hitters" : "Pitchers";
                string folder = pool.Key.Group == null ? OUTPUT_FOLDER : typeFolder;
                string suffix = pool.Key.Group == null ? "" : $"_{pool.Key.Group}";
                string title = pool.Key.Group == null ? $"{type} | {period}" : $"{type} {pool.Key.Group} | {period}";

                var pooledSeries = pool
                    .GroupBy(p => p.Series.Name)
                    .Select(g => new Series(
                        g.Key,
                        g.SelectMany(p => p.Series.Points).ToList(),
                        PooledTrainingShare(g.Select(p => p.Series))))
                    .ToList();

                SaveFitPlot(pooledSeries, title, Path.Combine(folder, $"RankFit_{type}{suffix}.png"));
                SavePlot(pooledSeries, title, Path.Combine(folder, $"Combined_{type}{suffix}.png"), averageByRank: true);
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
            int year,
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
                    points.Add(new RankPoint(year, mlbId, i + 1, outcome.War, outcome.WarAccumulated));
                else
                    missingOutcome.Add(mlbId);
            }

            if (missingOutcome.Count > 0)
                Console.WriteLine($"{label}: no outcome WAR for {missingOutcome.Count} players, excluded: {string.Join(", ", missingOutcome)}");

            return points;
        }

        private static List<Series> BuildSeries(
            List<RankedList> rankedLists,
            ProspectType? group,
            int year,
            bool isHitter,
            ComparisonData data,
            string label)
        {
            // Restrict every list to the group (null = everyone), keeping its rank order
            var filtered = rankedLists
                .Select(l => l with
                {
                    Players = l.Players
                        .Where(p => group == null
                                 || (data.ProspectTypes.TryGetValue(p.MlbId, out var prospectType) && prospectType == group))
                        .ToList()
                })
                .ToList();

            // Models get as many players as the largest public list has in this group
            int positionCount = filtered
                .Where(l => !l.IsModel)
                .Select(l => l.Players.Count)
                .DefaultIfEmpty(0)
                .Max();

            var series = new List<Series>();
            foreach (var list in filtered)
            {
                var players = list.IsModel
                    ? list.Players.Take(positionCount).ToList()
                    : list.Players;

                double? trainingShare = null;
                if (list.IsModel && players.Count > 0)
                    trainingShare = players.Count(p => p.TrainingBias) / (double)players.Count;

                var points = BuildPoints(players.Select(p => p.MlbId).ToList(), year, isHitter, data, $"{list.Name} {label}");
                series.Add(new Series(list.Name, points, trainingShare));
            }

            return series;
        }

        private static RankFit FitRankToWar(List<RankPoint> points)
        {
            // Least squares on ln(rank), using every individual player rather than per-rank means
            double[] xs = points.Select(p => Math.Log(p.Rank)).ToArray();
            double[] ys = points.Select(p => (double)p.War).ToArray();

            var regression = new ScottPlot.Statistics.LinearRegression(xs, ys);
            return new RankFit(regression.Offset, regression.Slope);
        }

        private static double ExpectedWar(RankFit fit, double rank)
        {
            return fit.Intercept + fit.Slope * Math.Log(rank);
        }

        private static void SavePlot(List<Series> series, string title, string path, bool averageByRank = false)
        {
            var plot = new Plot();
            var palette = new ScottPlot.Palettes.Category10();
            int plotted = 0;

            for (int i = 0; i < series.Count; i++)
            {
                if (series[i].Points.Count < 3)
                {
                    Console.WriteLine($"Skipping series, only {series[i].Points.Count} points: {title} {series[i].Name}");
                    continue;
                }

                AddSeries(plot, series[i], palette.GetColor(i), averageByRank);
                plotted++;
            }

            if (plotted == 0)
                return;

            plot.Title($"{title} | {DescribeSharedPlayers(series)}");
            plot.YLabel("WAR");
            plot.Axes.Right.Label.Text = "Cumulative WAR";
            plot.ShowLegend(Edge.Bottom);
            plot.SavePng(path, 1200, 800);
        }

        private static void SaveFitPlot(List<Series> pooledSeries, string title, string path)
        {
            var plot = new Plot();
            var palette = new ScottPlot.Palettes.Category10();
            int plotted = 0;

            for (int i = 0; i < pooledSeries.Count; i++)
            {
                var points = pooledSeries[i].Points;
                if (points.Select(p => p.Rank).Distinct().Count() < 3)
                {
                    Console.WriteLine($"Skipping fit, too few ranks: {title} {pooledSeries[i].Name}");
                    continue;
                }

                var color = palette.GetColor(i);

                // Mean WAR at each rank across years, to judge the curve against
                var slots = AverageByRank(points);

                var means = plot.Add.Scatter(
                    slots.Select(s => s.Rank).ToArray(),
                    slots.Select(s => s.War).ToArray());
                means.LineWidth = 0;
                means.MarkerSize = 5;
                means.Color = color;

                var fit = FitRankToWar(points);
                double[] xs = Enumerable.Range(1, points.Max(p => p.Rank)).Select(x => (double)x).ToArray();
                double[] ys = xs.Select(x => ExpectedWar(fit, x)).ToArray();
                var curve = plot.Add.Scatter(xs, ys);
                curve.LineWidth = 2;
                curve.MarkerSize = 0;
                curve.Color = color;

                string sign = fit.Slope < 0 ? "-" : "+";
                double rSquared = FitRSquared(fit, slots);
                curve.LegendText = $"{pooledSeries[i].Name}: WAR = {fit.Intercept:0.00} {sign} {Math.Abs(fit.Slope):0.00} ln(rank) (R² = {rSquared:0.000}, n = {points.Count})";
                plotted++;
            }

            if (plotted == 0)
                return;

            plot.Title($"{title} | mean WAR by rank");
            plot.XLabel("Positional rank");
            plot.YLabel("WAR");
            plot.ShowLegend(Edge.Bottom);
            plot.SavePng(path, 1200, 800);
        }

        private static void AddSeries(Plot plot, Series series, ScottPlot.Color color, bool averageByRank)
        {
            // Yearly plots show every player (already in rank order); pooled plots show the mean WAR at each rank
            var display = averageByRank
                ? AverageByRank(series.Points).Select(m => (m.Rank, m.War)).ToList()
                : series.Points.Select(p => (Rank: (double)p.Rank, War: (double)p.War)).ToList();
            double[] xs = display.Select(d => d.Rank).ToArray();
            double[] ys = display.Select(d => d.War).ToArray();

            var scatter = plot.Add.Scatter(xs, ys);
            scatter.LineWidth = 0;
            scatter.MarkerSize = 5;
            scatter.Color = color;

            var regression = new ScottPlot.Statistics.LinearRegression(xs, ys);
            double r = Math.Sign(regression.Slope) * Math.Sqrt(regression.Rsquared);

            double totalWar = series.Points.Sum(p => (double)p.War);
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

            double[] cdfXs = new double[ys.Length + 1];
            double[] cumulative = new double[ys.Length + 1];
            double running = 0;
            for (int i = 0; i < ys.Length; i++)
            {
                running += ys[i];
                cdfXs[i + 1] = xs[i];
                cumulative[i + 1] = running;
            }

            var cdf = plot.Add.Scatter(cdfXs, cumulative);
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
                    var first = series[i].Points.Select(p => (p.Year, p.MlbId)).ToHashSet();
                    var second = series[j].Points.Select(p => (p.Year, p.MlbId)).ToHashSet();

                    int larger = Math.Max(first.Count, second.Count);
                    if (larger == 0)
                        continue;

                    var sharedIds = first.Intersect(second).ToHashSet();
                    double shared = sharedIds.Count / (double)larger;

                    // Outcome WAR is identical for a player in every series, so either series can supply it
                    double sharedWar = series[i].Points
                        .Where(p => second.Contains((p.Year, p.MlbId)))
                        .Sum(p => (double)p.War);

                    double largerWar = Math.Max(
                        series[i].Points.Sum(p => (double)p.War),
                        series[j].Points.Sum(p => (double)p.War));
                    double sharedWarShare = largerWar == 0 ? 0 : sharedWar / largerWar;

                    parts.Add($"{series[i].Name} / {series[j].Name}: {shared:P0} of players, {sharedWarShare:P0} of WAR");
                }
            }

            return "Shared: " + string.Join(", ", parts);
        }

        private static List<(double Rank, double War, int Count)> AverageByRank(List<RankPoint> points)
        {
            return points
                .GroupBy(p => p.Rank)
                .OrderBy(g => g.Key)
                .Select(g => (Rank: (double)g.Key, War: g.Average(p => (double)p.War), Count: g.Count()))
                .ToList();
        }

        private static double FitRSquared(RankFit fit, List<(double Rank, double War, int Count)> rankMeans)
        {
            // Measured against the rank averages, each weighted by its player count to match how the fit was made
            double totalCount = rankMeans.Sum(m => m.Count);
            double grandMean = rankMeans.Sum(m => m.War * m.Count) / totalCount;

            double residual = rankMeans.Sum(m => m.Count * Math.Pow(m.War - ExpectedWar(fit, m.Rank), 2));
            double variance = rankMeans.Sum(m => m.Count * Math.Pow(m.War - grandMean, 2));

            return variance == 0 ? 0 : 1 - residual / variance;
        }

        private static double? PooledTrainingShare(IEnumerable<Series> yearlySeries)
        {
            // Weight each year's share by its player count
            var withShare = yearlySeries
                .Where(s => s.TrainingShare != null && s.Points.Count > 0)
                .ToList();
            if (withShare.Count == 0)
                return null;

            return withShare.Sum(s => s.TrainingShare!.Value * s.Points.Count) / withShare.Sum(s => s.Points.Count);
        }
    }
}
