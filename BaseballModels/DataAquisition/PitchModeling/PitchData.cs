using Db;
using EFCore.BulkExtensions;
using Microsoft.EntityFrameworkCore;
using ShellProgressBar;
using System.Text.Json;
using static Db.DbEnums;

namespace DataAquisition.PitchModeling
{
    internal partial class PitchData
    {
        private const int NUM_THREADS = 512; // If need to get to old MiLB data, bump up really high since data is cold on db server
        private static int progress_bar_thread = 0;
        private static List<int> thread_counts = [.. Enumerable.Repeat(0, NUM_THREADS)];
        private const int GAMES_TO_DROP_INDEXES = 10000;

        private const string PBP_LOG_DIRECTORY = Constants.DATA_AQ_DIRECTORY + "/Logs/Statcast/";
        private static int failed_games = 0;

        private static async Task<List<GameData>> GetPBPThreadFunction(IEnumerable<int> gameIds, Dictionary<int, int> scheduledInnings, int thread_idx, ProgressBar progressBar, int totalCount)
        {
            HttpClient httpClient = new();
            using SqliteDbContext db = new(Constants.DB_OPTIONS);
            List<GameData> games = new();
            IProgress<float> progress = progressBar.AsProgress<float>();

            foreach (int gameId in gameIds)
            {
                try
                {
                    games.Add(await GetPlayByPlayAsync(gameId, scheduledInnings[gameId], httpClient, db));
                }
                catch (Exception e)
                {
                    Interlocked.Increment(ref failed_games);
                    File.WriteAllText(PBP_LOG_DIRECTORY + $"GetStatcast_{gameId}.txt", e.Message + "\n\n" + e.InnerException + "\n\n" + e.StackTrace);
                }

                thread_counts[thread_idx]++; // Allows for tracking progress

                if (thread_idx == progress_bar_thread) // Only update from single thread
                {
                    int count = thread_counts.Sum();
                    progress.Report(Convert.ToSingle(count) / totalCount);
                }
            }

            return games;
        }

        private static PitchPaResult GetResult(JsonElement resultElement)
        {
            string? eventType = resultElement.GetProperty("type").GetString();
            if (eventType != "atBat")
                throw new Exception("Unexpected Event Type: " + eventType);

            // If game just ended, will not have event
            if (!resultElement.TryGetProperty("event", out var eventElement))
            {
                return PitchPaResult.Other;
            }
            string? eventString = eventElement.GetString();

            switch(eventString)
            {
                case "Strikeout":
                case "Strikeout Double Play":
                case "Strikeout Triple Play":
                    return PitchPaResult.Strikeout | PitchPaResult.Out;
                case "Groundout":
                case "Forceout":
                case "Fielders Choice":
                case "Fielders Choice Out":
                    return PitchPaResult.Groundout | PitchPaResult.Out;
                case "Flyout":
                case "Pop Out":
                case "Lineout":
                case "Sac Fly":
                case "Double Play":
                case "Triple Play":
                case "Sac Fly Double Play":
                    return PitchPaResult.Flyout | PitchPaResult.Out;
                case "Grounded Into DP":
                    return PitchPaResult.Groundout | PitchPaResult.GIDP | PitchPaResult.Out;
                case "Walk":
                    return PitchPaResult.BB;
                case "Hit By Pitch":
                    return PitchPaResult.HBP;
                case "Single":
                    return PitchPaResult.Hit1B;
                case "Double":
                    return PitchPaResult.Hit2B;
                case "Triple":
                    return PitchPaResult.Hit3B;
                case "Home Run":
                    return PitchPaResult.HitHR;

                case "Field Error":
                case "Error":
                    return PitchPaResult.Error;

                case "Intent Walk":
                case "Sac Bunt":
                case "Sac Bunt Double Play":
                case "Bunt Groundout":
                case "Bunt Pop Out":
                case "Bunt Lineout":
                case "Caught Stealing 2B":
                case "Caught Stealing 3B":
                case "Caught Stealing Home":
                case "Catcher Interference":
                case "Pickoff Caught Stealing 2B":
                case "Pickoff Caught Stealing 3B":
                case "Pickoff Caught Stealing Home":
                case "Pickoff 1B":
                case "Pickoff 2B":
                case "Pickoff 3B":
                case "Stolen Base 2B":
                case "Stolen Base 3B":
                case "Stolen Base Home":
                case "Runner Out":
                case "Wild Pitch":
                case "Pitching Substitution": // Bug on MLBAPI's end, but it has 0 pitch events so fine
                case "Runner Double Play":
                case "Balk":
                case "Pickoff Error 1B":
                case "Pickoff Error 2B":
                case "Pickoff Error 3B":
                case "Field Out":
                case "Batter Out":
                case "Ejection":
                case "Defensive Indiff":
                case "Passed Ball":
                case "Defensive Sub":
                case "Offensive Substitution":
                case "Injury":
                case "Other Advance":
                case "Defensive Switch":
                case "Cs Double Play":
                case "CS Double Play":
                case "Game Advisory":
                case "Official Scorer Ruling Pending":
                    return PitchPaResult.Other;

                default:
                    throw new Exception("Unexpected Event: " + eventString);
            }
        }

