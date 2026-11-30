import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Connector } from "../../api/types";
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

let connectors: Connector[] = [];
const setEnabled = vi.fn();
const mutation = { mutate: vi.fn(), isPending: false };
vi.mock("../../hooks/useConnectors", () => ({
  useConnectors: () => ({ data: connectors, isLoading: false }),
  useCreateConnector: () => mutation,
  useSetConnectorEnabled: () => ({ mutate: setEnabled, isPending: false }),
}));
vi.mock("../ConnectorDialog", () => ({ default: () => <div role="dialog">Add a connector dialog</div> }));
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
    setEnabled.mockClear();
    connectors = [
      connector({ devices: [{ id: 1, name: "Switch", createdAt: "", lastSeenAt: null }], presentCount: 42 }),
      connector({ id: 2, name: "Steam Deck", slug: "steam-deck", kind: "custom" }),
      connector({ id: 3, name: "Battle.net", slug: "battlenet", kind: "csv", enabled: false }),
    ];
  });

  it("puts Add a connector above the list", () => {
    renderPage();

    const add = screen.getByRole("button", { name: "Add a connector" });
    const firstRow = screen.getByRole("link", { name: /Nintendo Switch/ });
    expect(add.compareDocumentPosition(firstRow) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("opens an enabled connector's page from its row, with a short summary", () => {
    renderPage();

    const row = screen.getByRole("link", { name: /Nintendo Switch/ });
    expect(row).toHaveAttribute("href", "/settings/connectors/1");
    expect(within(row).getByText("Built in")).toBeInTheDocument();
    expect(within(row).getByText(/42 games · 1 device/)).toBeInTheDocument();
  });

  it("doesn't link a disabled connector, but its switch still works", async () => {
    renderPage();

    expect(screen.queryByRole("link", { name: /Battle.net/ })).not.toBeInTheDocument();
    expect(screen.getByText("Battle.net")).toBeInTheDocument();
    expect(screen.getByText("Off")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("switch", { name: "Turn Battle.net on or off" }));

    expect(setEnabled).toHaveBeenCalledWith({ id: 3, enabled: true }, expect.anything());
  });

  it("opens the add dialog", async () => {
    renderPage();

    await userEvent.click(screen.getByRole("button", { name: "Add a connector" }));

    expect(screen.getByRole("dialog")).toHaveTextContent("Add a connector dialog");
  });

  it("sends you to Settings → Labs while the lab is off", async () => {
    labOn = false;
    renderPage();

    expect(await screen.findByText("Labs page")).toBeInTheDocument();
  });
});
