using System.Text.Json;
using static Db.DbEnums;

namespace DataAquisition.PitchModeling
{
    internal partial class PitchData
    {
        private record struct PitchOutcome(
            PitchResult Result,
            bool HadSwing,
            bool HadContact,
            PitchType? SpecialType
        );

        private static StepResult ParsePitch(InningState before, PlayInfo info, JsonElement pitchEvent, List<RunnerMovement> segment)
        {
            PitchOutcome outcome = GetPitchResult(pitchEvent, before.Strikes);
            var pitchMovements = segment.Where(f => GetEventCategory(f.EventType) == null).ToList();
            var eventMovements = segment.Where(f => GetEventCategory(f.EventType) != null).ToList();

            JsonElement count = pitchEvent.GetProperty("count");
            int balls = count.GetProperty("balls").GetInt32();
            int strikes = count.GetProperty("strikes").GetInt32();

            // Check for a 3rd pitch passed ball strikeout to handle that separately
            bool isPassedBallStrikeout = (strikes >= 3) &&
                eventMovements.Any(f => (f.EventType == "passed_ball") && (f.RunnerId == info.HitterId) && (f.StartBase == -1));
            if (isPassedBallStrikeout)
                return ParsePassedBallStrikeout(before, info, pitchEvent, outcome, segment);

            bool paEnded = (outcome.Result == PitchResult.InPlay) ||
                (outcome.Result == PitchResult.HBP) ||
                (balls >= 4) ||
                (strikes >= 3) ||
                pitchMovements.Any(f => (f.RunnerId == info.HitterId) && (f.StartBase == -1));

            InningState after = ApplyMovements(before with { Balls = balls, Strikes = strikes }, pitchMovements, paEnded);
            StealBase stealResult = eventMovements.Aggregate(StealBase.None, (total, f) => total | GetStealResult(f));
            
            bool isWildPitch = pitchMovements.Any(f => f.EventType == "wild_pitch");
            StateChange pitch = new(info, before, after, pitchEvent, outcome, null, stealResult, isWildPitch);

            StepResult events = ParseEvents(after, info, eventMovements);
            return new StepResult(events.End, [pitch, .. events.Changes]);
        }

        private static bool IsPitchEvent(JsonElement playEvent)
        {
            if (playEvent.GetProperty("isPitch").GetBoolean())
                return true;

            if (playEvent.GetProperty("type").GetString() != "no_pitch")
                return false;

            JsonElement details = playEvent.GetProperty("details");
            bool pitchIsBall = details.TryGetProperty("isBall", out var isBall) && isBall.GetBoolean();
            bool pitchIsStrike = details.TryGetProperty("isStrike", out var isStrike) && isStrike.GetBoolean();

            return pitchIsBall || pitchIsStrike;
        }

        private static PitchType GetNonStatcastPitchType(JsonElement pitchEvent)
        {
            if (!pitchEvent.GetProperty("details").TryGetProperty("type", out var type) || !type.TryGetProperty("code", out var code))
                return PitchType.NonStatcastPitch;

            return code.GetString() switch
            {
                "EP" => PitchType.Eephus,
                "PO" => PitchType.Pitchout,
                "IN" => PitchType.IntentBall,
                "AB" => PitchType.AutomaticBall,
                "" or "UN" or "K" => PitchType.Unknown,
                _ => PitchType.NonStatcastPitch,
            };
        }

        private static PitchType GetPitchType(string code)
        {
            switch (code)
            {
                case "FF":
                    return PitchType.Fourseam;
                case "SI":
                    return PitchType.Sinker;
                case "FA":
                    return PitchType.Fastball;
                case "FT":
                    return PitchType.Twoseam;
                case "FC":
                    return PitchType.Cutter;
                case "FS":
                    return PitchType.Splitter;
                case "CH":
                    return PitchType.Changeup;
                case "FO":
                    return PitchType.Forkball;
                case "SL":
                    return PitchType.Slider;
                case "CU":
                    return PitchType.Curveball;
                case "KC":
                    return PitchType.KnuckleCurve;
                case "ST":
                    return PitchType.Sweeper;
                case "SV":
                    return PitchType.Slurve;
                case "EP":
                    return PitchType.Eephus;
                case "KN":
                    return PitchType.Knuckleball;
                case "SC":
                    return PitchType.Screwball;
                case "CS":
                    return PitchType.SlowCurve;
                case "":
                case "UN":
                case "PO":
                    return PitchType.Pitchout;
                case "IN":
                    return PitchType.IntentBall;
                case "AB":
                    return PitchType.AutomaticBall;
                case "K":
                    return PitchType.Unknown;
                default:
                    throw new Exception("Pitch Code Not Handled: " + code);
            }
        }

        // On a 3rd strike passed ball strikeout, we want to give the pitcher credit for the strikeout,
        // then create an event that undoes the out and places the hitter on 1st (and moves any other runners).
        private static StepResult ParsePassedBallStrikeout(InningState before, PlayInfo info, JsonElement pitchEvent, PitchOutcome outcome, List<RunnerMovement> segment)
        {
            var pitchMovements = segment.Where(f => GetEventCategory(f.EventType) == null).ToList();
            RunnerMovement batterOut = new(info.HitterId, 0, "strikeout", -1, -1, -1, true);

            InningState struckOut = ApplyMovements(before, [.. pitchMovements, batterOut], true);
            InningState actual = ApplyMovements(before, segment, true);
            StealBase stealResult = segment.Aggregate(StealBase.None, (total, f) => total | GetStealResult(f));

            StateChange pitch = new(info, before, struckOut, pitchEvent, outcome, null, stealResult);
            StateChange passedBall = new(info, struckOut, actual, null, null, RunValueCategory.PassedBall, StealBase.None);
            return new StepResult(actual, [pitch, passedBall]);
        }
    }
}
