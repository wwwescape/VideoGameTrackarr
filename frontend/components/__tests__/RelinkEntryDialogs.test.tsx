import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { ThemeProvider } from "@mui/material/styles";
import { MemoryRouter } from "react-router-dom";
import { toast } from "react-toastify";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { EpicEntry } from "../../api/integrations";
import type { GameDetail } from "../../api/types";
import { createVgtTheme } from "../../theme/createVgtTheme";
import RelinkEpicEntryDialog from "../RelinkEpicEntryDialog";

vi.mock("react-toastify", () => ({
  toast: { success: vi.fn(), error: vi.fn(), info: vi.fn(), dismiss: vi.fn() },
}));

// No debounce in tests — the dialog gates its search on the debounced query.
vi.mock("../../hooks/useDebouncedValue", () => ({
  useDebouncedValue: (value: string) => value,
}));

let searchResults: { id: number; name: string }[] = [];
vi.mock("../../hooks/useGames", () => ({
  useGames: () => ({ data: searchResults, isFetching: false }),
}));

const relinkEpic = vi.fn();
const idleRelink = (fn: (...args: never[]) => unknown) => ({
  mutateAsync: fn,
  isPending: false,
});
vi.mock("../../hooks/useIntegrations", () => ({
  useRelinkEpicEntry: () => idleRelink(relinkEpic),
}));

// The real ManualGameForm is a full page form (cover upload, media fields, IGDB
// suggestions) — too heavy to mount for the dialog's wiring. The stub stands in for
// it: it shows the prefilled name and hands a created game back via onCreated,
// which is exactly the contract the dialog relies on.
vi.mock("../ManualGameForm", () => ({
  default: ({
    initialValues,
    onCreated,
  }: {
    initialValues?: { name?: string };
    onCreated?: (game: GameDetail) => void;
  }) => (
    <div>
      <div>Manual form: {initialValues?.name}</div>
      <button
        type="button"
        onClick={() => onCreated?.({ id: 77, name: initialValues?.name ?? "" } as GameDetail)}
      >
        Create stub game
      </button>
    </div>
  ),
}));

// The search results grid is not under test here — a plain button per result is
// enough to exercise the dialog's pick path.
vi.mock("../GameCard", () => ({
  default: ({
    game,
    contextFunction,
    actionLabel,
  }: {
    game: { id: number; name: string };
    contextFunction?: () => void;
    actionLabel?: string;
  }) => (
    <button type="button" onClick={contextFunction}>
      {actionLabel}: {game.name}
    </button>
  ),
}));

function renderWithTheme(element: React.ReactElement) {
  return render(
    <ThemeProvider theme={createVgtTheme("light", "normal", "#7c4dff")}>
      <MemoryRouter>{element}</MemoryRouter>
    </ThemeProvider>
  );
}

// The clipped-label regression: the shrunk floating label overhangs the input's top
// border by ~9px, and MUI zeroes DialogContent's top padding after a DialogTitle —
// so the label only survives `overflow: hidden` if the field carries top margin.
// jsdom applies the emotion stylesheet, so the computed margin is observable.
function expectSearchFieldHasTopRoom(label: string) {
  const input = screen.getByLabelText(label);
  expect(input).toBeVisible();
  const formControl = input.closest(".MuiFormControl-root") as HTMLElement;
  expect(formControl).not.toBeNull();
  const marginTop = window.getComputedStyle(formControl).marginTop;
  expect(Number.parseFloat(marginTop)).toBeGreaterThanOrEqual(9);
}

function epicEntry(id: string, name: string): EpicEntry {
  return {
    epicCatalogItemId: id,
    epicName: name,
    status: "new",
    gameId: 1,
    gameName: name,
    gameSlug: null,
    gameCoverUrl: null,
    epicCoverUrl: null,
    platformName: null,
  };
}

describe("Relink entry dialogs", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    searchResults = [];
    relinkEpic.mockResolvedValue({});
  });

  describe("RelinkEpicEntryDialog", () => {
    it("creates a new game prefilled with the entry name and relinks the entry to it", async () => {
      const onClose = vi.fn();
      renderWithTheme(
        <RelinkEpicEntryDialog target={epicEntry("abc123", "Control")} onClose={onClose} />
      );

      await screen.findByRole("dialog");
      expect(screen.getByLabelText("Search your library")).toHaveValue("Control");
      expectSearchFieldHasTopRoom("Search your library");

      fireEvent.click(screen.getByRole("button", { name: "Create a new game" }));
      expect(screen.getByText("Manual form: Control")).toBeInTheDocument();
      fireEvent.click(screen.getByRole("button", { name: "Create stub game" }));

      await waitFor(() =>
        expect(relinkEpic).toHaveBeenCalledWith({ epicCatalogItemId: "abc123", gameId: 77 })
      );
      expect(toast.success).toHaveBeenCalledWith("Linked to the new game.", expect.anything());
      expect(onClose).toHaveBeenCalled();
    });
  });
});
