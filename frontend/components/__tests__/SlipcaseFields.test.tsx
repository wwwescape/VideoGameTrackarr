import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { LibraryItem, PlatformResponse, SlipcaseCopy } from "../../api/types";
import LibraryItemDialog from "../LibraryItemDialog";

vi.mock("../../hooks/useLibrary", () => ({
  useEmulationConfig: () => ({ data: undefined }),
  useCopyValues: () => ({ data: undefined }),
}));
vi.mock("../CopyCoverField", () => ({ default: () => null }));

let slipcases: SlipcaseCopy[];
let copies: SlipcaseCopy[];
vi.mock("../../hooks/useSlipcases", () => ({
  useSlipcases: (platformId: number) => ({ data: platformId === 1 ? slipcases : [] }),
  useSlipcaseCopies: (platformId: number) => ({ data: platformId === 1 ? copies : [] }),
}));

const copy = (copyId: number, name: string, overrides: Partial<SlipcaseCopy> = {}): SlipcaseCopy => ({
  copyId,
  game: { id: copyId * 10, uuid: `uuid-${copyId}`, slug: null, name },
  coverUrl: null,
  edition: null,
  caseType: "standard",
  slipcaseCopyId: null,
  ...overrides,
});

const platforms: PlatformResponse[] = [
  { id: 1, igdbId: 48, name: "PlayStation 4", slug: "ps4", abbreviation: "PS4" },
  { id: 2, igdbId: 167, name: "PlayStation 5", slug: "ps5", abbreviation: "PS5" },
];

function renderDialog(props: Partial<Parameters<typeof LibraryItemDialog>[0]> = {}) {
  const onSubmit = vi.fn();
  render(
    <LibraryItemDialog
      open
      title="Copy"
      status="owned"
      platforms={platforms}
      regions={[]}
      gameShelf
      defaultValues={{ platformId: 1, format: "physical", caseType: "standard" }}
      onClose={vi.fn()}
      onSubmit={onSubmit}
      submitLabel="Save"
      {...props}
    />
  );
  const user = userEvent.setup();
  const save = async () => {
    await user.click(screen.getByRole("button", { name: "Save" }));
    return onSubmit.mock.calls[0][0];
  };
  return { user, save };
}

describe("Slipcase fields in the copy form", () => {
  beforeEach(() => {
    slipcases = [copy(9, "Souls Trilogy", { caseType: "slipcase" }), copy(8, "Other Box", { caseType: "slipcase" })];
    copies = [copy(1, "Souls A"), copy(2, "Souls B", { slipcaseCopyId: 8 }), copy(3, "Souls C", { edition: "GOTY" })];
  });

  it("puts a copy in a slipcase on its platform", async () => {
    const { user, save } = renderDialog();

    await user.click(screen.getByLabelText("In slipcase"));
    await user.click(await screen.findByRole("option", { name: "Souls Trilogy" }));

    const values = await save();
    expect(values.slipcaseCopyId).toBe(9);
    expect(values.slipcaseContentIds).toBeUndefined();
  });

  it("offers nothing without a slipcase on the platform, and drops the link when it changes", async () => {
    const { user, save } = renderDialog({
      defaultValues: { platformId: 1, format: "physical", caseType: "standard", slipcaseCopyId: 9 },
    });
    expect(screen.getByLabelText("In slipcase")).toHaveValue("Souls Trilogy");

    await user.click(screen.getByLabelText("Platform *"));
    await user.click(await screen.findByRole("option", { name: "PlayStation 5" }));

    expect(screen.queryByLabelText("In slipcase")).not.toBeInTheDocument();
    expect((await save()).slipcaseCopyId).toBeNull();
  });

  it("saves an outer slipcase whatever case is inside, lab or not", async () => {
    const { user, save } = renderDialog({
      gameShelf: false,
      defaultValues: { platformId: 1, format: "physical", caseType: "standard_and_steelbook" },
    });
    await user.click(screen.getByRole("switch", { name: "Comes in an outer slipcase" }));

    const values = await save();
    expect([values.caseType, values.outerSlipcase]).toEqual(["standard_and_steelbook", true]);
  });

  it.each([
    ["Case", "option", "Slipcase (box set)"],
    ["Format", "radio", "Digital"],
  ])("drops the outer slipcase when %s changes to one without", async (label, role, name) => {
    const { user, save } = renderDialog({
      defaultValues: { platformId: 1, format: "physical", caseType: "standard", outerSlipcase: true },
    });
    expect(screen.getByRole("switch", { name: "Comes in an outer slipcase" })).toBeChecked();

    if (role === "option") await user.click(screen.getByLabelText(label));
    await user.click(await screen.findByRole(role, { name }));

    expect(screen.queryByRole("switch", { name: "Comes in an outer slipcase" })).not.toBeInTheDocument();
    expect((await save()).outerSlipcase).toBe(false);
  });

  it("picks the games inside a slipcase, saying which are in another one", async () => {
    const { user, save } = renderDialog();
    await user.click(screen.getByLabelText("Case"));
    await user.click(await screen.findByRole("option", { name: "Slipcase (box set)" }));
    expect(screen.queryByLabelText("In slipcase")).not.toBeInTheDocument();

    await user.click(screen.getByLabelText("Games inside"));
    await user.click(await screen.findByRole("option", { name: "Souls C (GOTY)" }));
    await user.click(screen.getByRole("option", { name: /Souls B.*In slipcase: Other Box/ }));
    await user.keyboard("{Escape}");

    const values = await save();
    expect(values.slipcaseCopyId).toBeNull();
    expect([...values.slipcaseContentIds].sort()).toEqual([2, 3]);
  });

  it("keeps a copy inside that the list leaves out, like a sold one", async () => {
    const sold = copy(5, "Souls Sold", { slipcaseCopyId: 9 });
    const { user, save } = renderDialog({
      coverCopy: { id: 9, format: "physical", slipcaseContents: [sold] } as LibraryItem,
      defaultValues: { platformId: 1, format: "physical", caseType: "slipcase", slipcaseContentIds: [5] },
    });
    expect(screen.getByRole("button", { name: "Souls Sold" })).toBeInTheDocument();

    await user.click(screen.getByLabelText("Games inside"));
    await user.click(await screen.findByRole("option", { name: "Souls A" }));
    await user.keyboard("{Escape}");

    expect([...(await save()).slipcaseContentIds].sort()).toEqual([1, 5]);
  });

  it.each([
    ["the Game Shelf lab off", { gameShelf: false }],
    ["a wishlist copy", { status: "wishlist" as const }],
  ])("leaves the links alone with %s", async (_name, props) => {
    const { save } = renderDialog({
      ...props,
      defaultValues: { platformId: 1, format: "physical", caseType: "standard", slipcaseCopyId: 9 },
    });
    expect(screen.queryByLabelText("In slipcase")).not.toBeInTheDocument();

    const values = await save();
    expect(values.slipcaseCopyId).toBeUndefined();
    expect(values.slipcaseContentIds).toBeUndefined();
  });
});
