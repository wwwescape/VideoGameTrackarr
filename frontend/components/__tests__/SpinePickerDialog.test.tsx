import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import SpinePickerDialog from "../SpinePickerDialog";

function renderPicker(onSave = vi.fn()) {
  render(
    <SpinePickerDialog open scanUrl="/uploads/case-scans/a.jpg" left={0.4792} right={0.5208} onClose={vi.fn()} onSave={onSave} />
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
