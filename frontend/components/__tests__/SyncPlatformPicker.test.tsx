import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { PlatformResponse } from "../../api/types";
import SyncPlatformPicker from "../SyncPlatformPicker";

const platforms = [
  { id: 1, name: "Steam" },
  { id: 2, name: "PC (Microsoft Windows)" },
  { id: 3, name: "GOG Galaxy" },
] as unknown as PlatformResponse[];

vi.mock("../../hooks/usePlatforms", () => ({
  usePlatforms: () => ({ data: platforms }),
}));

const renderPicker = (value: number | null, onChange = vi.fn()) => {
  render(
    <SyncPlatformPicker
      label="Platform for imported games"
      defaultLabel="Default (Steam)"
      value={value}
      onChange={onChange}
    />
  );
  return onChange;
};

describe("SyncPlatformPicker", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows the stored platform and calls onChange with the new id on change", async () => {
    const user = userEvent.setup();
    const onChange = renderPicker(2);

    expect(
      screen.getByRole("combobox", { name: "Platform for imported games" })
    ).toHaveTextContent("PC (Microsoft Windows)");

    await user.click(screen.getByRole("combobox", { name: "Platform for imported games" }));
    await user.click(await screen.findByRole("option", { name: "Steam" }));

    expect(onChange).toHaveBeenCalledWith(1);
  });

  it("shows the Default option when the value is null", () => {
    renderPicker(null);

    expect(
      screen.getByRole("combobox", { name: "Platform for imported games" })
    ).toHaveTextContent("Default (Steam)");
  });

  it("maps picking the Default option back to null", async () => {
    const user = userEvent.setup();
    const onChange = renderPicker(2);

    await user.click(screen.getByRole("combobox", { name: "Platform for imported games" }));
    await user.click(await screen.findByRole("option", { name: "Default (Steam)" }));

    expect(onChange).toHaveBeenCalledWith(null);
  });
});
