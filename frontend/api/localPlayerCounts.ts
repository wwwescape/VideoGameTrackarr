import { apiClient } from "./client";

// Settings → Local Player Counts (Local Player Counts lab): runs the Fill in player counts job
// for the games it already filled in too.
export async function lookUpPlayerCountsAgain(): Promise<void> {
  await apiClient.post("/api/local-player-counts/look-up-again");
}
