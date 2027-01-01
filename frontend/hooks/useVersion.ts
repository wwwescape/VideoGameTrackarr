import { useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getVersion, getWhatsNew, markWhatsNewSeen } from "../api/version";

// Changes at most once per release — no need for interval polling like the jobs list or
// restore status; a long staleTime just avoids refetching on every remount/focus.
//
// checkForUpdates() is for an on-demand caller (the About page's "Check for updates"
// button): plain refetch() would only bypass this hook's own staleTime, not the backend's
// separate 6-hour GitHub-response cache (version_service.py) — so a manual check could
// silently replay a stale answer. forceRef lets the next queryFn invocation ask for
// force=true (GET /api/version?force=true, which skips that server-side cache's read, not
// disables it) without changing this hook's queryKey/queryFn identity on every render.
export function useVersion() {
  const forceRef = useRef(false);
  const query = useQuery({
    queryKey: ["version"],
    queryFn: () => {
      const force = forceRef.current;
      forceRef.current = false;
      return getVersion(force);
    },
    staleTime: 60 * 60 * 1000,
  });

  const checkForUpdates = () => {
    forceRef.current = true;
    return query.refetch();
  };

  return { ...query, checkForUpdates };
}

// Asked once per app load: the answer only changes with an upgrade (which reloads the app)
// or when it's marked seen (which clears it below). Never saved to the offline cache: with no
// expiry, a browser would reuse the last "nothing new" answer after an upgrade instead of
// asking again. The key was "whatsNew" up to v2.26.5, when the answer was saved; a new one
// leaves those saved answers unused.
const WHATS_NEW_KEY = ["whats-new"];

export function useWhatsNew() {
  return useQuery({
    queryKey: WHATS_NEW_KEY,
    queryFn: getWhatsNew,
    staleTime: Infinity,
    retry: false,
    meta: { persist: false },
  });
}

export function useMarkWhatsNewSeen() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: markWhatsNewSeen,
    onSuccess: () =>
      queryClient.setQueryData(WHATS_NEW_KEY, (current: Awaited<ReturnType<typeof getWhatsNew>> | undefined) =>
        current ? { ...current, releases: [], notesUnavailable: false } : current
      ),
  });
}
