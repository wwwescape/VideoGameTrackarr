import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import Settings from "../Settings";

// Lab features stay off here; Settings → Labs and the Game Shelf have their own tests.
vi.mock("../../hooks/useLabs", () => ({
  useLabs: () => ({ data: [], isError: false }),
  useEnabledLabs: () => new Set(),
}));

// No usable localStorage in this test environment, and the theme providers read it when they
// load, so a small in-memory one goes in before anything imports them.
vi.hoisted(() => {
  const items = new Map<string, string>();
  const storage = {
    get length() {
      return items.size;
    },
    clear: () => items.clear(),
    getItem: (key: string) => items.get(key) ?? null,
    key: (index: number) => Array.from(items.keys())[index] ?? null,
    removeItem: (key: string) => void items.delete(key),
    setItem: (key: string, value: string) => void items.set(key, String(value)),
  };
  Object.defineProperty(globalThis, "localStorage", { value: storage, configurable: true });
});

const toggleColorMode = vi.fn();
const toggleContrast = vi.fn();
const logout = vi.fn();
const changePassword = vi.fn(async () => undefined);

vi.mock("../../hooks/useAuth", () => ({
  useCurrentUser: () => ({ data: { username: "admin" } }),
  useLogout: () => ({ mutate: logout }),
  useChangePassword: () => ({ mutateAsync: changePassword, isPending: false, reset: vi.fn() }),
}));
let season: string | null = null;
const setSeasonalTheme = vi.fn();
vi.mock("../../hooks/useSeasonalTheme", () => ({
  useSeasonalTheme: () => ({ season, enabled: true, setEnabled: setSeasonalTheme }),
}));
vi.mock("../../theme/ColorModeProvider", () => ({
  useColorMode: () => ({
    mode: "dark",
    contrast: "normal",
    toggleColorMode,
    toggleContrast,
    accentColor: "#7c4dff",
    setAccentColor: vi.fn(),
    resetAccentColor: vi.fn(),
  }),
}));
// Their own tests cover them; here they only need to sit in their rows.
vi.mock("../DataManagementSection", () => ({ default: () => <div>Backup panel</div> }));
vi.mock("../ShareSection", () => ({ default: () => <div>Share panel</div> }));
vi.mock("../DangerZoneSection", () => ({ default: () => <div>Danger Zone panel</div> }));

function renderPage() {
  render(
    <MemoryRouter initialEntries={["/settings"]}>
      <Settings />
    </MemoryRouter>
  );
  return userEvent.setup();
}

const group = (title: string) => screen.getByRole("heading", { name: title }).closest("section") as HTMLElement;

describe("Settings → General", () => {
  it("lays the settings out as groups of rows", () => {
    renderPage();

    for (const title of ["Display", "Regional", "Data", "Share", "Account"]) {
      expect(screen.getByRole("heading", { name: title })).toBeInTheDocument();
    }
    expect(within(group("Regional")).getByRole("combobox", { name: "Language" })).toBeInTheDocument();
    expect(within(group("Regional")).getByRole("combobox", { name: "Currency" })).toBeInTheDocument();
    expect(within(group("Data")).getByText("Backup panel")).toBeInTheDocument();
    expect(within(group("Share")).getByText("Share panel")).toBeInTheDocument();
  });

  it("toggles dark mode and high contrast from their rows", async () => {
    const user = renderPage();

    const dark = within(group("Display")).getByRole("switch", { name: "Dark mode" });
    expect(dark).toBeChecked();
    await user.click(dark);
    await user.click(within(group("Display")).getByRole("switch", { name: "High contrast" }));

    expect(toggleColorMode).toHaveBeenCalled();
    expect(toggleContrast).toHaveBeenCalled();
  });

  it("shows the accent colours once, with the row naming them", () => {
    renderPage();

    expect(within(group("Display")).getAllByText("Accent color")).toHaveLength(2);
    expect(within(group("Display")).getByRole("group", { name: "Accent color" })).toBeInTheDocument();
  });

  it("always offers the Seasonal theme under Accent color, naming the current one", async () => {
    season = null;
    const user = renderPage();
    const toggle = within(group("Display")).getByRole("switch", { name: "Seasonal theme" });
    expect(within(group("Display")).getByText("Current theme: None")).toBeInTheDocument();
    const colors = within(group("Display")).getByRole("group", { name: "Accent color" });
    expect(colors.compareDocumentPosition(toggle) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

    await user.click(toggle);
    expect(setSeasonalTheme).toHaveBeenCalledWith(false);

    for (const [id, name] of [
      ["christmas", "Christmas (Falling Snow)"],
      ["newYear", "New Year's (Fireworks)"],
      ["halloween", "Halloween (Pumpkins and Ghosts)"],
    ]) {
      cleanup();
      season = id;
      renderPage();
      expect(screen.getByText(`Current theme: ${name}`)).toBeInTheDocument();
    }
    season = null;
  });

  it("logs out from Account", async () => {
    const user = renderPage();

    expect(within(group("Account")).getByText("admin")).toBeInTheDocument();
    await user.click(within(group("Account")).getByRole("button", { name: "Log out" }));
    expect(logout).toHaveBeenCalled();
  });

  it("changes the password from Account", async () => {
    const user = renderPage();

    await user.click(within(group("Account")).getByRole("button", { name: "Change password" }));
    const dialog = screen.getByRole("dialog");
    await user.type(within(dialog).getByLabelText(/Current password/), "old-password");
    await user.type(within(dialog).getByLabelText(/^New password/), "a-brand-new-password");
    await user.type(within(dialog).getByLabelText(/Confirm new password/), "a-brand-new-password");
    await user.click(within(dialog).getByRole("button", { name: "Change password" }));

    expect(changePassword).toHaveBeenCalledWith({ currentPassword: "old-password", newPassword: "a-brand-new-password" });
  });

  it("won't change the password while the new ones don't match", async () => {
    const user = renderPage();

    await user.click(within(group("Account")).getByRole("button", { name: "Change password" }));
    const dialog = screen.getByRole("dialog");
    await user.type(within(dialog).getByLabelText(/Current password/), "old-password");
    await user.type(within(dialog).getByLabelText(/^New password/), "a-brand-new-password");
    await user.type(within(dialog).getByLabelText(/Confirm new password/), "something-else");

    expect(within(dialog).getByText("The passwords don't match.")).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Change password" })).toBeDisabled();
  });
});
