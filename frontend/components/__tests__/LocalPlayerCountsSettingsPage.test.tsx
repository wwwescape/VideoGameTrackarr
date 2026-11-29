import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { JobSummary } from "../../api/types";
import LocalPlayerCountsSettingsPage from "../LocalPlayerCountsSettingsPage";

let labOn = true;
vi.mock("../../hooks/useLabs", () => ({
  useLabs: () => ({
    data: [{ id: "local_player_counts", enabled: labOn }],
    isError: false,
    isFetchedAfterMount: true,
    fetchStatus: "idle",
  }),
  useEnabledLabs: () => new Set(labOn ? ["local_player_counts"] : []),
}));
const askedFor: string[] = [];
vi.mock("../../hooks/useIgdbImport", () => ({
  useJobStatus: (jobId: string) => {
    askedFor.push(jobId);
    return {
      data: {
        id: jobId,
        run: {
          status: "idle",
          startedAt: null,
          finishedAt: null,
          result: null,
          error: null,
          progress: null,
        },
        schedule: { enabled: false, cronExpression: null, nextRunAt: null, timezone: "UTC" },
        lastRun: null,
      } as unknown as JobSummary,
    };
  },
}));
const lookUpAgain = vi.fn(() => Promise.resolve());
vi.mock("../../api/localPlayerCounts", () => ({
  lookUpPlayerCountsAgain: () => lookUpAgain(),
}));
vi.mock("../JobsSection", () => ({
  JobCard: ({ job }: { job: JobSummary }) => <div>Job card: {job.id}</div>,
}));
vi.mock("../SettingsFrame", () => ({
  default: ({ children, description }: { children: React.ReactNode; description: string }) => (
    <div>
      <p>{description}</p>
      {children}
    </div>
  ),
}));

function renderPage() {
  const router = createMemoryRouter(
    [
      { path: "/settings/local-player-counts", element: <LocalPlayerCountsSettingsPage /> },
      { path: "/settings/labs", element: <div>Labs page</div> },
    ],
    { initialEntries: ["/settings/local-player-counts"] }
  );
  render(
    <QueryClientProvider client={new QueryClient()}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  );
  return router;
}

describe("LocalPlayerCountsSettingsPage", () => {
  beforeEach(() => {
    labOn = true;
    askedFor.length = 0;
    lookUpAgain.mockClear();
  });

  it("explains where the count comes from and holds the Fill in player counts job", () => {
    renderPage();

    expect(
      screen.getByText(/Where the Players filter's local player count comes from/)
    ).toBeInTheDocument();
    expect(screen.getByText("Job card: players_fill")).toBeInTheDocument();
    expect(askedFor).toContain("players_fill");
  });

  it("looks them all up again from its button", async () => {
    renderPage();

    await userEvent.click(screen.getByRole("button", { name: "Look them all up again" }));

    expect(lookUpAgain).toHaveBeenCalledTimes(1);
  });

  it("sends you to Labs while the Local Player Counts lab is off", () => {
    labOn = false;
    const router = renderPage();

    expect(router.state.location.pathname).toBe("/settings/labs");
    expect(screen.queryByText(/Job card/)).not.toBeInTheDocument();
  });
});
