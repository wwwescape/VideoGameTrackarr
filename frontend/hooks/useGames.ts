import { keepPreviousData, useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import type { DetailQueryOptions } from "./detailQueryOptions";
import {
  acknowledgeBulkImportStatus,
  claimDiscoveredGame,
  createManualGame,
  deleteGame,
  getBulkImportStatus,
  getGame,
  getGameShelf,
  importGame,
  linkGameToIgdb,
  linkGameToIgdbViaParent,
  listAddons,
  listGames,
  mergeGameIntoIgdb,
  resyncGame,
  setGameLocalPlayers,
  setGameRating,
  startBulkImport,
  unlinkGameFromIgdb,
  updateManualGame,
  type GameListFilters,
} from "../api/games";
import type { BulkImportRequest, ManualGameInput } from "../api/types";

export function useGames(filters: GameListFilters = {}, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: ["games", filters],
    queryFn: ({ signal }) => listGames(filters, signal),
    enabled: options?.enabled ?? true,
  });
}

// Under ["games", ...], so every game and library change refreshes it, and under
// ["games", "shelf"], which a platform's case settings refresh (hooks/usePlatforms.ts).
export function useGameShelf(filters: GameListFilters) {
  return useQuery({
    queryKey: ["games", "shelf", filters],
    queryFn: ({ signal }) => getGameShelf(filters, signal),
    placeholderData: keepPreviousData,
  });
}

export function useGame(identifier: string | undefined, options?: DetailQueryOptions) {
  return useQuery({
    queryKey: ["games", identifier],
    queryFn: () => getGame(identifier!),
    enabled: !!identifier,
    ...options,
  });
}

// Used by Compare, where each entry is a bare uuid (no slug prefix) — resolves via the same
// identifier route, since a bare uuid is still a valid identifier.
export function useGamesByIds(gameIdentifiers: string[]) {
  return useQueries({
    queries: gameIdentifiers.map((identifier) => ({
      queryKey: ["games", identifier],
      queryFn: () => getGame(identifier),
    })),
    combine: (results) => ({
      data: results.map((result) => result.data),
      isLoading: results.some((result) => result.isLoading),
      isError: results.some((result) => result.isError),
    }),
  });
}

export function useAddons(gameId: number) {
  return useQuery({
    queryKey: ["games", gameId, "addons"],
    queryFn: () => listAddons(gameId),
    enabled: Number.isFinite(gameId),
  });
}

export function useDeleteGame() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteGame,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useImportGame() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: importGame,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export const bulkImportStatusQueryKey = ["bulkImport", "status"] as const;

export function useStartBulkImport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (request: BulkImportRequest) => startBulkImport(request),
    onSuccess: () => {
      // The import has only just started (202) — its eventual result isn't known yet, so
      // just make sure the status poller below picks up "running" right away instead of
      // waiting for its next interval tick.
      queryClient.invalidateQueries({ queryKey: bulkImportStatusQueryKey });
    },
  });
}

// Polled only while AddGame.tsx is mounted (unlike restore's app-wide RestoreGuard) — bulk
// import only ever needs to affect that one page, not the whole app, per the user's own
// explicit scoping.
export function useBulkImportStatus(enabled: boolean) {
  return useQuery({
    queryKey: bulkImportStatusQueryKey,
    queryFn: getBulkImportStatus,
    enabled,
    refetchInterval: 3000,
    refetchIntervalInBackground: true,
    staleTime: 0,
  });
}

// Called once a bulk import has finished (see AddGame.tsx). The import added games, and with
// them platforms, series, collections and Overview numbers, so everything is refetched.
export function useAcknowledgeBulkImportStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: acknowledgeBulkImportStatus,
    onSuccess: () => {
      queryClient.invalidateQueries();
    },
  });
}

export function useCreateManualGame() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createManualGame,
    onSuccess: (_game, input) => {
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      // "Add as custom game" from GOG Sync links the new game to that row.
      if (input.gogProductId !== undefined) {
        queryClient.invalidateQueries({ queryKey: ["gog-entries"] });
        queryClient.invalidateQueries({ queryKey: ["gog-wishlist-entries"] });
      }
      if (input.epicCatalogItemId !== undefined) {
        queryClient.invalidateQueries({ queryKey: ["epic-entries"] });
      }
    },
  });
}

export function useUpdateManualGame(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: Partial<ManualGameInput>) => updateManualGame(gameId, input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games", gameId] });
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useResyncGame(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => resyncGame(gameId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games", gameId] });
      queryClient.invalidateQueries({ queryKey: ["games", gameId, "addons"] });
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

// The game page, every list's Rating column and sort, and Insights' average all read it.
export function useSetGameRating(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (rating: number | null) => setGameRating(gameId, rating),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

// The game page and the lists' Players filter read it.
export function useSetGameLocalPlayers(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (localPlayers: number | null) => setGameLocalPlayers(gameId, localPlayers),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["games"] }),
  });
}

export function useClaimDiscoveredGame(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => claimDiscoveredGame(gameId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games", gameId] });
      queryClient.invalidateQueries({ queryKey: ["games", gameId, "addons"] });
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useLinkGameToIgdb(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (igdbId: number) => linkGameToIgdb(gameId, igdbId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games", gameId] });
      queryClient.invalidateQueries({ queryKey: ["games", gameId, "addons"] });
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useUnlinkGameFromIgdb(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => unlinkGameFromIgdb(gameId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useLinkGameToIgdbViaParent(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (igdbId: number) => linkGameToIgdbViaParent(gameId, igdbId),
    onSuccess: () => {
      // The original row (gameId) is deleted by the merge, replaced by a new row — no
      // point invalidating its own id-keyed queries, just the broader games list/addons.
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useMergeGameIntoIgdb(gameId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (igdbId: number) => mergeGameIntoIgdb(gameId, igdbId),
    onSuccess: () => {
      // gameId is deleted by the merge, its data folded into the existing target row — no
      // point invalidating its own id-keyed queries, just the broader games list/addons.
      queryClient.invalidateQueries({ queryKey: ["games"] });
      queryClient.invalidateQueries({ queryKey: ["insights"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
