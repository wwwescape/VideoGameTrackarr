import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { WhatsNewInfo } from "../../api/types";
import ChristmasGreeting from "../ChristmasGreeting";

let theme = { christmasDay: true, turnedOff: false };
let whatsNew: { data?: Partial<WhatsNewInfo>; isLoading: boolean };
const copyText = vi.fn(async () => undefined);
vi.mock("../../hooks/useSnowfall", () => ({ useSnowfall: () => theme }));
vi.mock("../../hooks/useVersion", () => ({ useWhatsNew: () => whatsNew }));
vi.mock("../../utils/clipboard", () => ({ copyText: (...args: []) => copyText(...args) }));

const greeting = () => screen.queryByRole("dialog", { name: /Merry Christmas/ });

describe("ChristmasGreeting", () => {
  beforeEach(() => {
    const items = new Map<string, string>();
    vi.stubGlobal("localStorage", {
      getItem: (key: string) => items.get(key) ?? null,
      setItem: (key: string, value: string) => void items.set(key, value),
    });
    theme = { christmasDay: true, turnedOff: false };
    whatsNew = { data: { releases: [], notesUnavailable: false }, isLoading: false };
  });

  it("greets once, and shares the app's address", async () => {
    const user = userEvent.setup();
    const { unmount } = render(<ChristmasGreeting />);
    expect(greeting()).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Copy link" }));
    expect(copyText).toHaveBeenCalledWith("https://github.com/wwwescape/VideoGameTrackarr");
    expect(await screen.findByRole("button", { name: "Link copied" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Happy gaming!" }));
    await waitFor(() => expect(greeting()).not.toBeInTheDocument());
    unmount();
    render(<ChristmasGreeting />);
    expect(greeting()).not.toBeInTheDocument();
  });

  it("stays away on other days, and when the Christmas theme is turned off", () => {
    theme = { christmasDay: false, turnedOff: false };
    const { rerender } = render(<ChristmasGreeting />);
    expect(greeting()).not.toBeInTheDocument();
    theme = { christmasDay: true, turnedOff: true };
    rerender(<ChristmasGreeting />);
    expect(greeting()).not.toBeInTheDocument();
  });

  it("waits for What's New", () => {
    whatsNew = { isLoading: true };
    const { rerender } = render(<ChristmasGreeting />);
    expect(greeting()).not.toBeInTheDocument();
    whatsNew = { data: { releases: [], notesUnavailable: true }, isLoading: false };
    rerender(<ChristmasGreeting />);
    expect(greeting()).not.toBeInTheDocument();
    whatsNew = { data: { releases: [], notesUnavailable: false }, isLoading: false };
    rerender(<ChristmasGreeting />);
    expect(greeting()).toBeInTheDocument();
  });
});
