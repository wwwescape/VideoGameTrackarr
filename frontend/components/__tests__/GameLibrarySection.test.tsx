import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { LibraryItem, PlatformResponse, SlipcaseCopy } from "../../api/types";
import { createVgtTheme } from "../../theme/createVgtTheme";
import GameLibrarySection from "../GameLibrarySection";

const updateItem = vi.fn(async (): Promise<unknown> => ({}));
const deleteItem = vi.fn(async () => undefined);
const undoToast = vi.fn();

const mutation = (mutateAsync = vi.fn()) => ({ mutateAsync, isPending: false });
vi.mock("../../hooks/useLibrary", () => ({
  useAddLibraryItem: () => mutation(),
  useUpdateLibraryItem: () => mutation(updateItem),
  useDeleteLibraryItem: () => mutation(deleteItem),
  useAddRom: () => mutation(),
  useReplaceRom: () => mutation(),
  useUpdateRomLabel: () => mutation(),
  useDeleteRom: () => mutation(),
}));
const setContents = vi.fn(async (_args: unknown) => []);
vi.mock("../../hooks/useSlipcases", () => ({ useSetSlipcaseContents: () => mutation(setContents) }));
let gogConnected = false;
vi.mock("../../hooks/useIntegrations", () => ({
  useIntegrationsStatus: () => ({ data: { gogConnected } }),
}));
vi.mock("../GogInstallersDialog", () => ({
  default: ({ gameName }: { gameName: string }) => <div role="dialog">Installers for {gameName}</div>,
}));
vi.mock("../UndoToast", () => ({ showUndoToast: (...args: unknown[]) => undoToast(...args) }));
// The dialog has its own tests; here it only needs to say it opened, and for what, and to
// submit whatever form values a test sets.
let dialogValues: Record<string, unknown> = {};
vi.mock("../LibraryItemDialog", () => ({
  default: ({
    open,
    title,
    onSubmit,
  }: {
    open: boolean;
    title: string;
    onSubmit: (values: Record<string, unknown>, changes: unknown) => void;
  }) =>
    open ? (
      <div role="dialog">
        {title}
        <button onClick={() => onSubmit(dialogValues, { added: [], replaced: [], relabelled: [], removed: [] })}>
          Submit dialog
        </button>
      </div>
    ) : null,
}));

const item = (overrides: Partial<LibraryItem>): LibraryItem =>
  ({
    id: 1,
    gameId: 7,
    platformId: 1,
    platformName: "PlayStation 5",
    platformSlug: "ps5",
    regionId: null,
    regionName: null,
    status: "owned",
    format: "physical",
    digitalStorefront: null,
    edition: null,
    caseType: "standard",
    condition: null,
    whereabouts: "in_collection",
    whereaboutsTo: null,
    whereaboutsDate: null,
    soldPrice: null,
    physicalContents: null,
    mediaCount: null,
    formatOther: null,
    purchasedFrom: null,
    productCode: null,
    location: null,
    isOnSale: false,
    roms: [],
    ...overrides,
  }) as LibraryItem;

const PLATFORMS = [{ id: 1, name: "PlayStation 5", abbreviation: "PS5" }, { id: 2, name: "PC (Microsoft Windows)", abbreviation: "PC" }] as PlatformResponse[];
const ITEMS = [
  item({ id: 2, status: "wishlist", platformId: 2, platformName: "PC (Microsoft Windows)", format: "digital", digitalStorefront: "Steam" }),
  item({ id: 1, edition: "Deluxe", caseType: "steelbook" }),
];

function renderSection(items = ITEMS) {
  render(
    <ThemeProvider theme={createVgtTheme("dark", "normal", "#7c4dff")}>
      <MemoryRouter>
        <GameLibrarySection gameId={7} libraryItems={items} platforms={PLATFORMS} regions={[]} />
      </MemoryRouter>
    </ThemeProvider>
  );
  return userEvent.setup();
}

const row = (name: string) => screen.getByRole("button", { name });

