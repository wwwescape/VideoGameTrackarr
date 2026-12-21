import { useCallback, useState } from "react";
// For its pagehide listener, which has to be added before the one below.
import "../api/client";

interface UseUndoableActionOptions<T> {
  getId: (item: T) => number;
  onCommit: (items: T[]) => Promise<void>;
  delayMs?: number;
}

interface ScheduledAction {
  undo: () => void;
}

const DEFAULT_DELAY_MS = 5000;

// What's still waiting out its Undo time, on any page. Reloading or closing the tab runs it all
// straight away: the user was told it's done, and a timer doesn't survive the page. (The requests
// do: see the keepalive note in api/client.ts.)
const waiting = new Set<() => void>();
window.addEventListener("pagehide", () => [...waiting].forEach((commitNow) => commitNow()));

// Stages an action (typically a delete) instead of running it immediately: the affected
// ids are marked "pending" right away so callers can hide/disable them optimistically,
// then `onCommit` actually fires only after `delayMs` unless `undo()` is called first.
// Leaving the page it was staged on doesn't cancel it: the toast, and its Undo, stay up.
// Pairs with a toast that offers an "Undo" button — see GameListPage/GameLibrarySection.
export function useUndoableAction<T>({ getId, onCommit, delayMs = DEFAULT_DELAY_MS }: UseUndoableActionOptions<T>) {
  const [pendingIds, setPendingIds] = useState<ReadonlySet<number>>(new Set());

  const schedule = useCallback(
    (items: T[]): ScheduledAction => {
      const ids = items.map(getId);

      setPendingIds((prev) => new Set([...prev, ...ids]));

      const clearPending = () => {
        setPendingIds((prev) => {
          const next = new Set(prev);
          ids.forEach((id) => next.delete(id));
          return next;
        });
      };

      const commit = () => {
        clearTimeout(timeoutId);
        waiting.delete(commit);
        void onCommit(items).finally(clearPending);
      };
      const timeoutId = setTimeout(commit, delayMs);
      waiting.add(commit);

      return {
        undo: () => {
          // False once it has run or been undone already.
          if (!waiting.delete(commit)) {
            return;
          }
          clearTimeout(timeoutId);
          clearPending();
        },
      };
    },
    [getId, onCommit, delayMs]
  );

  const isPending = useCallback((id: number) => pendingIds.has(id), [pendingIds]);

  return { schedule, isPending, delayMs };
}