        private static PitchScenario GetScenario(int balls, int strikes, int outs, BaseOccupancy occupancy, bool batIsR, bool pitIsR)
        {
            PitchScenario scenario = PitchScenario.All;

            // Count
            if (balls > strikes)
                scenario = PitchScenario.BehindCount;
            else if (balls < strikes)
                scenario = PitchScenario.AheadCount;
            else
                scenario = PitchScenario.EvenCount;

            // Handedness
            if (batIsR == pitIsR)
                scenario |= PitchScenario.SameSide;
            else
                scenario |= PitchScenario.OppSide;

            // Two Strikes
            if (strikes == 2)
                scenario |= PitchScenario.TwoStrikes;
            else
                scenario |= PitchScenario.NotTwoStrikes;

            // Double Play
            if (outs < 2 && occupancy.HasFlag(BaseOccupancy.B1))
                scenario |= PitchScenario.DoublePlayOpp;
            else
                scenario |= PitchScenario.NonDoublePlayOpp;

            return scenario;
        }

        private static PitchOutcome GetPitchResult(JsonElement pitchEvent, int strikes)
        {
            var details = pitchEvent.GetProperty("details");
            if (pitchEvent.GetProperty("type").GetString() == "no_pitch")
            {
                return details.GetProperty("isBall").GetBoolean()
                    ? new PitchOutcome(PitchResult.Ball, false, false, PitchType.AutomaticBall)
                    : new PitchOutcome(PitchResult.CalledStrike, false, false, PitchType.AutomaticStrike);
            }

            string? code = details.GetProperty("code").GetString();

            bool hadSwing = true;
            bool hadContact = true;
            PitchResult pitchResult;
            PitchType? specialType = null;

            switch (code)
            {
                case "C":
                case "K":
                    pitchResult = PitchResult.CalledStrike;
                    hadSwing = false;
                    hadContact = false;
                    break;
                case "T":
                case "S":
                case "M":
                case "W":
                case "O":
                    pitchResult = PitchResult.SwingingStrike;
                    hadContact = false;
                    break;
                case "B":
                case "*B":
                    pitchResult = PitchResult.Ball;
                    hadSwing = false;
                    hadContact = false;
                    break;
                case "H":
                    pitchResult = PitchResult.HBP;
                    hadSwing = false;
                    hadContact = false;
                    break;
                case "L" when strikes == 2: // Foul bunt for strike three
                    pitchResult = PitchResult.SwingingStrike;
                    hadContact = false;
                    break;
                case "F":
                case "L":
                    pitchResult = PitchResult.Foul;
                    break;
                
                case "D":
                case "X":
                case "E":
                    pitchResult = PitchResult.InPlay;
                    break;
                case "Z":
                case "Y":
                case "J":
                    pitchResult = PitchResult.InPlay;
                    specialType = PitchType.Pitchout;
                    break;
                case "P":
                    pitchResult = PitchResult.Ball;
                    hadSwing = false;
                    hadContact = false;
                    specialType = PitchType.Pitchout;
                    break;
                case "Q":
                    pitchResult = PitchResult.SwingingStrike;
                    hadContact = false;
                    specialType = PitchType.Pitchout;
                break;
                case "R":
                    pitchResult = PitchResult.Foul;
                    specialType = PitchType.Pitchout;
                    break;
                case "I":
                    pitchResult = PitchResult.Ball;
                    hadSwing = false;
                    hadContact = false;
                    specialType = PitchType.IntentBall;
                    break;
                case "V":
                    pitchResult = PitchResult.Ball;
                    hadSwing = false;
                    hadContact = false;
                    specialType = PitchType.AutomaticBall;
                    break;
                default:
                    throw new Exception($"Unexpected code found: {code}");
            }

            return new PitchOutcome(pitchResult, hadSwing, hadContact, specialType);
        }

