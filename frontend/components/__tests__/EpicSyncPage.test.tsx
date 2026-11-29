import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { ThemeProvider } from "@mui/material/styles";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { toast } from "react-toastify";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { EpicEntry, EpicStatus } from "../../api/integrations";
import { createVgtTheme } from "../../theme/createVgtTheme";
import EpicSyncPage from "../EpicSyncPage";

vi.mock("../../hooks/useLabs", () => ({
  useLabs: () => ({ data: [], isError: false }),
  useEnabledLabs: () => new Set(),
}));

vi.mock("react-toastify", () => ({
  toast: { success: vi.fn(), error: vi.fn(), info: vi.fn(), dismiss: vi.fn() },
}));

const navigate = vi.fn();
vi.mock("react-router-dom", async (importOriginal) => ({
  ...(await importOriginal<typeof import("react-router-dom")>()),
  useNavigate: () => navigate,
}));

const getEpicStoreDetails = vi.fn();
vi.mock("../../api/integrations", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../../api/integrations")>()),
  getEpicStoreDetails: (id: string) => getEpicStoreDetails(id),
}));

let entries: EpicEntry[] = [];
let epicStatus: EpicStatus = {
  connected: true,
  displayName: "Jill",
  loginUrl: "https://epic.test",
};
const sync = vi.fn();
const ignoreBulk = vi.fn();
const unignore = vi.fn();
const runJob = vi.fn();
const idleMutation = () => ({ mutateAsync: vi.fn(), isPending: false });
vi.mock("../../hooks/useIntegrations", () => ({
  useEpicStatus: () => ({ data: epicStatus }),
  useEpicEntries: () => ({ data: entries }),
  useSyncEpicEntries: () => ({ mutateAsync: sync, isPending: false }),
  useIgnoreEpicEntry: () => idleMutation(),
  useIgnoreEpicEntries: () => ({ mutateAsync: ignoreBulk, isPending: false }),
  useUnignoreEpicEntry: () => ({ mutateAsync: unignore, isPending: false }),
  useUnlinkEpicEntry: () => idleMutation(),
}));
vi.mock("../../hooks/useJobs", () => ({
  useJobsList: () => ({ data: [] }),
  useRunJob: () => ({ mutateAsync: runJob, isPending: false }),
}));
vi.mock("../RelinkEpicEntryDialog", () => ({
  default: ({ target }: { target: EpicEntry | null }) =>
    target ? <div role="dialog">Relink {target.epicName}</div> : null,
}));

function entry(id: string, name: string, status: EpicEntry["status"]): EpicEntry {
  return {
    epicCatalogItemId: id,
    epicName: name,
    status,
    gameId: status === "no_match" ? null : Number(id.replace(/\D/g, "")) || 1,
    gameName: status === "no_match" ? null : name,
    gameSlug: null,
    gameCoverUrl: null,
    epicCoverUrl: null,
  };
}

