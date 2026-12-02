using System.Text.Json;
using static Db.DbEnums;

namespace DataAquisition.PitchModeling
{
    internal partial class PitchData
    {
        private record struct RunnerMovement(
            int RunnerId,
            int PlayIndex,
            string EventType,
            int StartBase,
            int EndBase,
            int OutBase,
            bool IsOut
        );

        private record struct BaseOutState(
            int Balls,
            int Strikes,
            int Outs,
            BaseOccupancy Occupancy
        );

        private static List<RunnerMovement> GetMovements(JsonElement play)
        {
            return play.GetProperty("runners").EnumerateArray().Select(runner =>
            {
                JsonElement movement = runner.GetProperty("movement");
                JsonElement details = runner.GetProperty("details");

                return new RunnerMovement(
                    details.GetProperty("runner").GetProperty("id").GetInt32(),
                    details.GetProperty("playIndex").GetInt32(),
                    details.GetProperty("eventType").GetString() ?? "",
                    JsonElementToBaseInt(movement.GetProperty("start")),
                    JsonElementToBaseInt(movement.GetProperty("end")),
                    JsonElementToBaseInt(movement.GetProperty("outBase")),
                    movement.GetProperty("isOut").ValueKind == JsonValueKind.True);
            }).ToList();
        }

        private static int CountRuns(JsonElement play)
        {
            return GetMovements(play)
                .Where(f => f.EndBase == 3)
                .Select(f => f.RunnerId)
                .Distinct()
                .Count();
        }

        private static InningState ApplyMovements(InningState before, List<RunnerMovement> movements, bool paEnded)
        {
            BaseOccupancy vacated = BaseOccupancy.Empty;
            BaseOccupancy filled = BaseOccupancy.Empty;
            int outs = 0;
            int runs = 0;

            foreach (var runner in movements.GroupBy(f => f.RunnerId))
            {
                var starts = runner.Select(f => f.StartBase).ToList();
                var ends = runner.Select(f => f.EndBase).ToList();

                foreach (int start in starts.Except(ends))
                    vacated |= GetBaseFlag(start);
                foreach (int end in ends.Except(starts))
                    filled |= GetBaseFlag(end);

                if (runner.Any(f => f.IsOut))
                    outs++;
                if (runner.Any(f => f.EndBase == 3))
                    runs++;
            }

            int totalOuts = Math.Min(before.Outs + outs, 3);
            int runsRemaining = before.RunsRemaining - runs;
            if (totalOuts == 3)
                return new InningState(0, 0, 3, BaseOccupancy.Empty, runsRemaining);

            InningState after = before with
            {
                Outs = totalOuts,
                Occupancy = (before.Occupancy & ~vacated) | filled,
                RunsRemaining = runsRemaining,
            };
            return paEnded ? after with { Balls = 0, Strikes = 0 } : after;
        }

        private static BaseOccupancy GetBaseFlag(int baseIndex)
        {
            return baseIndex switch
            {
                0 => BaseOccupancy.B1,
                1 => BaseOccupancy.B2,
                2 => BaseOccupancy.B3,
                _ => BaseOccupancy.Empty,
            };
        }

        private static BaseOccupancy GetStartOccupancy(JsonElement firstPlay)
        {
            foreach (JsonElement playEvent in firstPlay.GetProperty("playEvents").EnumerateArray())
            {
                if (playEvent.GetProperty("details").TryGetProperty("eventType", out var eventType) &&
                    (eventType.GetString() == "runner_placed"))
                {
                    return GetBaseFlag(playEvent.GetProperty("base").GetInt32() - 1);
                }
            }

            return BaseOccupancy.Empty;
        }

        private static StealBase GetStealResult(RunnerMovement movement)
        {
            RunValueCategory? category = GetEventCategory(movement.EventType);
            bool isStolenBase = category == RunValueCategory.StolenBase;
            bool isCaught = movement.IsOut && ((category == RunValueCategory.CaughtStealing) || (category == RunValueCategory.Pickoff));
            if (!isStolenBase && !isCaught)
                return StealBase.None;

            int targetBase = movement.EventType.Split('_')[^1] switch
            {
                "1b" => 0,
                "2b" => 1,
                "3b" => 2,
                "home" => 3,
                _ => movement.OutBase,
            };

            return (isStolenBase, targetBase) switch
            {
                (true, 1) => StealBase.SB_2B,
                (true, 2) => StealBase.SB_3B,
                (true, 3) => StealBase.SB_Home,
                (false, 0) => StealBase.CS_1B,
                (false, 1) => StealBase.CS_2B,
                (false, 2) => StealBase.CS_3B,
                (false, 3) => StealBase.CS_Home,
                _ => StealBase.None,
            };
        }
    }
}
