import { createEvent, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import SeasonalEffects from "../SeasonalEffects";

// No canvas in this test environment.
vi.mock("../Snowfall", () => ({ default: () => <div>Snow</div> }));
vi.mock("../Fireworks", () => ({ default: () => <div>Fireworks</div> }));

// This test environment has no AnimationEvent, so React listens for the prefixed name there.
const endCrossing = (element: Element) =>
  fireEvent(element, createEvent("webkitAnimationIteration", element, { bubbles: true }));

describe("SeasonalEffects", () => {
  it("shows each event's own effect", () => {
    const { rerender } = render(<SeasonalEffects season="christmas" />);
    expect(screen.getByText("Snow")).toBeInTheDocument();
    rerender(<SeasonalEffects season="newYear" />);
    expect(screen.getByText("Fireworks")).toBeInTheDocument();
    rerender(<SeasonalEffects season="halloween" />);
    expect(screen.getByTestId("halloween")).toBeInTheDocument();
  });

  it("puts a pumpkin in each bottom corner, with ghosts, out of the way of clicks and screen readers", () => {
    render(<SeasonalEffects season="halloween" />);
    expect(screen.getByTestId("pumpkin-left")).toBeInTheDocument();
    expect(screen.getByTestId("pumpkin-right")).toBeInTheDocument();
    // Several vines from one to the other.
    expect(screen.getByTestId("vines").querySelectorAll("g").length).toBeGreaterThan(1);
    expect(screen.getAllByTestId("ghost").length).toBeGreaterThan(1);
    expect(screen.getByTestId("halloween")).toHaveAttribute("aria-hidden", "true");
    expect(screen.getByTestId("halloween")).toHaveStyle({ pointerEvents: "none" });
  });

  it("sends a ghost across at another height each time", () => {
    const random = vi.spyOn(Math, "random").mockReturnValue(0);
    render(<SeasonalEffects season="halloween" />);
    const [ghost] = screen.getAllByTestId("ghost");
    expect(ghost).toHaveStyle({ top: "12%" });

    random.mockReturnValue(0.5);
    // The bobbing inside it doesn't count.
    endCrossing(ghost.firstElementChild as Element);
    expect(ghost).toHaveStyle({ top: "12%" });
    endCrossing(ghost);
    expect(ghost).toHaveStyle({ top: "41%" });
    random.mockRestore();
  });
});