function renderPage() {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <ThemeProvider theme={createVgtTheme("light", "normal", "#7c4dff")}>
        <MemoryRouter>
          <EpicSyncPage />
        </MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

const headerCheckbox = () => within(screen.getAllByRole("rowgroup")[0]).getByRole("checkbox");

describe("EpicSyncPage", { timeout: 20_000 }, () => {
  beforeEach(() => {
    vi.clearAllMocks();
    sessionStorage.clear();
    epicStatus = { connected: true, displayName: "Jill", loginUrl: "https://epic.test" };
    sync.mockResolvedValue({ synced: 1, failed: 0, failures: [] });
    ignoreBulk.mockResolvedValue({ ignored: 1, failed: 0, failures: [] });
    entries = [];
  });

  it("has Name, VGT Status and Actions columns and no store status column", () => {
    entries = [entry("a1", "Control", "new")];
    renderPage();

    const head = within(screen.getAllByRole("rowgroup")[0]);
    expect(head.getByText("Name")).toBeInTheDocument();
    expect(head.getByText("VGT Status")).toBeInTheDocument();
    expect(head.getByText("Actions")).toBeInTheDocument();
    expect(screen.queryByText("GOG Status")).not.toBeInTheDocument();
  });

  it("points to Integrations and disables Import while Epic isn't connected", () => {
    epicStatus = { connected: false, displayName: null, loginUrl: "https://epic.test" };
    renderPage();

    expect(screen.getByRole("link", { name: "Settings → Integrations" })).toHaveAttribute(
      "href",
      "/settings/integrations"
    );
    expect(screen.getByRole("button", { name: "Run Import" })).toBeDisabled();
  });

  it("runs the Epic import", async () => {
    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Run Import" }));

    await waitFor(() => expect(runJob).toHaveBeenCalledWith("epic_import"));
  });

  it("shows each status, and only New rows can be selected", () => {
    entries = [
      entry("a1", "New Game", "new"),
      entry("a2", "Synced Game", "up_to_date"),
      entry("a3", "Unmatched Game", "no_match"),
      entry("a4", "Ignored Game", "ignored"),
    ];
    renderPage();

    for (const label of ["New", "Up to date", "No catalog match", "Ignored"]) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    expect(screen.getByRole("checkbox", { name: "New Game" })).toBeEnabled();
    expect(screen.getByRole("checkbox", { name: "Synced Game" })).toBeDisabled();
    expect(screen.getByRole("checkbox", { name: "Unmatched Game" })).toBeDisabled();
  });

  it("syncs one row after confirming, as an owned Epic Games Store copy", async () => {
    entries = [entry("a1", "Control", "new")];
    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Sync" }));
    expect(
      screen.getByText('This will add "Control" to your library (PC, Digital, Epic Games Store).')
    ).toBeInTheDocument();
    fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Sync" }));

    await waitFor(() => expect(sync).toHaveBeenCalledWith(["a1"]));
    expect(toast.success).toHaveBeenCalled();
  });

  it("bulk-syncs the selection", async () => {
    entries = [entry("a1", "One", "new"), entry("a2", "Two", "new")];
    sync.mockResolvedValue({ synced: 2, failed: 0, failures: [] });
    renderPage();

    fireEvent.click(headerCheckbox());
    fireEvent.click(screen.getByRole("button", { name: "Sync selected" }));

    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText(/This will add 2 games to your library/)).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Sync" }));
    await waitFor(() => expect(sync).toHaveBeenCalledWith(["a1", "a2"]));
  });

  it("hides synced and ignored rows but keeps No catalog match", () => {
    entries = [
      entry("a1", "New Game", "new"),
      entry("a2", "Synced Game", "up_to_date"),
      entry("a3", "Unmatched Game", "no_match"),
      entry("a4", "Ignored Game", "ignored"),
    ];
    renderPage();

    fireEvent.click(screen.getByLabelText("Hide synced"));

    expect(screen.getByText("New Game")).toBeInTheDocument();
    expect(screen.getByText("Unmatched Game")).toBeInTheDocument();
    expect(screen.queryByText("Synced Game")).not.toBeInTheDocument();
    expect(screen.queryByText("Ignored Game")).not.toBeInTheDocument();
  });

  it("ignores the selection after confirming", async () => {
    entries = [entry("a1", "New Game", "new")];
    renderPage();

    fireEvent.click(screen.getByRole("checkbox", { name: "New Game" }));
    fireEvent.click(screen.getByRole("button", { name: "Ignore selected" }));
    fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Ignore" }));

    await waitFor(() => expect(ignoreBulk).toHaveBeenCalledWith(["a1"]));
  });

  it("hints to run Import when an un-ignored entry has no catalog match", async () => {
    entries = [entry("a4", "Ignored Game", "ignored")];
    unignore.mockResolvedValue(entry("a4", "Ignored Game", "no_match"));
    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Un-ignore" }));

    await waitFor(() => expect(unignore).toHaveBeenCalledWith("a4"));
    expect(toast.info).toHaveBeenCalled();
  });

  it("lets an unmatched row be linked to a library game", () => {
    entries = [entry("a3", "Unmatched Game", "no_match")];
    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Link to a game in your library" }));

    expect(screen.getByRole("dialog")).toHaveTextContent("Relink Unmatched Game");
    expect(screen.queryByRole("button", { name: "Unlink" })).not.toBeInTheDocument();
  });

  it("adds an unmatched row as a custom game, prefilled from the cached Epic details", async () => {
    entries = [entry("new", "New Game", "new"), entry("a3", "Unmatched Game", "no_match")];
    getEpicStoreDetails.mockResolvedValue({
      name: "Unmatched Game",
      summary: null,
      coverUrl: "https://cdn.epic.test/box.jpg",
    });
    renderPage();

    const buttons = screen.getAllByRole("button", { name: "Add as custom game" });
    expect(buttons).toHaveLength(1);
    fireEvent.click(buttons[0]);

    await waitFor(() =>
      expect(navigate).toHaveBeenCalledWith("/games/add", {
        state: {
          epicPrefill: {
            epicCatalogItemId: "a3",
            name: "Unmatched Game",
            coverUrl: "https://cdn.epic.test/box.jpg",
            summary: undefined,
          },
        },
      })
    );
  });
});
