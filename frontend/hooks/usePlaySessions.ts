import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createPlaySession,
  deletePlaySession,
  listPlaySessions,
  updatePlaySession,
} from "../api/playSessions";
import type { PlaySessionInput } from "../api/types";

export function usePlaySessions(gameId: number) {
  return useQuery({
    queryKey: ["games", gameId, "play-sessions"],
    queryFn: () => listPlaySessions(gameId),
    enabled: Number.isFinite(gameId),
  });
}

function useInvalidatePlaySessions() {
  const queryClient = useQueryClient();
  return () => {
    // A session changes its platform's playtime and last played, so everything showing those
    // refreshes: the game (its sessions and Progress included), the lists and the stats.
    queryClient.invalidateQueries({ queryKey: ["games"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
  };
}

export function useCreatePlaySession(gameId: number) {
  const invalidate = useInvalidatePlaySessions();
  return useMutation({
    mutationFn: (input: PlaySessionInput) => createPlaySession(gameId, input),
    onSuccess: invalidate,
  });
}

export function useUpdatePlaySession() {
  const invalidate = useInvalidatePlaySessions();
  return useMutation({
    mutationFn: ({ sessionId, input }: { sessionId: number; input: Partial<PlaySessionInput> }) =>
      updatePlaySession(sessionId, input),
    onSuccess: invalidate,
  });
}

export function useDeletePlaySession() {
  const invalidate = useInvalidatePlaySessions();
  return useMutation({
    mutationFn: (sessionId: number) => deletePlaySession(sessionId),
    onSuccess: invalidate,
  });
}
