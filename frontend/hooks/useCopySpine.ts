import { useMutation, useQueryClient } from "@tanstack/react-query";
import { removeSpineScan, setSpineEdges, uploadSpineScan } from "../api/library";

// Game Shelf lab: a copy's case spine changes the copy and its case on the shelf.
function useInvalidateSpine(gameId: number) {
  const queryClient = useQueryClient();
  return () => {
    queryClient.invalidateQueries({ queryKey: ["library", gameId] });
    queryClient.invalidateQueries({ queryKey: ["games", "shelf"] });
  };
}

export function useUploadSpineScan(gameId: number) {
  const invalidate = useInvalidateSpine(gameId);
  return useMutation({
    mutationFn: ({ itemId, file }: { itemId: number; file: File }) => uploadSpineScan(itemId, file),
    // A File can't be queued by the offline persister.
    networkMode: "always",
    onSuccess: invalidate,
  });
}

export function useSetSpineEdges(gameId: number) {
  const invalidate = useInvalidateSpine(gameId);
  return useMutation({
    mutationFn: ({ itemId, left, right }: { itemId: number; left: number; right: number }) =>
      setSpineEdges(itemId, left, right),
    onSuccess: invalidate,
  });
}

export function useRemoveSpineScan(gameId: number) {
  const invalidate = useInvalidateSpine(gameId);
  return useMutation({
    mutationFn: (itemId: number) => removeSpineScan(itemId),
    onSuccess: invalidate,
  });
}