        private static int JsonElementToBaseInt(JsonElement b)
        {
            if (b.ValueKind == JsonValueKind.Null)
                return -1;

            string b_string = b.ToString();
            if (b_string == "1B")
                return 0;
            if (b_string == "2B")
                return 1;
            if (b_string == "3B")
                return 2;
            if (b_string == "score" || b_string == "4B")
                return 3;

            if (b_string == "0B") // Not sure, definately not coded correctly
                return -1;

            throw new Exception("JsonElementToBaseInt did not find a proper base");
        }

        private static (float?, float?, float?, float?, float?) GetHitData(JsonElement pitchElement)
        {
            if (pitchElement.TryGetProperty("hitData", out var hitData) && hitData.TryGetProperty("launchSpeed", out var launchElement))
            {
                float? launchSpeed = GetPropertyIfExistsFloat(hitData, "launchSpeed");
                float? launchAngle = GetPropertyIfExistsFloat(hitData, "launchAngle");
                float? totalDistance = GetPropertyIfExistsFloat(hitData, "totalDistance");

                JsonElement coord = hitData.GetProperty("coordinates");
                float? coordX = GetPropertyIfExistsFloat(coord, "coordX");
                float? coordY = GetPropertyIfExistsFloat(coord, "coordY");

                return (launchSpeed, launchAngle, totalDistance, coordX, coordY);
            }
            return (null, null, null, null, null);
        }

        private static int? GetPropertyIfExists(JsonElement element, string property)
        {
            if (element.TryGetProperty(property, out var propertyElement))
                return propertyElement.GetInt32();
            return null;
        }

        private static float? GetPropertyIfExistsFloat(JsonElement element, string property)
        {
            if (element.TryGetProperty(property, out var propertyElement))
                return (float)propertyElement.GetDouble();
            return null;
        }

