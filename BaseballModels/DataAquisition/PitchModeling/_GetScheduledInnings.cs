using System.Text.Json;

namespace DataAquisition.PitchModeling
{
    internal partial class PitchData
    {
        private static Dictionary<int, int> GetScheduledInnings(List<int> levelIds, int year)
        {
            using HttpClient httpClient = new();
            Dictionary<int, int> scheduledInnings = new();

            foreach (int levelId in levelIds)
            {
                using HttpRequestMessage request = new(HttpMethod.Get, $"https://statsapi.mlb.com/api/v1/schedule?sportId={levelId}&season={year}");
                using HttpResponseMessage response = httpClient.Send(request);
                if (response.StatusCode != System.Net.HttpStatusCode.OK)
                    throw new Exception($"Getting schedule for level={levelId}, year={year}: {response.StatusCode}");

                using JsonDocument json = JsonDocument.Parse(response.Content.ReadAsStream());
                foreach (JsonElement date in json.RootElement.GetProperty("dates").EnumerateArray())
                {
                    foreach (JsonElement game in date.GetProperty("games").EnumerateArray())
                    {
                        if (game.TryGetProperty("scheduledInnings", out var innings))
                            scheduledInnings[game.GetProperty("gamePk").GetInt32()] = innings.GetInt32();
                    }
                }
            }

            return scheduledInnings;
        }
    }
}