describe("GameLibrarySection", () => {
  beforeEach(() => {
    gogConnected = false;
    updateItem.mockClear();
    undoToast.mockClear();
  });

  it("lists each copy as a row, owned first, with its details", () => {
    renderSection();

    const rows = screen.getAllByRole("button", { name: /PlayStation 5|PC \(Microsoft Windows\)/ });
    expect(rows.map((r) => r.getAttribute("aria-label"))).toEqual(["PlayStation 5", "PC (Microsoft Windows)"]);
    expect(within(row("PlayStation 5")).getByText("Deluxe")).toBeInTheDocument();
    expect(within(row("PlayStation 5")).getByText("Physical · Steelbook")).toBeInTheDocument();
    expect(within(row("PlayStation 5")).getByText("PS5")).toBeInTheDocument();
    expect(within(row("PlayStation 5")).getByText("Owned")).toBeInTheDocument();
    expect(within(row("PC (Microsoft Windows)")).getByText("Digital: Steam")).toBeInTheDocument();
    expect(within(row("PC (Microsoft Windows)")).getByText("Wishlist")).toBeInTheDocument();
  });

  it("shows Steelbook only for a physical copy, and an edition line only when there is one", () => {
    renderSection([item({ id: 3, format: "digital", digitalStorefront: "PlayStation Store", caseType: "steelbook" })]);

    const copy = row("PlayStation 5");
    expect(within(copy).getByText("Digital: PlayStation Store")).toBeInTheDocument();
    expect(copy).not.toHaveTextContent("Steelbook");
    expect(copy.textContent).not.toContain("Deluxe");
  });

  it("shows a standard case with a separate Steelbook as + Steelbook", () => {
    renderSection([item({ id: 4, caseType: "standard_and_steelbook" })]);

    expect(within(row("PlayStation 5")).getByText("Physical · + Steelbook")).toBeInTheDocument();
  });

  it("says when a physical copy came in an outer slipcase", () => {
    renderSection([
      item({ id: 5, caseType: "standard_and_steelbook", outerSlipcase: true }),
      item({ id: 6, platformId: 2, platformName: "PC (Microsoft Windows)", outerSlipcase: true }),
    ]);
    expect(within(row("PlayStation 5")).getByText("Physical · + Steelbook · Outer slipcase")).toBeInTheDocument();
    expect(within(row("PC (Microsoft Windows)")).getByText("Physical · Outer slipcase")).toBeInTheDocument();
  });

  it("says which slipcase a copy is in, or what a slipcase holds", () => {
    const linked = (copyId: number, name: string) => ({ copyId, game: { id: copyId, name } }) as SlipcaseCopy;
    renderSection([
      item({ id: 5, slipcase: linked(9, "Souls Trilogy") }),
      item({
        id: 9,
        platformId: 2,
        platformName: "PC (Microsoft Windows)",
        caseType: "slipcase",
        slipcaseContents: [linked(5, "Souls A"), linked(6, "Souls B")],
      }),
    ]);

    expect(within(row("PlayStation 5")).getByText("In slipcase: Souls Trilogy")).toBeInTheDocument();
    expect(within(row("PC (Microsoft Windows)")).getByText("Physical · Slipcase")).toBeInTheDocument();
    expect(within(row("PC (Microsoft Windows)")).getByText("Inside: Souls A, Souls B")).toBeInTheDocument();
  });

  it("saves a slipcase's games after the copy, only when they changed", async () => {
    const save = async (slipcaseContentIds: number[]) => {
      dialogValues = { platformId: 1, format: "physical", caseType: "slipcase", slipcaseContentIds };
      await user.click(row("PlayStation 5"));
      await user.click(screen.getByRole("button", { name: "Submit dialog" }));
      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    };
    setContents.mockClear();
    updateItem.mockResolvedValue({ id: 1, slipcaseContents: [{ copyId: 5 }, { copyId: 6 }] });
    const user = renderSection();

    await save([6, 5]);
    expect(setContents).not.toHaveBeenCalled();
    expect(updateItem).toHaveBeenCalledWith(
      expect.objectContaining({ input: expect.not.objectContaining({ slipcaseContentIds: expect.anything() }) })
    );

    await save([5]);
    expect(setContents).toHaveBeenCalledWith({ itemId: 1, copyIds: [5] });
    updateItem.mockResolvedValue({});
  });

  it("shows a copy's purchased from, product code and location on one line, only what's set", () => {
    renderSection([
      item({ id: 5, purchasedFrom: "Humble Bundle", productCode: "BLES-01234", location: "Shelf B" }),
      item({ id: 6, platformId: 2, platformName: "PC (Microsoft Windows)", location: "Box 3" }),
    ]);

    const full = within(row("PlayStation 5")).getByTestId("copy-details");
    expect(full).toHaveTextContent("Humble Bundle · BLES-01234 · Shelf B");
    expect(within(full).getByLabelText("Product code: BLES-01234")).toBeInTheDocument();
    expect(within(row("PC (Microsoft Windows)")).getByTestId("copy-details")).toHaveTextContent(/^Box 3$/);
  });

  it("shows a physical copy's condition on its format line, and never a digital one's", () => {
    renderSection([
      item({ id: 9, caseType: "steelbook", condition: "like_new" }),
      item({ id: 10, platformId: 2, platformName: "PC (Microsoft Windows)", format: "digital", condition: "sealed" }),
    ]);

    expect(within(row("PlayStation 5")).getByText("Physical · Steelbook · Like New")).toBeInTheDocument();
    expect(row("PC (Microsoft Windows)")).not.toHaveTextContent("Sealed");
  });

  it("sends a cleared condition as null so the update clears it", async () => {
    const user = renderSection([item({ id: 11, condition: "good" })]);
    dialogValues = { platformId: 1, format: "physical" };

    await user.click(row("PlayStation 5"));
    await user.click(screen.getByRole("button", { name: "Submit dialog" }));

    expect(updateItem).toHaveBeenCalledWith({ itemId: 11, input: expect.objectContaining({ condition: null }) });
  });

  it("puts sold, traded and lost copies under No longer in collection, with their whereabouts", () => {
    renderSection([
      item({ id: 12, whereabouts: "sold", whereaboutsTo: "CEX", whereaboutsDate: "2026-12-03", soldPrice: 12 }),
      item({ id: 13, platformId: 2, platformName: "PC (Microsoft Windows)" }),
    ]);

    const gone = screen.getByTestId("gone-copies");
    expect(screen.getByText("No longer in collection")).toBeInTheDocument();
    const sold = within(gone).getByRole("button", { name: "PlayStation 5" });
    expect(within(sold).getByTestId("copy-whereabouts")).toHaveTextContent(/^Sold to CEX · .*2026 · .*12/);
    expect(within(sold).getByText("Sold")).toBeInTheDocument();
    expect(within(gone).queryByRole("button", { name: "PC (Microsoft Windows)" })).not.toBeInTheDocument();
    expect(within(row("PC (Microsoft Windows)")).getByText("Owned")).toBeInTheDocument();
  });

  it("keeps a loaned copy with the rest and says who has it", () => {
    renderSection([item({ id: 14, whereabouts: "loaned", whereaboutsTo: "Sam" })]);

    expect(screen.queryByTestId("gone-copies")).not.toBeInTheDocument();
    expect(within(row("PlayStation 5")).getByTestId("copy-whereabouts")).toHaveTextContent(/^Loaned to Sam$/);
    expect(within(row("PlayStation 5")).getByText("Loaned")).toBeInTheDocument();
  });

  it("shows no details line for a copy without any", () => {
    renderSection([item({ id: 7 })]);

    expect(within(row("PlayStation 5")).queryByTestId("copy-details")).not.toBeInTheDocument();
  });

  it("sends a cleared purchased from, product code or location as null so the update clears it", async () => {
    const user = renderSection([item({ id: 8, purchasedFrom: "eBay", productCode: "SLES-50330", location: "Shelf A" })]);
    dialogValues = { platformId: 1, format: "physical", productCode: "SLES-50330" };

    await user.click(row("PlayStation 5"));
    await user.click(screen.getByRole("button", { name: "Submit dialog" }));

    expect(updateItem).toHaveBeenCalledWith({
      itemId: 8,
      input: expect.objectContaining({ purchasedFrom: null, productCode: "SLES-50330", location: null }),
    });
  });

  it("spells out a wishlisted copy's sale on its own line", () => {
    renderSection([
      item({ id: 4, status: "wishlist", isOnSale: true, salePriceAmount: 19.99, salePriceCurrency: "USD", saleShopName: "Steam", saleCut: 60 }),
    ]);

    expect(within(row("PlayStation 5")).getByText("On sale: $19.99 at Steam (-60%)")).toBeInTheDocument();
  });

  it("says so when the game isn't in the library", () => {
    renderSection([]);

    expect(screen.getByText("Not in your library yet.")).toBeInTheDocument();
  });

  it("opens a copy's dialog from its row", async () => {
    const user = renderSection();

    await user.click(row("PlayStation 5"));

    expect(screen.getByRole("dialog")).toHaveTextContent("Update game in your collection");
  });

  it("adds a copy to the wishlist from Add copy", async () => {
    const user = renderSection();

    await user.click(screen.getByRole("button", { name: "Add copy" }));
    await user.click(screen.getByRole("menuitem", { name: "To your wishlist" }));

    expect(screen.getByRole("dialog")).toHaveTextContent("Add game to your wishlist");
  });

  it("moves a copy to the wishlist without opening it", async () => {
    const user = renderSection();

    await user.click(within(row("PlayStation 5")).getByRole("button", { name: "Move to wishlist" }));

    expect(updateItem).toHaveBeenCalledWith({ itemId: 1, input: { status: "wishlist" } });
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("removes a copy with an undo", async () => {
    const user = renderSection();

    await user.click(within(row("PC (Microsoft Windows)")).getByRole("button", { name: "Remove" }));

    expect(undoToast).toHaveBeenCalledWith("Entry removed from your wishlist", expect.any(Function), 5000);
    expect(screen.queryByRole("button", { name: "PC (Microsoft Windows)" })).toBeNull();
  });
  it("hides Offline installers while GOG isn't connected", () => {
    const gogCopy = item({
      id: 3,
      platformId: 2,
      platformName: "PC (Microsoft Windows)",
      format: "digital",
      digitalStorefront: "GOG",
    });
    const steamCopy = item({ id: 4, format: "digital", digitalStorefront: "Steam" });

    renderSection([gogCopy, steamCopy]);
    expect(screen.queryByRole("button", { name: "Offline installers" })).not.toBeInTheDocument();
  });

  it("opens the installers for the GOG copy", async () => {
    gogConnected = true;
    const gogCopy = item({
      id: 3,
      platformId: 2,
      platformName: "PC (Microsoft Windows)",
      format: "digital",
      digitalStorefront: "GOG",
    });
    const user = renderSection([gogCopy, item({ id: 4, format: "digital", digitalStorefront: "Steam" })]);

    const buttons = screen.getAllByRole("button", { name: "Offline installers" });
    expect(buttons).toHaveLength(1);
    await user.click(buttons[0]);

    expect(screen.getByRole("dialog")).toHaveTextContent("Installers for");
  });
});
