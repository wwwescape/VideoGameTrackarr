import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ToysToLifeItemSummary } from "../../api/types";
import { createVgtTheme } from "../../theme/createVgtTheme";
import ToysToLifeLinePage from "../ToysToLifeLinePage";

// jsdom doesn't implement ResizeObserver, which the card grids need to mount.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
vi.stubGlobal("ResizeObserver", ResizeObserverStub);

const skylander = (
  id: number,
  setNumber: string,
  name: string,
  element: string | null,
  variant: string | null = null
): ToysToLifeItemSummary =>
  ({
    id,
    uuid: `uuid-${id}`,
    line: "skylanders",
    setNumber,
    name,
    packType: "Skylander",
    franchise: "Skylanders",
    series: null,
    element,
    variant,
    minifigures: null,
    platformName: null,
    platformIgdbId: null,
    igdbId: null,
    gameIgdbId: 1585,
    worksWithIgdbIds: [],
    modelNumber: null,
    imageUrl: null,
    owned: false,
    wishlisted: false,
    rating: null,
  }) as ToysToLifeItemSummary;

const items = [
  skylander(1, "SL1S001", "Bash", "Earth"),
  skylander(2, "SL1S002", "Legendary Bash", "Earth", "Legendary"),
  skylander(3, "SL1S010", "Eruptor", "Fire"),
  skylander(4, "SL1S011", "Kaos", "Kaos"),
];

vi.mock("../../hooks/useToysToLife", () => ({
  useToysToLifeItems: () => ({ data: items, isLoading: false, isError: false }),
  useToysToLifeLines: () => ({ data: [] }),
}));

const theme = createVgtTheme("light", "normal", "#7c4dff");

const renderPage = () => {
  render(
    <ThemeProvider theme={theme}>
      <MemoryRouter initialEntries={["/toys-to-life/skylanders"]}>
        <Routes>
          <Route path="/toys-to-life/:line" element={<ToysToLifeLinePage />} />
        </Routes>
      </MemoryRouter>
    </ThemeProvider>
  );
  return userEvent.setup();
};

const tableRows = () =>
  within(screen.getByRole("table"))
    .getAllByRole("row")
    .slice(1)
    .map((row) => row.getAttribute("aria-label") ?? within(row).getAllByRole("cell")[0].textContent);

const openFilters = async (user: ReturnType<typeof userEvent.setup>) => {
  await user.click(screen.getByRole("button", { name: "Filter" }));
  return screen.getByRole("dialog");
};

const closeFilters = async (user: ReturnType<typeof userEvent.setup>) => {
  await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Close" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
};

beforeEach(() => {
  window.sessionStorage.clear();
});

describe("ToysToLifeLinePage for Skylanders", { timeout: 20_000 }, () => {
  it("shows each toy's element on its card, with an Element column instead of Franchise", async () => {
    const user = renderPage();

    // Bash and Legendary Bash.
    expect(screen.getAllByText("Skylander · Earth")).toHaveLength(2);
    await user.click(screen.getByRole("button", { name: "View" }));
    await user.click(screen.getByRole("menuitem", { name: "Table" }));

    const table = screen.getByRole("table");
    expect(within(table).getByRole("columnheader", { name: /Element/ })).toBeInTheDocument();
    // Every toy is "Skylanders", so the column would say nothing.
    expect(within(table).queryByRole("columnheader", { name: /Franchise/ })).not.toBeInTheDocument();
  });

  it("filters by element, in the games' order, and by variant", async () => {
    const user = renderPage();
    await user.click(screen.getByRole("button", { name: "View" }));
    await user.click(screen.getByRole("menuitem", { name: "Table" }));

    let dialog = await openFilters(user);
    const elements = within(dialog).getByRole("group", { name: "Element" });
    expect(within(elements).getAllByRole("button").map((button) => button.textContent)).toEqual([
      "All",
      "Earth",
      "Fire",
      "Kaos",
    ]);
    await user.click(within(elements).getByRole("button", { name: "Earth" }));
    await closeFilters(user);
    expect(tableRows()).toHaveLength(2);

    dialog = await openFilters(user);
    await user.click(within(dialog).getByRole("combobox", { name: "Variant" }));
    await user.click(screen.getByRole("option", { name: "Standard (no variant)" }));
    await closeFilters(user);
    expect(tableRows()).toHaveLength(1);
  });
});
