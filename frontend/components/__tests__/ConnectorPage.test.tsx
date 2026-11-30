import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Connector, ConnectorGameEntry, JobSummary } from "../../api/types";
import ConnectorPage from "../ConnectorPage";

vi.mock("../../hooks/useLabs", () => ({
  useLabs: () => ({
    data: [{ id: "connectors", enabled: true }],
    isError: false,
    isFetchedAfterMount: true,
    fetchStatus: "idle",
  }),
  useEnabledLabs: () => new Set(["connectors"]),
}));

const connector = (overrides: Partial<Connector>): Connector => ({
  id: 1,
  name: "Nintendo Switch",
  slug: "switch",
  kind: "nx_remote_launcher",
  platformId: null,
  mediaFormat: null,
  digitalStorefront: null,
  wishlist: false,
  absentMode: "note",
  lastSyncAt: null,
  lastSyncResult: null,
  devices: [],
  enabled: true,
  titleListReady: false,
  presentCount: 0,
  absentCount: 0,
  ...overrides,
});

const game = (overrides: Partial<ConnectorGameEntry>): ConnectorGameEntry => ({
  externalId: "a",
  name: "Hades",
  gameId: 7,
  gameName: "Hades",
  gameSlug: "hades",
  gameUuid: "u-1",
  present: true,
  ...overrides,
});

let connectors: Connector[] = [];
let games: ConnectorGameEntry[] = [];
const mutation = () => ({ mutate: vi.fn(), isPending: false });
vi.mock("../../hooks/useConnectors", () => ({
  useConnectors: () => ({ data: connectors, isLoading: false }),
  useConnectorGames: () => ({ data: games, isLoading: false }),
  useUpdateConnector: () => mutation(),
  useDeleteConnector: () => mutation(),
  useImportConnectorGames: () => mutation(),
  useRevokeConnectorDevice: () => mutation(),
  useSetConnectorEnabled: () => mutation(),
}));
vi.mock("../../hooks/usePlatforms", () => ({ usePlatforms: () => ({ data: [] }) }));
vi.mock("../../hooks/useIgdbImport", () => ({
  useJobStatus: (jobId: string) => ({ data: { id: jobId } as unknown as JobSummary }),
}));
vi.mock("../JobsSection", () => ({
  JobCard: ({ job }: { job: JobSummary }) => <div>Job card: {job.id}</div>,
}));
vi.mock("../ConnectorDialog", () => ({ default: () => null }));
vi.mock("../SettingsFrame", () => ({
  default: ({
    children,
    description,
    toolbarEnd,
  }: {
    children: React.ReactNode;
    description: React.ReactNode;
    toolbarEnd: React.ReactNode;
  }) => (
    <div>
      <div>{description}</div>
      <div>{toolbarEnd}</div>
      {children}
    </div>
  ),
}));

function renderPage(id = "1") {
  const router = createMemoryRouter(
    [
      { path: "/settings/connectors/:connectorId", element: <ConnectorPage /> },
      { path: "/settings/connectors", element: <div>Connectors list</div> },
    ],
    { initialEntries: [`/settings/connectors/${id}`] }
  );
  render(<RouterProvider router={router} />);
}

describe("ConnectorPage", () => {
  beforeEach(() => {
    connectors = [
      connector({}),
      connector({ id: 2, name: "Steam Deck", slug: "steam-deck", kind: "custom" }),
      connector({ id: 3, name: "Battle.net", slug: "battlenet", kind: "csv" }),
      connector({ id: 4, name: "Old Deck", slug: "old-deck", kind: "custom", enabled: false }),
    ];
    games = [];
  });

  it("holds the Switch's title list job, with a note until it's downloaded, and no Delete", () => {
    renderPage("1");

    expect(screen.getByText("Nintendo title list")).toBeInTheDocument();
    expect(screen.getByText(/isn't downloaded yet/)).toBeInTheDocument();
    expect(screen.getByText("Job card: nintendo_titledb")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Delete" })).not.toBeInTheDocument();
    expect(screen.getByText("Devices")).toBeInTheDocument();
  });

  it("gives a custom connector its address, devices and how-to, and lets it be deleted", () => {
    renderPage("2");

    expect(screen.getByText(/\/api\/connect\/steam-deck$/)).toBeInTheDocument();
    expect(screen.getByText("How to connect")).toBeInTheDocument();
    expect(screen.queryByText("Nintendo title list")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete" })).toBeInTheDocument();
  });

  it("gives a CSV connector its file picker and no device sections", () => {
    renderPage("3");

    expect(screen.getByRole("heading", { name: "Import a CSV file" })).toBeInTheDocument();
    expect(screen.queryByText("Devices")).not.toBeInTheDocument();
    expect(screen.queryByText("How to connect")).not.toBeInTheDocument();
  });

  it("lists the games it reported, linked to the library, and filters them", async () => {
    games = [
      game({}),
      game({ externalId: "b", name: "Gone", gameName: "Gone", gameSlug: "gone", gameUuid: "u-2", present: false }),
      game({ externalId: "c", name: "Deleted", gameId: null, gameName: null, gameSlug: null, gameUuid: null }),
    ];
    renderPage("2");

    expect(screen.getByRole("link", { name: "Hades" })).toHaveAttribute("href", "/game/hades");
    expect(screen.getByText("No longer in your library")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "No longer reported" }));

    expect(screen.getByRole("link", { name: "Gone" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Hades" })).not.toBeInTheDocument();
  });

  it("sends a disabled connector back to the list", () => {
    renderPage("4");

    expect(screen.getByText("Connectors list")).toBeInTheDocument();
  });

  it("sends an unknown connector back to the list", () => {
    renderPage("99");

    expect(screen.getByText("Connectors list")).toBeInTheDocument();
  });
});
