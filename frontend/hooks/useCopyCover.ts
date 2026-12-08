import { useMutation, useQueryClient } from "@tanstack/react-query";
import { removeCopyCover, setCoverSpine, uploadCopyCover } from "../api/library";

// A copy's cover (and the spine cut from it) changes the copy and its case on the shelf.
function useInvalidateCover(gameId: number) {
  const queryClient = useQueryClient();
  return () => {
    queryClient.invalidateQueries({ queryKey: ["library", gameId] });
    queryClient.invalidateQueries({ queryKey: ["games", "shelf"] });
  };
}

export function useUploadCopyCover(gameId: number) {
  const invalidate = useInvalidateCover(gameId);
  return useMutation({
    mutationFn: ({ itemId, file }: { itemId: number; file: File }) => uploadCopyCover(itemId, file),
    // A File can't be queued by the offline persister.
    networkMode: "always",
    onSuccess: invalidate,
  });
}

export function useSetCoverSpine(gameId: number) {
  const invalidate = useInvalidateCover(gameId);
  return useMutation({
    mutationFn: ({ itemId, left, right }: { itemId: number; left: number; right: number }) =>
      setCoverSpine(itemId, left, right),
    onSuccess: invalidate,
  });
}

export function useRemoveCopyCover(gameId: number) {
  const invalidate = useInvalidateCover(gameId);
  return useMutation({
    mutationFn: (itemId: number) => removeCopyCover(itemId),
    onSuccess: invalidate,
  });
}
