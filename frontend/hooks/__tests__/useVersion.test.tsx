import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as versionApi from "../../api/version";
import { offlinePersistOptions } from "../../offline/queryPersistence";
import { useWhatsNew } from "../useVersion";

const ANSWER = { currentVersion: "2.7.0", releases: [], notesUnavailable: false, releaseUrl: "u" };

afterEach(() => {
  vi.restoreAllMocks();
});

describe("useWhatsNew", () => {
  it("asks the server despite an answer saved before an upgrade, and doesn't save the new one", async () => {
    const getWhatsNew = vi.spyOn(versionApi, "getWhatsNew").mockResolvedValue(ANSWER);
    const queryClient = new QueryClient();
    queryClient.setQueryData(["whatsNew"], { ...ANSWER, currentVersion: "2.6.0" });
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );

    const { result } = renderHook(() => useWhatsNew(), { wrapper });

    await waitFor(() => expect(result.current.data?.currentVersion).toBe("2.7.0"));
    expect(getWhatsNew).toHaveBeenCalledTimes(1);
    const query = queryClient.getQueryCache().find({ queryKey: ["whats-new"] })!;
    expect(offlinePersistOptions.dehydrateOptions?.shouldDehydrateQuery?.(query)).toBe(false);
  });
});