        private static async Task<GameData> GetPlayByPlayAsync(int gameId, int scheduledInnings, HttpClient httpClient, SqliteDbContext db)
        {
            var date = db.Player_Hitter_GameLog.Where(f => f.GameId == gameId).Select(f => new { f.Year, f.Month, f.LeagueId, f.LevelId }).First();

            HttpResponseMessage response = await httpClient.GetAsync($"https://statsapi.mlb.com/api/v1/game/{gameId}/playByPlay");
            if (response.StatusCode != System.Net.HttpStatusCode.OK)
            {
                throw new Exception($"Getting Game log for id={gameId}: {response.StatusCode}");
            }

            string responseBody = await response.Content.ReadAsStringAsync();
            JsonDocument json = JsonDocument.Parse(responseBody);
            var allPlaysArray = json.RootElement.GetProperty("allPlays").EnumerateArray();

            GameInfo game = new(gameId, date.Year, date.Month, date.LeagueId, date.LevelId, scheduledInnings);
            List<HalfInning> halfInningRows = new();
            List<StateChange> changes = new();

            var halfInnings = json.RootElement.GetProperty("allPlays")
                .EnumerateArray()
                .Select((play, paId) => (Play: play, PaId: paId))
                .GroupBy(f => (
                    Inning: f.Play.GetProperty("about").GetProperty("inning").GetInt32(),
                    IsTop: f.Play.GetProperty("about").GetProperty("isTopInning").GetBoolean()))
                .ToList();

            for (int i = 0; i < halfInnings.Count; i++)
            {
                bool isLastHalfInning = i == (halfInnings.Count - 1);
                var(row, halfInningChanges) = ParseHalfInning(game, [.. halfInnings[i]], isLastHalfInning);
                halfInningRows.Add(row);
                changes.AddRange(halfInningChanges);
            }

            return BuildGameData(game, halfInningRows, changes);
        }

