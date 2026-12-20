import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { listSlipcaseCopies, listSlipcases, setSlipcaseContents } from "../api/slipcases";

// Under ["library"], so adding, editing or removing any copy refreshes them.
export function useSlipcases(platformId: number, enabled = true) {
  return useQuery({
    queryKey: ["library", "slipcases", platformId],
    queryFn: () => listSlipcases(platformId),
    enabled,
  });
}

export function useSlipcaseCopies(platformId: number, enabled = true) {
  return useQuery({
    queryKey: ["library", "slipcaseCopies", platformId],
    queryFn: () => listSlipcaseCopies(platformId),
    enabled,
  });
}

export function useSetSlipcaseContents() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ itemId, copyIds }: { itemId: number; copyIds: number[] }) =>
      setSlipcaseContents(itemId, copyIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["library"] });
      // The Game Shelf is one of the games queries.
      queryClient.invalidateQueries({ queryKey: ["games"] });
    },
  });
}
