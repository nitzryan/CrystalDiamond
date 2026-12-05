using Db;
using System.Text.Json;
using static Db.DbEnums;

namespace DataAquisition.PitchModeling
{
    internal partial class PitchData
    {
        private class GameData
        {
            public List<PitchStatcast> Statcast { get; } = new();
            public List<PitchNonStatcast> NonStatcast { get; } = new();
            public List<HalfInning> HalfInnings { get; } = new();
            public List<GameEvent> Events { get; } = new();
        }

        private class GameInfo
        {
            public int GameId { get; }
            public int Year { get; }
            public int Month { get; }
            public int LeagueId { get; }
            public int LevelId { get; }
            public int ScheduledInnings { get; }
            public bool IsStatcastGame { get; }

            public GameInfo(int gameId, int year, int month, int leagueId, int levelId, int scheduledInnings)
            {
                GameId = gameId;
                Year = year;
                Month = month;
                LeagueId = (leagueId == 103) || (leagueId == 104) ? 1 : leagueId;
                LevelId = levelId;
                ScheduledInnings = scheduledInnings;
                // MLB for 2015+
                // FSL for 2021+
                // PCL for 2022+
                // All AAA for 2023
                // TODO : Check to see if any additional leagues have statcast data to be added here
                IsStatcastGame = (year >= 2015) &&
                    ((levelId == 1) ||
                    ((year >= 2021) && (leagueId == 123)) ||
                    ((year >= 2022) && (leagueId == 112)) ||
                    ((year >= 2023) && (levelId == 11)));
            }
        }

        private record struct PlayInfo(
            int PaId,
            int Inning,
            bool IsTop,
            int HitterId,
            int PitcherId,
            bool IsBatR,
            bool IsPitR,
            PitchPaResult Result
        );

        private record struct InningState(
            int Balls,
            int Strikes,
            int Outs,
            BaseOccupancy Occupancy,
            int RunsRemaining
        );

        private record struct StateChange(
            PlayInfo Play,
            InningState Before,
            InningState After,
            JsonElement? PitchEvent,
            PitchOutcome? Outcome,
            RunValueCategory? Category,
            StealBase StealResult,
            bool IsWildPitch = false
        );

        private record struct StepResult(
            InningState End,
            List<StateChange> Changes
        );

        private static (HalfInning Row, List<StateChange> Changes) ParseHalfInning(GameInfo game, List<(JsonElement Play, int PaId)> plays, bool isLastHalfInning)
        {
            JsonElement about = plays[0].Play.GetProperty("about");
            int inning = about.GetProperty("inning").GetInt32();
            bool isTop = about.GetProperty("isTopInning").GetBoolean();

            BaseOccupancy startOccupancy = GetStartOccupancy(plays[0].Play);
            int totalRuns = plays.Sum(f => CountRuns(f.Play));
            InningState state = new(0, 0, 0, startOccupancy, totalRuns);
            List<StateChange> changes = new();

            foreach (var (play, paId) in plays)
            {
                PlayInfo info = GetPlayInfo(play, paId, inning, isTop);
                StepResult step = ParsePlay(state, info, play);
                state = step.End;
                changes.AddRange(step.Changes);
            }

            bool isWalkOffEligible = !isTop && (inning >= game.ScheduledInnings);
            HalfInning row = new()
            {
                GameId = game.GameId,
                Inning = inning,
                IsTop = isTop,
                LeagueId = game.LeagueId,
                LevelId = game.LevelId,
                Year = game.Year,
                StartOccupancy = startOccupancy,
                Runs = totalRuns,
                IsWalkOffEligible = isWalkOffEligible,
                EndType = GetHalfInningEnd(plays[^1].Play, state.Outs, isWalkOffEligible, isLastHalfInning),
            };

            return (row, changes);
        }

        private static PlayInfo GetPlayInfo(JsonElement play, int paId, int inning, bool isTop)
        {
            PitchPaResult playResult = GetResult(play.GetProperty("result"));
            JsonElement matchup = play.GetProperty("matchup");
            int hitterId = matchup.GetProperty("batter").GetProperty("id").GetInt32();
            bool isBatR = matchup.GetProperty("batSide").GetProperty("code").GetString() == "R";
            int pitcherId = matchup.GetProperty("pitcher").GetProperty("id").GetInt32();
            bool isPitR = matchup.GetProperty("pitchHand").GetProperty("code").GetString() == "R";

            return new PlayInfo(paId, inning, isTop, hitterId, pitcherId, isBatR, isPitR, playResult);
        }

        private static HalfInningEnd GetHalfInningEnd(JsonElement lastPlay, int finalOuts, bool isWalkOffEligible, bool isLastHalfInning)
        {
            if (finalOuts >= 3)
                return HalfInningEnd.Completed;

            JsonElement result = lastPlay.GetProperty("result");
            bool homeLeads = result.GetProperty("homeScore").GetInt32() > result.GetProperty("awayScore").GetInt32();
            return isWalkOffEligible && isLastHalfInning && homeLeads ? HalfInningEnd.WalkOff : HalfInningEnd.Shortened;
        }

