import { apiClient } from "./client";
import type { SlipcaseCopy } from "./types";

// Game Shelf lab: the slipcases you have on a platform, for a copy's "In slipcase" field.
export async function listSlipcases(platformId: number): Promise<SlipcaseCopy[]> {
  const response = await apiClient.get<SlipcaseCopy[]>("/api/slipcases", { params: { platformId } });
  return response.data;
}

// The copies on a platform that can be kept in a slipcase, those already in one included.
export async function listSlipcaseCopies(platformId: number): Promise<SlipcaseCopy[]> {
  const response = await apiClient.get<SlipcaseCopy[]>("/api/slipcases/copies", {
    params: { platformId },
  });
  return response.data;
}

// Replaces what's in a slipcase; a copy in another slipcase moves.
export async function setSlipcaseContents(itemId: number, copyIds: number[]): Promise<SlipcaseCopy[]> {
  const response = await apiClient.put<SlipcaseCopy[]>(`/api/library/${itemId}/slipcase-contents`, {
    copyIds,
  });
  return response.data;
}
