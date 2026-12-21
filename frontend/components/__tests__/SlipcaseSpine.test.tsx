import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { shelfPlatform } from "../../test/shelfFixtures";
import CaseSpine from "../CaseSpine";
import SlipcaseSpine from "../SlipcaseSpine";

const look = shelfPlatform(1, "PlayStation 4", 171, 12).case;

const style = (testId: string) => getComputedStyle(screen.getByTestId(testId));
const titleSize = () => getComputedStyle(screen.getByText("Kingdom Hearts All-in-One Package")).fontSize;

const drawn = () => ({ title: titleSize(), band: style("logo-band").height });

describe("SlipcaseSpine", () => {
  it("prints the logo band and name at a normal case's size, however wide the box", () => {
    // At 2px per mm: a case is 24 x 342, and a slipcase's card 4px all round.
    const props = { look, fallbackLabel: "PS4", title: "Kingdom Hearts All-in-One Package" };
    const normal = render(<CaseSpine {...props} width={24} height={342} />);
    const caseSizes = drawn();
    normal.unmount();

    for (const width of [32, 80, 200]) {
      const box = render(<SlipcaseSpine {...props} width={width} height={350} />);
      expect(drawn()).toEqual(caseSizes);
      box.unmount();
    }
  });

  it("runs the print edge to edge, with no plastic case around it", () => {
    render(<SlipcaseSpine look={look} fallbackLabel="PS4" title="Box" width={80} height={350} />);

    expect(screen.getByTestId("case-spine")).toHaveStyle({
      width: "80px",
      height: "350px",
      paddingTop: "0px",
      paddingLeft: "0px",
      paddingBottom: "0px",
      boxShadow: "none",
    });
    expect(screen.getByTestId("title-band")).toHaveStyle({ justifyContent: "center" });
  });

  it("covers the whole box with the copy's own spine", () => {
    render(
      <SlipcaseSpine
        look={look}
        fallbackLabel="PS4"
        title="Box"
        width={80}
        height={350}
        spineImageUrl="/uploads/case-spines/a.jpg"
      />
    );
    expect(screen.getByTestId("spine-image")).toHaveStyle({ top: "0px", left: "0px", height: "350px" });
  });
});
