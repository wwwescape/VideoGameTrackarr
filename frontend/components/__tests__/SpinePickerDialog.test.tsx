import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import SpinePickerDialog from "../SpinePickerDialog";

function renderPicker(onSave = vi.fn(), props = {}) {
  render(
    <SpinePickerDialog open scanUrl="/uploads/case-scans/a.jpg" left={0.4792} right={0.5208} onClose={vi.fn()} onSave={onSave} {...props} />
  );
  return { user: userEvent.setup(), onSave };
}

describe("SpinePickerDialog", () => {
  it("moves the focused edge with the arrow keys and saves the edges", async () => {
    const { user, onSave } = renderPicker();
    const left = screen.getByRole("slider", { name: "Left edge of the spine" });
    const right = screen.getByRole("slider", { name: "Right edge of the spine" });
    expect(left).toHaveAttribute("aria-valuetext", "47.9%");

    left.focus();
    await user.keyboard("{ArrowLeft}{ArrowLeft}{Shift>}{ArrowLeft}{/Shift}");
    right.focus();
    await user.keyboard("{ArrowRight}");
    await user.click(screen.getByRole("button", { name: "Save" }));

    expect(onSave).toHaveBeenCalledWith(0.4672, 0.5218);
  });

  it("lets a slipcase's spine take up to half the cover", async () => {
    const { user, onSave } = renderPicker(vi.fn(), { left: 0.4, right: 0.55, slipcase: true });
    expect(screen.getByText(/The box is drawn as wide as the spine you pick/)).toBeInTheDocument();

    screen.getByRole("slider", { name: "Left edge of the spine" }).focus();
    for (let i = 0; i < 40; i += 1) await user.keyboard("{Shift>}{ArrowLeft}{/Shift}");
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(onSave).toHaveBeenCalledWith(0.05, 0.55);
  });

  it("keeps the spine at least 1% of the scan wide, and Reset goes back", async () => {
    const { user, onSave } = renderPicker();
    const left = screen.getByRole("slider", { name: "Left edge of the spine" });

    left.focus();
    for (let i = 0; i < 5; i += 1) await user.keyboard("{Shift>}{ArrowRight}{/Shift}");
    expect(left).toHaveAttribute("aria-valuetext", "51.1%");

    await user.click(screen.getByRole("button", { name: "Reset" }));
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(onSave).toHaveBeenCalledWith(0.4792, 0.5208);
  });
});
