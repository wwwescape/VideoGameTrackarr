import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { WhatsNewInfo } from "../../api/types";
import type { SeasonId } from "../../utils/seasons";
import SeasonalGreeting from "../SeasonalGreeting";

let theme: { greeting: SeasonId | null };
let whatsNew: { data?: Partial<WhatsNewInfo>; isLoading: boolean };
const copyText = vi.fn(async () => undefined);
vi.mock("../../hooks/useSeasonalTheme", () => ({ useSeasonalTheme: () => theme }));
vi.mock("../../hooks/useVersion", () => ({ useWhatsNew: () => whatsNew }));
vi.mock("../../utils/clipboard", () => ({ copyText: (...args: []) => copyText(...args) }));

const greeting = () => screen.queryByRole("dialog", { name: /Merry Christmas/ });

describe("SeasonalGreeting", () => {
  beforeEach(() => {
    const items = new Map<string, string>();
    vi.stubGlobal("localStorage", {
      getItem: (key: string) => items.get(key) ?? null,
      setItem: (key: string, value: string) => void items.set(key, value),
    });
    theme = { greeting: "christmas" };
    whatsNew = { data: { releases: [], notesUnavailable: false }, isLoading: false };
  });

  it("greets once, and shares the app's address", async () => {
    const user = userEvent.setup();
    const { unmount } = render(<SeasonalGreeting />);
    expect(greeting()).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Copy link" }));
    expect(copyText).toHaveBeenCalledWith("https://github.com/wwwescape/VideoGameTrackarr");
    expect(await screen.findByRole("button", { name: "Link copied" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Happy gaming!" }));
    await waitFor(() => expect(greeting()).not.toBeInTheDocument());
    unmount();
    render(<SeasonalGreeting />);
    expect(greeting()).not.toBeInTheDocument();
  });

  it("stays away when there is nothing to greet for", () => {
    theme = { greeting: null };
    render(<SeasonalGreeting />);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("greets for each event in its own words, even after another one's", async () => {
    const user = userEvent.setup();
    const { rerender } = render(<SeasonalGreeting />);
    for (const [event, title] of [
      ["christmas", /Merry Christmas/],
      ["newYear", /Happy New Year/],
      ["halloween", /Happy Halloween/],
    ] as const) {
      theme = { greeting: event };
      rerender(<SeasonalGreeting />);
      expect(screen.getByRole("dialog", { name: title })).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: "Happy gaming!" }));
      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    }
  });

  it("waits for What's New", () => {
    whatsNew = { isLoading: true };
    const { rerender } = render(<SeasonalGreeting />);
    expect(greeting()).not.toBeInTheDocument();
    whatsNew = { data: { releases: [], notesUnavailable: true }, isLoading: false };
    rerender(<SeasonalGreeting />);
    expect(greeting()).not.toBeInTheDocument();
    whatsNew = { data: { releases: [], notesUnavailable: false }, isLoading: false };
    rerender(<SeasonalGreeting />);
    expect(greeting()).toBeInTheDocument();
  });
});
