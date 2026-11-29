import { render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { JobSummary } from "../../api/types";
import ConnectorsSettingsPage from "../ConnectorsSettingsPage";

let labOn = true;
vi.mock("../../hooks/useLabs", () => ({
  useLabs: () => ({
    data: [{ id: "connectors", enabled: labOn }],
    isError: false,
    isFetchedAfterMount: true,
    fetchStatus: "idle",
  }),
  useEnabledLabs: () => new Set(labOn ? ["connectors"] : []),
}));
vi.mock("../../hooks/useIgdbImport", () => ({
  useJobStatus: (jobId: string) => ({ data: { id: jobId } as unknown as JobSummary }),
}));
vi.mock("../JobsSection", () => ({
  JobCard: ({ job }: { job: JobSummary }) => <div>Job card: {job.id}</div>,
}));
vi.mock("../ConnectorsSection", () => ({ default: () => <div>Connectors list</div> }));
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
      { path: "/settings/connectors", element: <ConnectorsSettingsPage /> },
      { path: "/settings/labs", element: <div>Labs page</div> },
    ],
    { initialEntries: ["/settings/connectors"] }
  );
  render(<RouterProvider router={router} />);
}

describe("ConnectorsSettingsPage", () => {
  beforeEach(() => {
    labOn = true;
  });

  it("lists the connectors and the Nintendo title list job", () => {
    renderPage();

    expect(screen.getByText(/Each connector has its own address/)).toBeInTheDocument();
    expect(screen.getByText("Connectors list")).toBeInTheDocument();
    expect(screen.getByText("Job card: nintendo_titledb")).toBeInTheDocument();
  });

  it("sends you to Settings → Labs while the lab is off", async () => {
    labOn = false;
    renderPage();

    expect(await screen.findByText("Labs page")).toBeInTheDocument();
    expect(screen.queryByText("Connectors list")).not.toBeInTheDocument();
  });
});
