import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import type { ToysToLifeItemSummary, ToysToLifeWorksWithGame, ToysToLifeWorksWithSection } from "../../api/types";
import ToysToLifeWorksWith from "../ToysToLifeWorksWith";
import ToysToLifeWorksWithSectionView from "../ToysToLifeWorksWithSection";

const game = (overrides: Partial<ToysToLifeWorksWithGame>): ToysToLifeWorksWithGame => ({
  name: "Mario Kart 8 Deluxe",
  igdbId: 26764,
  platformName: "Nintendo Switch",
  platformIgdbId: 130,
  usage: "Unlocks a Mii racing suit.",
  slug: null,
  uuid: null,
  ...overrides,
});

const item = (index: number): ToysToLifeItemSummary & { usages: string[] } =>
  ({
    id: index,
    line: "amiibo",
    setNumber: `AMF${String(index).padStart(4, "0")}`,
    name: `Amiibo ${index}`,
    packType: "Figure",
    franchise: "Super Mario",
    series: "Super Mario Bros.",
    imageUrl: null,
    owned: false,
    wishlisted: false,
    gameIgdbId: null,
    worksWithIgdbIds: [26764],
    usages: ["Unlocks a Mii racing suit."],
  }) as unknown as ToysToLifeItemSummary & { usages: string[] };

describe("ToysToLifeWorksWith", () => {
  it("groups the games by platform, linking the ones in your library", () => {
    render(
      <MemoryRouter>
        <ToysToLifeWorksWith
          games={[
            game({ name: "Super Smash Bros. for Wii U", igdbId: 2161, platformName: "Wii U", platformIgdbId: 41 }),
            game({ slug: "mario-kart-8-deluxe", uuid: "abc" }),
            game({ name: "niconico app", igdbId: null, usage: null }),
          ]}
        />
      </MemoryRouter>
    );

    expect(screen.getByRole("heading", { name: "Works with" })).toBeInTheDocument();
    const switchList = screen.getByRole("list", { name: "Nintendo Switch" });
    expect(within(switchList).getByRole("link", { name: "Mario Kart 8 Deluxe" })).toBeInTheDocument();
    expect(within(switchList).getByText("niconico app").closest("a")).toBeNull();
    expect(within(screen.getByRole("list", { name: "Wii U" })).getByText("Super Smash Bros. for Wii U")).toBeInTheDocument();
  });

  it("says so when no games are known", () => {
    render(
      <MemoryRouter>
        <ToysToLifeWorksWith games={[]} />
      </MemoryRouter>
    );

    expect(screen.getByText("No games known for this amiibo.")).toBeInTheDocument();
  });
});

describe("ToysToLifeWorksWithSection", () => {
  const section = {
    line: "amiibo",
    lineName: "amiibo",
    items: Array.from({ length: 15 }, (_, index) => item(index + 1)),
  } as unknown as ToysToLifeWorksWithSection;

  it("shows the first dozen, then all of them", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ToysToLifeWorksWithSectionView section={section} />
      </MemoryRouter>
    );

    expect(screen.getByText("Amiibo 12")).toBeInTheDocument();
    expect(screen.queryByText("Amiibo 13")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Show all 15" }));
    expect(screen.getByText("Amiibo 15")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Show fewer" })).toBeInTheDocument();
  });
});
