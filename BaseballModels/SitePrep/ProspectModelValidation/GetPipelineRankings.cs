using Db;
using HtmlAgilityPack;
using Microsoft.EntityFrameworkCore;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Playwright;
using static Db.DbEnums;

namespace SitePrep.ProspectModelValidation
{
    internal class GetPipelineRankings
    {
        private const int START_YEAR = 2016;
        private const int EXPECTED_ROWS = 100;
        private const int MAX_LOAD_MORE_ATTEMPTS = 2;
        private static readonly Regex HEADSHOT_ID_REGEX = new(@"headshots/current/60x60/(\d+)\.png", RegexOptions.Compiled);
        private static readonly HashSet<string> NAME_SUFFIXES = new() { "jr", "sr", "ii", "iii", "iv" };
        private const RankingSourceType SOURCE = RankingSourceType.MlbPipeline;

        private static readonly Dictionary<(int Year, int Rank), int> MANUAL_OVERRIDES = new()
        {
            {(2016, 55),  622097},
            {(2016, 32),  621433},
            {(2019, 74),  663531},
            {(2022, 95),  669304},
            {(2023, 96),  691267}
        };

        private record PipelineRow(
                int Year,
                int Rank,
                string Name,
                int? MlbId,
                string Position,
                string Bats,
                string Throws,
                int Age);

        private record NameEntry(Player Player, string Key, HashSet<string> Tokens);

        public static async Task<bool> Get(int endYear, bool forceRefresh = false)
        {
            using SqliteDbContext db = new(Constants.DB_OPTIONS);

            if (forceRefresh)
            {
                db.ProspectRanking
                    .Where(r => r.RankingSource == SOURCE)
                    .ExecuteDelete();
            }

            var existingYears = db.ProspectRanking
                        .Where(r => r.RankingSource == SOURCE)
                        .Select(r => r.Year)
                        .Distinct()
                        .ToHashSet();
            var yearsToFetch = Enumerable.Range(START_YEAR, endYear - START_YEAR + 1)
                        .Where(y => !existingYears.Contains(y))
                        .ToList();
            if (yearsToFetch.Count == 0)
                    return true;
            
            var playerDict = db.Player
                .AsNoTracking()
                .ToDictionary(f => f.MlbId,
                              f => f);

            var nameEntries = playerDict.Values
                        .Select(BuildNameEntry)
                        .ToList();
            int totalRows = 0;
            int matchedRows = 0;

            using var playwright = await Playwright.CreateAsync();
            await using var browser = await playwright.Chromium.LaunchAsync(new() { Headless = true });
            var page = await browser.NewPageAsync();

            List<Player> pipelineRows = [];

            foreach (int year in yearsToFetch)
            {
                var html = await GetFullListHtml(page, year);

                var doc = new HtmlDocument();
                doc.LoadHtml(html);

                var yearRankings = new List<ProspectRanking>();
                int rowIndex = 0;
                var rows = doc.DocumentNode.SelectNodes("//table//tbody//tr");

                if (rows == null || rows.Count != EXPECTED_ROWS)
                    Console.WriteLine($"Warning: {year} loaded {rows?.Count ?? 0} rows, expected {EXPECTED_ROWS}");
                if (rows == null)
                    continue;
                
                foreach (var row in rows)
                {
                    rowIndex++;
                    totalRows++;

                    var pipelineRow = ParseRow(row, year, rowIndex);
                    var (candidates, usedLooseName) = FindCandidates(pipelineRow, playerDict, nameEntries);

                    // Double-check headshot ids against the name path
                    if (pipelineRow.MlbId != null && candidates.Count == 1)
                    {
                        var (nameCandidates, _) = FindCandidates(pipelineRow with { MlbId = null }, playerDict, nameEntries);
                        if (nameCandidates.Count != 1 || nameCandidates[0].MlbId != candidates[0].MlbId)
                        {
                            string found = nameCandidates.Count == 0 ? "none" : string.Join(", ", nameCandidates.Select(c => c.MlbId));
                            Console.WriteLine($"Headshot check failed (headshot id kept): {Describe(pipelineRow)} | Name path found: {found}");
                        }
                    }

                    if (MANUAL_OVERRIDES.TryGetValue((pipelineRow.Year, pipelineRow.Rank), out int overrideId))
                    {
                        string automatic = candidates.Count == 0 ? "none" : string.Join(", ", candidates.Select(c => c.MlbId));
                        Console.WriteLine($"[OVERRIDDEN with mlbId {overrideId}] Automatic candidates: {automatic} | {Describe(pipelineRow)}");
                        candidates = playerDict.TryGetValue(overrideId, out var overridePlayer)
                            ? new List<Player> { overridePlayer }
                            : new List<Player>();
                        usedLooseName = false;
                    }

                    if (candidates.Count == 0)
                    {
                        Console.WriteLine($"No player: {Describe(pipelineRow)}");
                    }
                    else if (candidates.Count > 1)
                    {
                        Console.WriteLine($"Multiple players: {Describe(pipelineRow)} | Candidates: {string.Join(", ", candidates.Select(c => c.MlbId))}");
                    }
                    else
                    {
                        matchedRows++;
                        yearRankings.Add(new ProspectRanking
                        {
                            RankingSource = SOURCE,
                            Year = year,
                            Rank = pipelineRow.Rank,
                            MlbId = candidates[0].MlbId,
                        });

                        if (usedLooseName)
                        {
                            var match = candidates[0];
                            Console.WriteLine($"Loose name match (verify): {Describe(pipelineRow)} | Matched: {match.UseFirstName} {match.UseLastName} ({match.MlbId})");
                        }
                        else
                        {
                            pipelineRows.Add(candidates[0]);
                        }
                    }
                }

                db.ProspectRanking.AddRange(yearRankings);
                db.SaveChanges();
            }

            Console.WriteLine($"Matched {matchedRows} of {totalRows} pipeline rows");
            return true;
        }

