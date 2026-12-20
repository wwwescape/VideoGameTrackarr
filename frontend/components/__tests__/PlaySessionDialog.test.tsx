import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { PlatformResponse, PlaySession } from "../../api/types";
import PlaySessionDialog from "../PlaySessionDialog";

const platforms: PlatformResponse[] = [
  { id: 1, igdbId: 6, name: "PC (Microsoft Windows)", slug: "win", abbreviation: "PC" },
  { id: 2, igdbId: 167, name: "PlayStation 5", slug: "ps5", abbreviation: "PS5" },
];

const session: PlaySession = {
  id: 5,
  gameId: 7,
  platformId: 2,
  platformName: "PlayStation 5",
  startedAt: "2026-01-10T10:00:00Z",
  endedAt: "2026-01-10T11:30:00Z",
  durationMinutes: 90,
  addToPlaytime: false,
  notes: null,
};

function renderDialog(editing: PlaySession | null = null) {
  const onSubmit = vi.fn();
  render(
    <PlaySessionDialog
      open
      editing={editing}
      ownedPlatforms={platforms}
      steamPlatformIds={new Set([1])}
      onClose={vi.fn()}
      onSubmit={onSubmit}
      isSubmitting={false}
    />
  );
  return { onSubmit, user: userEvent.setup() };
}

const addSwitch = () => screen.getByRole("switch", { name: "Add to playtime" });
const setTime = (label: RegExp, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });

async function pickPlatform(user: ReturnType<typeof userEvent.setup>, name: string) {
  await user.click(screen.getByLabelText(/Platform/));
  await user.click(await screen.findByRole("option", { name }));
}

describe("PlaySessionDialog", () => {
  it("says what the session adds, and sends times with this browser's offset", async () => {
    const { onSubmit, user } = renderDialog();
    await pickPlatform(user, "PlayStation 5");
    setTime(/Started/, "2026-01-10T10:00");
    expect(screen.getByText(/Set an end time/)).toBeInTheDocument();
    setTime(/Ended/, "2026-01-10T11:30");
    expect(screen.getByText(/Adds 1h 30m/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Add" }));

    const values = onSubmit.mock.calls[0][0];
    expect(values).toMatchObject({ platformId: 2, addToPlaytime: true });
    expect(values.startedAt).toMatch(/^2026-01-10T10:00:00[+-]\d{2}:\d{2}$/);
    expect(new Date(values.startedAt).getTime()).toBe(new Date("2026-01-10T10:00").getTime());
  });

  it("starts off for a platform Steam Sync fills in, but can be turned on", async () => {
    const { user } = renderDialog();
    expect(addSwitch()).toBeChecked();

    await pickPlatform(user, "PC (Microsoft Windows)");
    expect(addSwitch()).not.toBeChecked();
    expect(screen.getByText(/Steam Sync already includes/)).toBeInTheDocument();

    await user.click(addSwitch());
    expect(addSwitch()).toBeChecked();
  });

  it("keeps an earlier session out of the playtime unless you add it", async () => {
    const { onSubmit, user } = renderDialog(session);
    expect(addSwitch()).not.toBeChecked();

    await user.click(addSwitch());
    await user.click(screen.getByRole("button", { name: "Save" }));

    expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ addToPlaytime: true }));
  });

  it("refuses an end before the start", async () => {
    const { onSubmit, user } = renderDialog(session);
    setTime(/Ended/, "2026-01-01T10:00");

    await user.click(screen.getByRole("button", { name: "Save" }));

    expect(screen.getByText("The end time must be after the start time.")).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });
});
