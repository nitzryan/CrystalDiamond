using Db;
using System.Text.Json;
using static Db.DbEnums;

namespace DataAquisition.PitchModeling
{
    internal partial class PitchData
    {
        private static readonly JsonElement EMPTY_JSON = JsonDocument.Parse("{}").RootElement;

        private static StepResult ParseEvents(InningState before, PlayInfo info, List<RunnerMovement> movements)
        {
            InningState state = before;
            List<StateChange> changes = new();
            var groups = movements
                .GroupBy(f => (f.PlayIndex, Category: GetEventCategory(f.EventType) ?? RunValueCategory.NoPitchPa))
                .OrderBy(f => f.Key.PlayIndex)
                .ThenBy(f => f.Min(g => g.StartBase));

            foreach (var group in groups)
            {
                bool paEnded = group.Any(f => (f.RunnerId == info.HitterId) && (f.StartBase == -1));
                InningState after = ApplyMovements(state, group.ToList(), paEnded);
                changes.Add(new StateChange(info, state, after, null, null, group.Key.Category, StealBase.None));
                state = after;
            }

            return new StepResult(state, changes);
        }

        private static PitchStatcast CreateStatcastPitch(GameInfo game, StateChange change, JsonElement pitchEvent, PitchOutcome outcome, PitchType pitchType, int pitchId, int pitcherPitchNum, bool hasTracking)
        {
            PlayInfo play = change.Play;
            InningState before = change.Before;
            InningState after = change.After;

            JsonElement pitchData = hasTracking ? pitchEvent.GetProperty("pitchData") : EMPTY_JSON;
            JsonElement coordinates = hasTracking ? pitchData.GetProperty("coordinates") : EMPTY_JSON;
            JsonElement breaks = hasTracking ? pitchData.GetProperty("breaks") : EMPTY_JSON;
            (var launchSpeed, var launchAngle, var totalDist, var hitCoordX, var hitCoordY) = GetHitData(pitchEvent);

            return new PitchStatcast
            {
                GameId = game.GameId,
                PitchId = pitchId,
                PaId = play.PaId,
                Inning = play.Inning,
                IsTop = play.IsTop,
                PitcherId = play.PitcherId,
                HitterId = play.HitterId,
                LeagueId = game.LeagueId,
                LevelId = game.LevelId,
                Year = game.Year,
                Month = game.Month,
                PitcherPitchNum = pitcherPitchNum,
                CountBalls = before.Balls,
                CountStrike = before.Strikes,
                Outs = before.Outs,
                BaseOccupancy = before.Occupancy,
                PitchType = pitchType,
                PaResult = play.Result,
                PostBalls = after.Balls,
                PostStrike = after.Strikes,
                PostOuts = after.Outs,
                PostOccupancy = after.Occupancy,
                RunsOnPitch = before.RunsRemaining - after.RunsRemaining,
                RunsRestOfInning = before.RunsRemaining,
                StolenBaseResult = change.StealResult,
                Result = outcome.Result,
                HadSwing = outcome.HadSwing,
                HadContact = outcome.HadContact,
                IsInPlay = outcome.Result == PitchResult.InPlay,
                IsWildPitch = change.IsWildPitch,
                HitIsR = play.IsBatR,
                PitIsR = play.IsPitR,
                Scenario = GetScenario(before.Balls, before.Strikes, before.Outs, before.Occupancy, play.IsBatR, play.IsPitR),
                VX = GetPropertyIfExistsFloat(coordinates, "vX0"),
                VY = GetPropertyIfExistsFloat(coordinates, "vY0"),
                VZ = GetPropertyIfExistsFloat(coordinates, "vZ0"),
                VStart = GetPropertyIfExistsFloat(pitchData, "startSpeed"),
                VEnd = GetPropertyIfExistsFloat(pitchData, "endSpeed"),
                AX = GetPropertyIfExistsFloat(coordinates, "aX"),
                AY = GetPropertyIfExistsFloat(coordinates, "aY"),
                AZ = GetPropertyIfExistsFloat(coordinates, "aZ"),
                PfxX = GetPropertyIfExistsFloat(coordinates, "pfxX"),
                PfxZ = GetPropertyIfExistsFloat(coordinates, "pfxZ"),
                BreakAngle = GetPropertyIfExistsFloat(breaks, "breakAngle"),
                BreakVertical = GetPropertyIfExistsFloat(breaks, "breakVertical"),
                BreakInduced = GetPropertyIfExistsFloat(breaks, "breakVerticalInduced"),
                BreakHorizontal = GetPropertyIfExistsFloat(breaks, "breakHorizontal"),
                SpinRate = GetPropertyIfExists(breaks, "spinRate"),
                SpinDirection = GetPropertyIfExists(breaks, "spinDirection"),
                PX = GetPropertyIfExistsFloat(coordinates, "pX"),
                PZ = GetPropertyIfExistsFloat(coordinates, "pZ"),
                ZoneTop = GetPropertyIfExistsFloat(pitchData, "strikeZoneTop"),
                ZoneBot = GetPropertyIfExistsFloat(pitchData, "strikeZoneBottom"),
                Extension = GetPropertyIfExistsFloat(pitchData, "extension"),
                X0 = GetPropertyIfExistsFloat(coordinates, "x0"),
                Y0 = GetPropertyIfExistsFloat(coordinates, "y0"),
                Z0 = GetPropertyIfExistsFloat(coordinates, "z0"),
                PlateTime = GetPropertyIfExistsFloat(pitchData, "plateTime"),
                LaunchSpeed = launchSpeed,
                LaunchAngle = launchAngle,
                TotalDist = totalDist,
                HitCoordX = hitCoordX,
                HitCoordY = hitCoordY,
                RunValueHitter = -100000, // Will be modified later
                RunValueSmoothedHitter = -100000, // Will be modified later
            };
        }

        private static PitchNonStatcast CreateNonStatcastPitch(GameInfo game, StateChange change, PitchOutcome outcome, PitchType pitchType, int pitchId, int pitcherPitchNum)
        {
            PlayInfo play = change.Play;
            InningState before = change.Before;
            InningState after = change.After;

            return new PitchNonStatcast
            {
                GameId = game.GameId,
                PitchId = pitchId,
                PaId = play.PaId,
                Inning = play.Inning,
                IsTop = play.IsTop,
                PitcherId = play.PitcherId,
                HitterId = play.HitterId,
                LeagueId = game.LeagueId,
                LevelId = game.LevelId,
                Year = game.Year,
                Month = game.Month,
                PitcherPitchNum = pitcherPitchNum,
                CountBalls = before.Balls,
                CountStrike = before.Strikes,
                Outs = before.Outs,
                BaseOccupancy = before.Occupancy,
                PitchType = pitchType,
                PaResult = play.Result,
                PostBalls = after.Balls,
                PostStrike = after.Strikes,
                PostOuts = after.Outs,
                PostOccupancy = after.Occupancy,
                RunsOnPitch = before.RunsRemaining - after.RunsRemaining,
                RunsRestOfInning = before.RunsRemaining,
                StolenBaseResult = change.StealResult,
                Result = outcome.Result,
                HadSwing = outcome.HadSwing,
                HadContact = outcome.HadContact,
                IsInPlay = outcome.Result == PitchResult.InPlay,
                HitIsR = play.IsBatR,
                PitIsR = play.IsPitR,
                RunValueHitter = -100000, // Will be modified later
                Scenario = GetScenario(before.Balls, before.Strikes, before.Outs, before.Occupancy, play.IsBatR, play.IsPitR),
            };
        }
    }
}