        public static async Task<bool> Update(int year, bool createIndex)
        {
            try
            {
                using SqliteDbContext db = new(Constants.DB_OPTIONS);
                failed_games = 0;

                var alreadyLoggedStatcast = db.PitchStatcast.Where(f => f.Year == year).Select(f => f.GameId).Distinct().ToList().Order();
                var alreadyLoggedNonStatcast = db.PitchNonStatcast.Where(f => f.Year == year).Select(f => f.GameId).Distinct().ToList().Order();
                var gameIds = db.Player_Hitter_GameLog.Where(f => f.Year == year && !alreadyLoggedStatcast.Contains(f.GameId) && !alreadyLoggedNonStatcast.Contains(f.GameId)).Select(f => f.GameId).Distinct().ToList();

                if (gameIds.Any())
                {
                    // Remove any partially stale data, can only fully write a game
                    db.PitchStatcast
                        .Where(f => gameIds.Contains(f.GameId))
                        .ExecuteDelete();
                    db.PitchNonStatcast
                        .Where(f => gameIds.Contains(f.GameId))
                        .ExecuteDelete();
                    db.HalfInning
                        .Where(f => gameIds.Contains(f.GameId))
                        .ExecuteDelete();
                    db.GameEvent
                        .Where(f => gameIds.Contains(f.GameId))
                        .ExecuteDelete();


                    // Drop indexes to speed up inserts
                    bool updateIndices = gameIds.Count() > GAMES_TO_DROP_INDEXES;
                    if (updateIndices)
                    {
                        // Drop indexes to speedup insertion
                        List<string> indexNames = ["idx_PitchStatcastPitcher", "idx_PitchStatcastHitter", "idx_PitchStatcastYearMonth", "idx_PitchNonStatcastPitcher", "idx_PitchNonStatcastHitter", "idx_PitchNonStatcastYearMonth", "idx_PitchStatcastGamePa"];
                        foreach (var name in indexNames)
                        {
                            try
                            {
                                #pragma warning disable EF1002 // No possible SQL injection, name is compile-time
                                db.Database.ExecuteSqlRaw($"DROP INDEX {name};");
                                #pragma warning restore EF1002
                            }
                            catch (Exception)
                            {
                                // Index doesn't exist, so fine
                            }
                        }
                    }

                    List<int> levelIds = db.Player_Hitter_YearAdvanced.Select(f => f.LevelId).Distinct().ToList();
                    // Legacy value MLB API contains
                    levelIds.Add(5442);
                    
                    Dictionary<int, int> scheduledInnings = GetScheduledInnings(levelIds, year);

                    // Split ids into groups for tasks
                    int j = 0;
                    IEnumerable<IEnumerable<int>> id_partitions = from item in gameIds
                                                                  group item by j++ % NUM_THREADS into part
                                                                  select part.AsEnumerable();

                    progress_bar_thread = 0;
                    thread_counts = [.. Enumerable.Repeat(0, NUM_THREADS)];
                    List<Task<List<GameData>>> tasks = new(NUM_THREADS);

                    // Use transaction to speed up insert
                    await using var transaction = await db.Database.BeginTransactionAsync();
                    {
                        try
                        {
                            // Get data
                            using (ProgressBar progressBar = new(gameIds.Count(), $"Generating Statcast Data for {year}"))
                            {
                                // Send out gameIds for threads to collect data
                                for (int i = 0; i < NUM_THREADS; i++)
                                {
                                    if (i >= id_partitions.Count())
                                        break;
                                    int idx = i;
                                    Task<List<GameData>> task = GetPBPThreadFunction(id_partitions.ElementAt(i), scheduledInnings, idx, progressBar, gameIds.Count);
                                    tasks.Add(task);
                                }

                                // Collect data from threads, insert to db
                                List<GameData> games = new();
                                foreach (var task in tasks)
                                {
                                    games.AddRange(await task);
                                    progress_bar_thread++;
                                }

                                // Need to wait until all threads are done to start inserting to prevent locking the db
                                await db.BulkInsertAsync(games.SelectMany(f => f.Statcast).ToList());
                                await db.BulkInsertAsync(games.SelectMany(f => f.NonStatcast).ToList());
                                await db.BulkInsertAsync(games.SelectMany(f => f.HalfInnings).ToList());
                                await db.BulkInsertAsync(games.SelectMany(f => f.Events).ToList());

                                progressBar.Tick(gameIds.Count());
                            }

                            await transaction.CommitAsync();

                            if (failed_games > 0)
                                Console.WriteLine($"{failed_games} games failed and were logged to {PBP_LOG_DIRECTORY}");
                        }
                        catch (Exception)
                        {
                            await transaction.RollbackAsync();
                            throw;
                        }
                    }
                }

                if (createIndex)
                {
                    int count = db.Database.SqlQueryRaw<int>("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='idx_PitchStatcastPitcher'").ToArray()[0];
                    if (count == 0)
                    {
                        try
                        {
                            // Restore indexes
                            db.Database.ExecuteSql($"CREATE INDEX idx_PitchStatcastPitcher ON PitchStatcast(PitcherId, Year, Month, LevelId, LeagueId);");
                            db.Database.ExecuteSql($"CREATE INDEX idx_PitchStatcastHitter ON PitchStatcast(HitterId, Year, Month, LevelId, LeagueId);");
                            db.Database.ExecuteSql($"CREATE INDEX idx_PitchStatcastYearMonth ON PitchStatcast(Year, Month, LevelId, vStart, BreakAngle, BreakInduced, BreakHorizontal, Extension, pX, pZ, ZoneTop, ZoneBot);");
                            db.Database.ExecuteSql($"CREATE INDEX idx_PitchNonStatcastPitcher ON PitchNonStatcast(PitcherId, Year, Month, LevelId, LeagueId);");
                            db.Database.ExecuteSql($"CREATE INDEX idx_PitchNonStatcastHitter ON PitchNonStatcast(HitterId, Year, Month, LevelId, LeagueId);");
                            db.Database.ExecuteSql($"CREATE INDEX idx_PitchNonStatcastYearMonth ON PitchNonStatcast(Year, Month, LevelId, LeagueId);");
                            db.Database.ExecuteSql($"CREATE INDEX idx_PitchStatcastGamePa ON PitchStatcast(GameId, PaId);");
                        }
                        catch (Exception)
                        {
                            // Fails if they already exist, which means they don't need to be created
                        }
                    }
                }

                return true;
            }
            catch (Exception e)
            {
                Console.WriteLine("Error in GetPlayByPlay");
                Utilities.LogException(e);
                return false;
            }
        }
    }
}