        private static async Task<string> GetFullListHtml(IPage page, int year)
        {
            await page.GotoAsync(
                $"https://www.mlb.com/milb/prospects/{year}/top100/",
                new() { WaitUntil = WaitUntilState.DOMContentLoaded });

            var rows = page.Locator("table tbody tr");
            await rows.First.WaitForAsync();

            var loadMore = page.Locator("button.load-more__button").First;

            for (int attempt = 0; attempt < MAX_LOAD_MORE_ATTEMPTS; attempt++)
            {
                int before = await rows.CountAsync();
                if (before >= EXPECTED_ROWS)
                    break;

                try
                {
                    // Dispatching the event directly avoids cookie banners/overlays intercepting a real click
                    await loadMore.DispatchEventAsync("click", null, new() { Timeout = 5000 });
                    await page.WaitForFunctionAsync(
                        "before => document.querySelectorAll('table tbody tr').length > before",
                        before,
                        new() { Timeout = 5000 });
                }
                catch (TimeoutException)
                {
                    // Button not attached yet, or the click landed before the page's scripts were ready; retry
                }
            }

            return await page.ContentAsync();
        }

        private static PipelineRow ParseRow(HtmlNode row, int year, int rowIndex)
        {
            // Players with a real headshot expose their mlbId in the image URL; generic images won't match
            var imgNode = row.SelectSingleNode("td[2]//img");
            var idMatch = imgNode == null
                ? Match.Empty
                : HEADSHOT_ID_REGEX.Match(imgNode.OuterHtml);

            int? mlbId = idMatch.Success ? int.Parse(idMatch.Groups[1].Value) : (int?)null;
            int rank = int.TryParse(CellText(row, 1), out int parsedRank) ? parsedRank : rowIndex;
            int age = int.TryParse(CellText(row, 6), out int parsedAge) ? parsedAge : throw new Exception($"Invalid age for {mlbId}");

            return new PipelineRow(
                Year: year,
                Rank: rank,
                Name: CellText(row, 2),
                MlbId: mlbId,
                Position: CellText(row, 3),
                Bats: CellText(row, 7),
                Throws: CellText(row, 8),
                Age: age);
        }

        private static string CellText(HtmlNode row, int column)
        {
            var cell = row.SelectSingleNode($"td[{column}]");
            if (cell == null)
                return "";

            // Decode entities (accents/apostrophes are often encoded) and collapse whitespace
            var text = HtmlEntity.DeEntitize(cell.InnerText);
            return Regex.Replace(text, @"\s+", " ").Trim();
        }