        private static StepResult ParsePlay(InningState before, PlayInfo info, JsonElement play)
        {
            InningState newPaState = before with { Balls = 0, Strikes = 0 };

            List<RunnerMovement> movements = GetMovements(play);
            var playEvents = play.GetProperty("playEvents").EnumerateArray().ToList();
            var pitchIndices = Enumerable.Range(0, playEvents.Count).Where(i => IsPitchEvent(playEvents[i])).ToList();

            int firstPitch = pitchIndices.Count > 0 ? pitchIndices[0] : int.MaxValue;
            StepResult step = ParseEvents(newPaState, info, movements.Where(f => f.PlayIndex < firstPitch).ToList());
            List<StateChange> changes = [.. step.Changes];

            for (int i = 0; i < pitchIndices.Count; i++)
            {
                int start = pitchIndices[i];
                int end = (i + 1) < pitchIndices.Count ? pitchIndices[i + 1] : int.MaxValue;
                var segment = movements.Where(f => (f.PlayIndex >= start) && (f.PlayIndex < end)).ToList();
                step = ParsePitch(step.End, info, playEvents[start], segment);
                changes.AddRange(step.Changes);
            }

            return new StepResult(step.End, changes);
        }

        private static RunValueCategory? GetEventCategory(string eventType)
        {
            return eventType switch
            {
                "stolen_base_2b" or "stolen_base_3b" or "stolen_base_home" => RunValueCategory.StolenBase,
                "caught_stealing_2b" or "caught_stealing_3b" or "caught_stealing_home" or "cs_double_play" => RunValueCategory.CaughtStealing,
                "pickoff_1b" or "pickoff_2b" or "pickoff_3b" or
                "pickoff_error_1b" or "pickoff_error_2b" or "pickoff_error_3b" or
                "pickoff_caught_stealing_2b" or "pickoff_caught_stealing_3b" or "pickoff_caught_stealing_home" => RunValueCategory.Pickoff,
                "balk" or "forced_balk" => RunValueCategory.Balk,
                "passed_ball" => RunValueCategory.PassedBall,
                "defensive_indiff" => RunValueCategory.DefensiveIndifference,
                "other_advance" or "other_out" or "runner_double_play" => RunValueCategory.OtherAdvance,
                "intent_walk" => RunValueCategory.NoPitchPa,
                _ => null,
            };
        }

        private static GameData BuildGameData(GameInfo game, List<HalfInning> halfInnings, List<StateChange> changes)
        {
            GameData data = new();
            data.HalfInnings.AddRange(halfInnings);

            Dictionary<int, int> pitchCounts = new();
            int nextPitchId = 0;
            int? lastPitchId = null;

            foreach (StateChange change in changes)
            {
                if ((change.PitchEvent is not JsonElement pitchEvent) || (change.Outcome is not PitchOutcome outcome))
                {
                    data.Events.Add(CreateGameEvent(game, change, lastPitchId, data.Events.Count));
                    continue;
                }

                // Automatic pitches weren't thrown, so don't add to the pitch count
                bool isAutomatic = (outcome.SpecialType == PitchType.AutomaticBall) || (outcome.SpecialType == PitchType.AutomaticStrike);
                int pitcherPitchNum = pitchCounts.GetValueOrDefault(change.Play.PitcherId) + (isAutomatic ? 0 : 1);
                pitchCounts[change.Play.PitcherId] = pitcherPitchNum;

                bool hasTracking = pitchEvent.TryGetProperty("pitchData", out var pitchData) &&
                    pitchData.TryGetProperty("startSpeed", out _);

                if (game.IsStatcastGame && (hasTracking || isAutomatic))
                {
                    #pragma warning disable CS8604 // API will not return null
                    PitchType pitchType = outcome.SpecialType ??
                        GetPitchType(pitchEvent.GetProperty("details").GetProperty("type").GetProperty("code").GetString());
                    #pragma warning restore CS8604

                    data.Statcast.Add(CreateStatcastPitch(game, change, pitchEvent, outcome, pitchType, nextPitchId, pitcherPitchNum, hasTracking));
                }
                else
                {
                    PitchType pitchType = outcome.SpecialType ?? GetNonStatcastPitchType(pitchEvent);
                    data.NonStatcast.Add(CreateNonStatcastPitch(game, change, outcome, pitchType, nextPitchId, pitcherPitchNum));
                }

                lastPitchId = nextPitchId;
                nextPitchId++;
            }

            return data;
        }

        private static GameEvent CreateGameEvent(GameInfo game, StateChange change, int? pitchId, int eventNum)
        {
            PlayInfo play = change.Play;
            InningState before = change.Before;
            InningState after = change.After;

            return new GameEvent
            {
                GameId = game.GameId,
                PitchId = pitchId,
                EventNum = eventNum,
                PaId = play.PaId,
                PitcherId = play.PitcherId,
                HitterId = play.HitterId,
                Inning = play.Inning,
                IsTop = play.IsTop,
                LeagueId = game.LeagueId,
                LevelId = game.LevelId,
                Year = game.Year,
                Category = change.Category!.Value,
                CountBalls = before.Balls,
                CountStrike = before.Strikes,
                Outs = before.Outs,
                BaseOccupancy = before.Occupancy,
                PostBalls = after.Balls,
                PostStrike = after.Strikes,
                PostOuts = after.Outs,
                PostOccupancy = after.Occupancy,
                RunsOnEvent = before.RunsRemaining - after.RunsRemaining,
                RunValueHitter = -100000, // Will be modified later
            };
        }
    }
}