        private static string[] TokenizeName(string name)
        {
            var sb = new StringBuilder();

            // FormD splits accented letters into base letter + combining mark, so the marks can be dropped
            foreach (char c in name.Normalize(NormalizationForm.FormD))
            {
                if (char.IsLetter(c))
                    sb.Append(char.ToLowerInvariant(c));
                else if (char.IsWhiteSpace(c) || c == '-')
                    sb.Append(' ');
                // Everything else (combining marks, periods, apostrophes, commas) is dropped
            }

            var tokens = sb.ToString()
                .Split(' ', StringSplitOptions.RemoveEmptyEntries)
                .ToList();

            while (tokens.Count > 1 && NAME_SUFFIXES.Contains(tokens[^1]))
                tokens.RemoveAt(tokens.Count - 1);

            return tokens.ToArray();
        }

        private static NameEntry BuildNameEntry(Player player)
        {
            var tokens = TokenizeName($"{player.UseFirstName} {player.UseLastName}");
            return new NameEntry(player, string.Concat(tokens), tokens.ToHashSet());
        }

        private static (List<Player> Candidates, bool UsedLooseName) FindCandidates(
    PipelineRow row,
    Dictionary<int, Player> playerDict,
    List<NameEntry> nameEntries)
        {
            // Headshot gives the id directly, so nothing needs to be inferred
            if (row.MlbId is int mlbId)
            {
                return playerDict.TryGetValue(mlbId, out var player)
                    ? (new List<Player> { player }, false)
                    : (new List<Player>(), false);
            }

            var tokens = TokenizeName(row.Name);
            var key = string.Concat(tokens);

            // Tier 1: full name identical after normalization (spacing ignored)
            var exact = nameEntries
                .Where(e => e.Key == key && AttributesMatch(row, e.Player))
                .Select(e => e.Player)
                .ToList();
            if (exact.Count > 0)
                return (exact, false);

            // Tier 2: one name is contained in the other (second surnames, middle names)
            var tokenSet = tokens.ToHashSet();
            var loose = nameEntries
                .Where(e => IsLooseNameMatch(tokenSet, e.Tokens) && AttributesMatch(row, e.Player))
                .Select(e => e.Player)
                .ToList();
            return (loose, true);
        }

        private static bool IsLooseNameMatch(HashSet<string> pipelineTokens, HashSet<string> dbTokens)
        {
            // Require at least two tokens on each side so a lone surname can't match
            if (pipelineTokens.Count < 2 || dbTokens.Count < 2)
                return false;

            return pipelineTokens.IsSubsetOf(dbTokens) || dbTokens.IsSubsetOf(pipelineTokens);
        }

        private static bool AttributesMatch(PipelineRow row, Player player)
        {
            if (ToDbPosition(row.Position) != player.Position)
                return false;

            if (!string.Equals(row.Bats, player.Bats, StringComparison.OrdinalIgnoreCase))
                return false;

            if (!string.Equals(row.Throws, player.Throws, StringComparison.OrdinalIgnoreCase))
                return false;

            return Math.Abs(CurrentAge(player) - row.Age) <= 1;
        }

        private static string ToDbPosition(string pipelinePosition)
        {
            var position = pipelinePosition.ToUpperInvariant();
            if (position == "TWP")
                return "TWP";

            return position.Contains('P') ? "P" : "H";
        }

        private static int CurrentAge(Player player)
        {
            var today = DateTime.Today;
            int age = today.Year - player.BirthYear;

            bool birthdayPassed = today.Month > player.BirthMonth
                || (today.Month == player.BirthMonth && today.Day >= player.BirthDate);
            if (!birthdayPassed)
                age--;

            return age;
        }

        private static string Describe(PipelineRow row)
        {
            string mlbId = row.MlbId?.ToString() ?? "none";
            return $"{row.Year} #{row.Rank} | Name: {row.Name} | Image MlbId: {mlbId} | Pos: {row.Position} | Bats: {row.Bats} | Throws: {row.Throws} | Age: {row.Age}";
        }
    }
}
