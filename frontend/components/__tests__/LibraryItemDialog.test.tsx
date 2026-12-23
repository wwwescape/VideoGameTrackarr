import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { EmulationConfig, PlatformResponse, RegionResponse, RomFileSummary } from "../../api/types";
import LibraryItemDialog from "../LibraryItemDialog";

const emulationConfig: EmulationConfig = {
  emulatorjsVersion: "4.2.3",
  cores: [],
  allowedUploadExtensions: { rom: ["gba", "nes", "zip"], abandonware: ["zip"], iso: ["chd", "iso", "zip"] },
  maxUploadMb: 1,
  supportedPlatformSlugs: ["nes", "gba"],
};

const createRomDownloadLink = vi.fn();
vi.mock("../../api/library", () => ({
  createRomDownloadLink: (...args: unknown[]) => createRomDownloadLink(...args),
}));

const downloadFromUrl = vi.fn();
vi.mock("../../utils/download", () => ({
  downloadFromUrl: (...args: unknown[]) => downloadFromUrl(...args),
}));

// The installers list has its own tests; here it only needs to say it's shown, and for which game.
vi.mock("../GogInstallersDialog", () => ({
  GogInstallersList: ({ gameId }: { gameId: number }) => <div>Installers for game {gameId}</div>,
}));

vi.mock("../../hooks/useLibrary", () => ({
  useEmulationConfig: () => ({ data: emulationConfig }),
  useCopyValues: () => ({ data: { purchasedFrom: ["GOG", "Humble Bundle"], locations: ["Shelf B"], whereaboutsTo: ["Sam", "CEX"] } }),
}));

const nesRom: RomFileSummary = {
  id: 7,
  label: null,
  originalFilename: "Game (USA).nes",
  sizeBytes: 40976,
  extension: "nes",
  isArchive: false,
  playable: true,
  core: "fceumm",
  unplayableReason: null,
  missingBiosSystem: null,
  isolated: false,
  saveStateCount: 0,
  hasInGameSave: false,
};

const noChanges = { added: [], replaced: [], relabelled: [], removed: [] };

const platforms: PlatformResponse[] = [
  { id: 1, igdbId: 6, name: "PC (Microsoft Windows)", slug: "win", abbreviation: "PC" },
  { id: 2, igdbId: 48, name: "Sony PlayStation 4", slug: "ps4", abbreviation: "PS4" },
  { id: 3, igdbId: 18, name: "Nintendo Entertainment System", slug: "nes", abbreviation: "NES" },
];

const regions: RegionResponse[] = [{ id: 1, name: "Worldwide" }];

describe("LibraryItemDialog", () => {
  it("shows Digital Storefront when PC and Digital format are selected", async () => {
    const user = userEvent.setup();
    render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );

    expect(screen.queryByLabelText("Digital Storefront")).not.toBeInTheDocument();

    await user.click(screen.getByLabelText("Platform *"));
    await user.click(await screen.findByRole("option", { name: "PC (Microsoft Windows)" }));

    await user.click(screen.getByRole("radio", { name: "Digital" }));

    expect(await screen.findByLabelText("Digital Storefront")).toBeInTheDocument();
  });

  it("shows Digital Storefront when format is picked before platform", async () => {
    const user = userEvent.setup();
    render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );

    await user.click(screen.getByRole("radio", { name: "Digital" }));

    await user.click(screen.getByLabelText("Platform *"));
    await user.click(await screen.findByRole("option", { name: "PC (Microsoft Windows)" }));

    expect(await screen.findByLabelText("Digital Storefront")).toBeInTheDocument();
  });

  it("shows Digital Storefront when editing an existing PC/Digital item", async () => {
    render(
      <LibraryItemDialog
        open
        title="Update game in your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 1, format: "digital" }}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Update"
      />
    );

    expect(await screen.findByLabelText("Digital Storefront")).toBeInTheDocument();
  });

  it("shows Case only while Format is Physical, defaulting to Standard case", async () => {
    const user = userEvent.setup();
    render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );

    // Physical is the default format, so Case starts visible with no interaction needed.
    expect(screen.getByRole("combobox", { name: "Case" })).toHaveTextContent("Standard case");

    await user.click(screen.getByRole("combobox", { name: "Case" }));
    expect(screen.getByRole("option", { name: "Steelbook" })).toBeInTheDocument();
    await user.click(screen.getByRole("option", { name: "Standard case + separate Steelbook" }));
    expect(screen.getByRole("combobox", { name: "Case" })).toHaveTextContent("Standard case + separate Steelbook");

    await user.click(screen.getByRole("radio", { name: "Digital" }));
    expect(screen.queryByRole("combobox", { name: "Case" })).not.toBeInTheDocument();

    // Switching back starts from Standard case again: the hidden value was cleared.
    await user.click(screen.getByRole("radio", { name: "Physical" }));
    expect(screen.getByRole("combobox", { name: "Case" })).toHaveTextContent("Standard case");
  });

  it("shows Condition only while Format is Physical, empty by default, and clears it on leaving", async () => {
    const user = userEvent.setup();
    render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );

    const condition = () => screen.getByRole("combobox", { name: "Condition" });
    expect(condition()).toHaveTextContent("None");

    await user.click(condition());
    const options = screen.getAllByRole("option").map((option) => option.textContent);
    expect(options).toEqual(["None", "Sealed", "Mint", "Like New", "Very Good", "Good", "Fair", "Poor", "Damaged"]);
    await user.click(screen.getByRole("option", { name: "Very Good" }));
    expect(condition()).toHaveTextContent("Very Good");

    await user.click(screen.getByRole("radio", { name: "Digital" }));
    expect(screen.queryByRole("combobox", { name: "Condition" })).not.toBeInTheDocument();

    await user.click(screen.getByRole("radio", { name: "Physical" }));
    expect(condition()).toHaveTextContent("None");
  });

  it("clears a saved Contents and Condition back to None, and submits them as null", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(
      <LibraryItemDialog
        open
        title="Update game in your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 2, format: "physical", physicalContents: "disc", mediaCount: 2, condition: "good" }}
        onClose={vi.fn()}
        onSubmit={onSubmit}
        submitLabel="Update"
      />
    );

    const condition = () => screen.getByRole("combobox", { name: "Condition" });
    expect(condition()).toHaveTextContent("Good");
    await user.click(condition());
    await user.click(screen.getByRole("option", { name: "None" }));
    // It stays None rather than snapping back to the saved Good.
    expect(condition()).toHaveTextContent("None");

    const contents = () => screen.getByRole("combobox", { name: "Contents" });
    await user.click(contents());
    await user.click(screen.getByRole("option", { name: "None" }));
    expect(contents()).not.toHaveTextContent("Disc");

    await user.click(screen.getByRole("button", { name: "Update" }));
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ condition: null, physicalContents: null, mediaCount: null }),
      noChanges
    );
  });

  it("always shows Edition and Notes fields", () => {
    render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );

    expect(screen.getByLabelText("Edition")).toBeInTheDocument();
    expect(screen.getByLabelText("Notes")).toBeInTheDocument();
  });

  it("shows the ROM upload field only for owned ROM, Abandonware and ISO copies", async () => {
    const user = userEvent.setup();
    const { rerender } = render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );

    expect(screen.queryByText("ROM files")).not.toBeInTheDocument();
    for (const format of ["ROM", "Abandonware", "ISO"]) {
      await user.click(screen.getByRole("radio", { name: format }));
      expect(screen.getByText("ROM files")).toBeInTheDocument();
    }
    await user.click(screen.getByRole("radio", { name: "Digital" }));
    expect(screen.queryByText("ROM files")).not.toBeInTheDocument();

    rerender(
      <LibraryItemDialog
        open
        title="Add game to your wishlist"
        status="wishlist"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 3, format: "rom" }}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );
    expect(screen.queryByText("ROM files")).not.toBeInTheDocument();
  });

  const renderRomDialog = (props: Partial<Parameters<typeof LibraryItemDialog>[0]> = {}) => {
    const onSubmit = vi.fn();
    render(
      <LibraryItemDialog
        open
        title="Update game in your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 3, format: "rom" }}
        onClose={vi.fn()}
        onSubmit={onSubmit}
        submitLabel="Update"
        {...props}
      />
    );
    return onSubmit;
  };

  it("passes the chosen ROM files, with labels, to onSubmit", async () => {
    const user = userEvent.setup();
    const onSubmit = renderRomDialog({ submitLabel: "Add" });

    const usa = new File(["NES"], "usa.nes");
    const japan = new File(["NES"], "japan.nes");
    await user.upload(screen.getByTestId("rom-file-input"), [usa, japan]);
    expect(screen.getByText(/Selected: usa\.nes/)).toBeInTheDocument();
    expect(screen.getByText(/Selected: japan\.nes/)).toBeInTheDocument();
    await user.type(screen.getAllByRole("textbox", { name: "Label (optional)" })[0], " USA ");
    await user.click(screen.getByRole("button", { name: "Add" }));

    expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ format: "rom" }), {
      ...noChanges,
      added: [
        { file: usa, label: "USA" },
        { file: japan, label: null },
      ],
    });
  });

  it("blocks saving a ROM with a disallowed extension or over the size limit", async () => {
    const user = userEvent.setup({ applyAccept: false });
    const onSubmit = renderRomDialog({ submitLabel: "Add" });

    await user.upload(screen.getByTestId("rom-file-input"), new File(["x"], "virus.exe"));
    expect(screen.getByText(/This file type isn't allowed for this format/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add" })).toBeDisabled();
    // Dropping the bad file unblocks saving again.
    await user.click(screen.getAllByRole("button", { name: "Cancel" })[0]);
    expect(screen.getByRole("button", { name: "Add" })).toBeEnabled();

    await user.upload(screen.getByTestId("rom-file-input"), new File([new Uint8Array(1024 * 1024 + 1)], "big.nes"));
    expect(screen.getByText(/larger than the 1 MB upload limit/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add" })).toBeDisabled();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("shows each existing ROM and can remove, replace and relabel them separately", async () => {
    const user = userEvent.setup();
    const second: RomFileSummary = { ...nesRom, id: 8, label: "Japan", originalFilename: "Game (J).nes" };
    const onSubmit = renderRomDialog({ existingRoms: [nesRom, second] });

    const first = within(screen.getByTestId("rom-row-7"));
    const other = within(screen.getByTestId("rom-row-8"));
    expect(first.getByText(/Game \(USA\)\.nes/)).toBeInTheDocument();
    expect(first.getByText("Playable in browser")).toBeInTheDocument();
    expect(other.getByRole("textbox", { name: "Label (optional)" })).toHaveValue("Japan");
    expect(screen.getByRole("button", { name: "Add another ROM" })).toBeInTheDocument();

    await user.click(first.getByRole("button", { name: "Remove ROM" }));
    expect(first.getByText("The ROM will be removed when you save.")).toBeInTheDocument();
    await user.click(other.getByRole("button", { name: "Replace ROM" }));
    const replacement = new File(["NES"], "Game (J) Rev 1.nes");
    await user.upload(screen.getByTestId("rom-file-input"), replacement);
    expect(other.getByText(/Replacing with: Game \(J\) Rev 1\.nes/)).toBeInTheDocument();
    await user.clear(other.getByRole("textbox", { name: "Label (optional)" }));
    await user.type(other.getByRole("textbox", { name: "Label (optional)" }), "Japan Rev 1");
    await user.click(screen.getByRole("button", { name: "Update" }));

    expect(onSubmit).toHaveBeenCalledWith(expect.anything(), {
      added: [],
      removed: [7],
      replaced: [{ romId: 8, file: replacement }],
      relabelled: [{ romId: 8, label: "Japan Rev 1" }],
    });
  });

  it("explains a ROM that needs a BIOS", () => {
    renderRomDialog({
      existingRoms: [{ ...nesRom, playable: false, unplayableReason: "missing_bios", missingBiosSystem: "lynx" }],
    });

    expect(screen.getByText(/needs a BIOS file \(Settings → Emulation\)/)).toBeInTheDocument();
  });

  it("warns that changing the format away from ROM deletes every attached ROM", async () => {
    const user = userEvent.setup();
    const onSubmit = renderRomDialog({ existingRoms: [nesRom, { ...nesRom, id: 8, originalFilename: "b.nes" }] });

    expect(screen.queryByText(/will be deleted when you save/)).not.toBeInTheDocument();
    await user.click(screen.getByRole("radio", { name: "Physical" }));
    expect(screen.getByText(/This copy's 2 ROMs \(Game \(USA\)\.nes, b\.nes\) will be deleted/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Update" }));
    expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ format: "physical" }), noChanges);
  });

  it("warns that replacing or removing a ROM deletes only that ROM's saves", async () => {
    const user = userEvent.setup();
    renderRomDialog({
      existingRoms: [
        { ...nesRom, saveStateCount: 2, hasInGameSave: true },
        { ...nesRom, id: 8, originalFilename: "b.nes", saveStateCount: 3 },
      ],
    });

    const warning = /^2 save states and in-game save will be deleted/;
    expect(screen.queryByText(warning)).not.toBeInTheDocument();
    const first = within(screen.getByTestId("rom-row-7"));
    await user.click(first.getByRole("button", { name: "Replace ROM" }));
    await user.upload(screen.getByTestId("rom-file-input"), new File(["NES"], "Other.nes"));
    expect(screen.getByText(warning)).toBeInTheDocument();
    await user.click(first.getByRole("button", { name: "Cancel" }));
    expect(screen.queryByText(warning)).not.toBeInTheDocument();
    await user.click(first.getByRole("button", { name: "Remove ROM" }));
    expect(screen.getByText(warning)).toBeInTheDocument();
    await user.click(within(screen.getByTestId("rom-row-8")).getByRole("button", { name: "Remove ROM" }));
    expect(screen.getByText(/^5 save states and in-game save will be deleted/)).toBeInTheDocument();
  });

  it("locks the dialog and shows progress while a ROM uploads", () => {
    render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 3, format: "rom" }}
        uploadProgress={0.42}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Add"
      />
    );

    expect(screen.getByText("Uploading… 42%")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeDisabled();
  });

  it("says which upload is in flight when several ROMs are sent", () => {
    renderRomDialog({ uploadProgress: 0.5, uploadStep: { current: 2, total: 3 } });

    expect(screen.getByText("Uploading 2 of 3… 50%")).toBeInTheDocument();
  });

  it("shows a note instead of upload controls for a platform ROMs aren't supported on", () => {
    renderRomDialog({
      defaultValues: { platformId: 2, format: "iso" },
      existingRoms: [{ ...nesRom, playable: false, unplayableReason: "unsupported_platform" }],
    });

    expect(screen.getByText(/ROMs aren't supported for Sony PlayStation 4/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add another ROM" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Replace ROM" })).not.toBeInTheDocument();
    // An already-stored ROM can still be downloaded or removed.
    expect(screen.getByRole("button", { name: "Download ROM" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Remove ROM" })).toBeInTheDocument();
  });

  it("drops picked files if the platform is switched to an unsupported one", async () => {
    const user = userEvent.setup();
    const onSubmit = renderRomDialog({ submitLabel: "Add" });

    await user.upload(screen.getByTestId("rom-file-input"), new File(["NES"], "game.nes"));
    await user.click(screen.getByRole("combobox", { name: /Platform/ }));
    await user.click(await screen.findByRole("option", { name: "Sony PlayStation 4" }));
    expect(screen.queryByText(/Selected: game\.nes/)).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Add" }));

    expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ platformId: 2 }), noChanges);
  });

  it("puts Download ROM between Replace ROM and Remove ROM, and downloads through a signed link", async () => {
    const user = userEvent.setup();
    createRomDownloadLink.mockResolvedValue("/api/roms/7/content/tok/Game%20(USA).nes");
    renderRomDialog({ existingRoms: [nesRom] });

    const row = within(screen.getByTestId("rom-row-7"));
    const labels = row.getAllByRole("button").map((button) => button.textContent);
    expect(labels).toEqual(["Replace ROM", "Download ROM", "Remove ROM"]);
    await user.click(row.getByRole("button", { name: "Download ROM" }));

    expect(createRomDownloadLink).toHaveBeenCalledWith(7);
    expect(downloadFromUrl).toHaveBeenCalledWith(expect.stringMatching(/\/api\/roms\/7\/content\/tok\//));
  });

  it("keeps a copy's saved storefront when the dialog opens on it", () => {
    // The dialog stays mounted while closed, as on a game's page, and opens on a copy.
    const props = {
      title: "Update game in your collection",
      status: "owned" as const,
      platforms,
      regions,
      onClose: vi.fn(),
      onSubmit: vi.fn(),
      submitLabel: "Update",
      defaultValues: { platformId: 1, format: "digital" as const, digitalStorefront: "GOG" },
    };
    const { rerender } = render(<LibraryItemDialog open={false} {...props} />);

    rerender(<LibraryItemDialog open {...props} />);

    expect(screen.getByLabelText("Digital Storefront")).toHaveValue("GOG");
  });

  it("only lets a storefront be picked from the list, and submits the pick", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(
      <LibraryItemDialog
        open
        title="Add game to your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 1, format: "digital" }}
        onClose={vi.fn()}
        onSubmit={onSubmit}
        submitLabel="Add"
      />
    );

    const field = screen.getByLabelText("Digital Storefront");
    await user.type(field, "My Store");
    await user.tab();
    expect(field).toHaveValue("");

    await user.click(field);
    await user.click(await screen.findByRole("option", { name: "Amazon Games" }));
    await user.click(screen.getByRole("button", { name: "Add" }));

    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ digitalStorefront: "Amazon Games" }), noChanges)
    );
  });

  it("starts an Android copy on Google Play, and keeps another store picked before", () => {
    const android = { id: 9, igdbId: 34, name: "Android", slug: "android", abbreviation: "Android" };
    const renderCopy = (digitalStorefront?: string) =>
      render(
        <LibraryItemDialog
          open
          title="Update game in your collection"
          status="owned"
          platforms={[...platforms, android]}
          regions={regions}
          defaultValues={{ platformId: 9, format: "digital", digitalStorefront }}
          onClose={vi.fn()}
          onSubmit={vi.fn()}
          submitLabel="Update"
        />
      );

    const { unmount } = renderCopy();
    expect(screen.getByLabelText("Digital Storefront")).toHaveValue("Google Play");
    expect(screen.getByLabelText("Digital Storefront")).toBeEnabled();
    unmount();

    renderCopy("F-Droid");
    expect(screen.getByLabelText("Digital Storefront")).toHaveValue("F-Droid");
  });

  it("keeps offering a copy's own store that isn't on the list", async () => {
    const user = userEvent.setup();
    render(
      <LibraryItemDialog
        open
        title="Update game in your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 1, format: "digital", digitalStorefront: "My Store" }}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Update"
      />
    );

    const field = screen.getByLabelText("Digital Storefront");
    expect(field).toHaveValue("My Store");
    await user.click(field);
    await user.click(await screen.findByRole("option", { name: "Steam" }));
    await user.click(field);
    expect(await screen.findByRole("option", { name: "My Store" })).toBeInTheDocument();
  });

  it("lists the offline installers for an owned GOG copy", () => {
    render(
      <LibraryItemDialog
        open
        title="Update game in your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 1, format: "digital", digitalStorefront: "GOG" }}
        gogInstallersGameId={42}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Update"
      />
    );

    expect(screen.getByText("Offline installers")).toBeInTheDocument();
    expect(screen.getByText("Installers for game 42")).toBeInTheDocument();
  });

  it("hides the installers once the copy is no longer a GOG copy", async () => {
    const user = userEvent.setup();
    render(
      <LibraryItemDialog
        open
        title="Update game in your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 1, format: "digital", digitalStorefront: "GOG" }}
        gogInstallersGameId={42}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Update"
      />
    );

    await user.click(screen.getByRole("radio", { name: "Physical" }));

    expect(screen.queryByText("Installers for game 42")).not.toBeInTheDocument();
  });

  it("shows no installers without a game to list them for", () => {
    render(
      <LibraryItemDialog
        open
        title="Update game in your collection"
        status="owned"
        platforms={platforms}
        regions={regions}
        defaultValues={{ platformId: 1, format: "digital", digitalStorefront: "GOG" }}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        submitLabel="Update"
      />
    );

    expect(screen.queryByText("Offline installers")).not.toBeInTheDocument();
  });

  describe("Purchased from, Product code and Location", () => {
    const baseProps = {
      open: true,
      title: "Update game in your collection",
      platforms,
      regions,
      onClose: vi.fn(),
      submitLabel: "Save",
    };

    it("shows the three fields for an owned copy, after Price", () => {
      render(<LibraryItemDialog {...baseProps} status="owned" onSubmit={vi.fn()} />);

      const labels = ["Purchase Price", "Purchased from", "Product code", "Location"];
      const fields = labels.map((label) => screen.getByLabelText(label));
      for (let i = 1; i < fields.length; i++) {
        expect(fields[i - 1].compareDocumentPosition(fields[i]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      }
      expect(screen.getByLabelText("Purchased from")).toHaveAttribute("maxlength", "100");
      expect(screen.getByLabelText("Product code")).toHaveAttribute("maxlength", "64");
      expect(screen.getByLabelText("Location")).toHaveAttribute("maxlength", "255");
    });

    it("hides them for a wishlist copy", () => {
      render(<LibraryItemDialog {...baseProps} status="wishlist" onSubmit={vi.fn()} />);

      expect(screen.queryByLabelText("Purchased from")).not.toBeInTheDocument();
      expect(screen.queryByLabelText("Product code")).not.toBeInTheDocument();
      expect(screen.queryByLabelText("Location")).not.toBeInTheDocument();
    });

    it("submits what was typed, trimmed, and leaves a blank one out", async () => {
      const user = userEvent.setup();
      const onSubmit = vi.fn();
      render(
        <LibraryItemDialog
          {...baseProps}
          status="owned"
          defaultValues={{ platformId: 2, format: "physical", productCode: "BLES-00001" }}
          onSubmit={onSubmit}
        />
      );

      await user.type(screen.getByLabelText("Purchased from"), " Humble Bundle ");
      await user.clear(screen.getByLabelText("Product code"));
      await user.type(screen.getByLabelText("Location"), "Shelf B");
      await user.click(screen.getByRole("button", { name: "Save" }));

      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({ purchasedFrom: "Humble Bundle", productCode: undefined, location: "Shelf B" }),
        noChanges
      );
    });

    it("suggests Purchased from and Location values already in use, but not product codes", async () => {
      const user = userEvent.setup();
      const onSubmit = vi.fn();
      render(
        <LibraryItemDialog {...baseProps} status="owned" defaultValues={{ platformId: 2, format: "physical" }} onSubmit={onSubmit} />
      );

      await user.type(screen.getByLabelText("Purchased from"), "Hum");
      await user.click(await screen.findByRole("option", { name: "Humble Bundle" }));
      await user.click(screen.getByLabelText("Location"));
      expect(await screen.findByRole("option", { name: "Shelf B" })).toBeInTheDocument();
      await user.keyboard("{Escape}");
      expect(screen.getByLabelText("Product code")).not.toHaveAttribute("role", "combobox");

      await user.click(screen.getByRole("button", { name: "Save" }));
      expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ purchasedFrom: "Humble Bundle" }), noChanges);
    });

    it("keeps a wishlist copy's saved values, though hidden", async () => {
      const user = userEvent.setup();
      const onSubmit = vi.fn();
      render(
        <LibraryItemDialog
          {...baseProps}
          status="wishlist"
          defaultValues={{ platformId: 2, format: "physical", purchasedFrom: "GAME", location: "Box 3" }}
          onSubmit={onSubmit}
        />
      );

      await user.click(screen.getByRole("button", { name: "Save" }));

      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({ purchasedFrom: "GAME", location: "Box 3" }),
        noChanges
      );
    });
  });

  describe("Whereabouts", () => {
    const baseProps = {
      open: true,
      title: "Update game in your collection",
      platforms,
      regions,
      onClose: vi.fn(),
      submitLabel: "Save",
    };
    const whereabouts = () => screen.getByRole("combobox", { name: "Whereabouts" });

    it("defaults an owned copy to In collection with no extras, and hides it for a wishlist copy", () => {
      const { unmount } = render(<LibraryItemDialog {...baseProps} status="owned" onSubmit={vi.fn()} />);

      expect(whereabouts()).toHaveTextContent("In collection");
      expect(screen.queryByLabelText(/to$/)).not.toBeInTheDocument();
      expect(screen.queryByLabelText("Sold for")).not.toBeInTheDocument();
      unmount();

      render(<LibraryItemDialog {...baseProps} status="wishlist" onSubmit={vi.fn()} />);
      expect(screen.queryByRole("combobox", { name: "Whereabouts" })).not.toBeInTheDocument();
    });

    it("shows To, a date and Sold for on Sold, and submits them", async () => {
      const user = userEvent.setup();
      const onSubmit = vi.fn();
      render(
        <LibraryItemDialog {...baseProps} status="owned" defaultValues={{ platformId: 2, format: "physical" }} onSubmit={onSubmit} />
      );

      await user.click(whereabouts());
      const options = screen.getAllByRole("option").map((option) => option.textContent);
      expect(options).toEqual(["In collection", "Loaned", "Sold", "Traded", "Lost"]);
      await user.click(screen.getByRole("option", { name: "Sold" }));

      await user.type(screen.getByRole("combobox", { name: "Sold to" }), "CE");
      await user.click(await screen.findByRole("option", { name: "CEX" }));
      await user.type(screen.getByLabelText("Sold on"), "2026-12-03");
      await user.type(screen.getByLabelText("Sold for"), "12.5");
      await user.click(screen.getByRole("button", { name: "Save" }));

      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({ whereabouts: "sold", whereaboutsTo: "CEX", whereaboutsDate: "2026-12-03", soldPrice: 12.5 }),
        noChanges
      );
    });

    it("shows only a date for Lost, and sends the extras that don't apply as null", async () => {
      const user = userEvent.setup();
      const onSubmit = vi.fn();
      render(
        <LibraryItemDialog
          {...baseProps}
          status="owned"
          defaultValues={{
            platformId: 2,
            format: "physical",
            whereabouts: "sold",
            whereaboutsTo: "CEX",
            whereaboutsDate: "2026-12-03",
            soldPrice: 12,
          }}
          onSubmit={onSubmit}
        />
      );

      await user.click(whereabouts());
      await user.click(screen.getByRole("option", { name: "Lost" }));

      expect(screen.queryByRole("combobox", { name: /to$/ })).not.toBeInTheDocument();
      expect(screen.queryByLabelText("Sold for")).not.toBeInTheDocument();
      expect(screen.getByLabelText("Lost on")).toHaveValue("2026-12-03");

      await user.click(screen.getByRole("button", { name: "Save" }));
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({ whereabouts: "lost", whereaboutsTo: null, whereaboutsDate: "2026-12-03", soldPrice: null }),
        noChanges
      );
    });

    it("asks who has it on Loaned, without a price", async () => {
      const user = userEvent.setup();
      render(<LibraryItemDialog {...baseProps} status="owned" onSubmit={vi.fn()} />);

      await user.click(whereabouts());
      await user.click(screen.getByRole("option", { name: "Loaned" }));

      expect(screen.getByRole("combobox", { name: "Loaned to" })).toHaveAttribute("maxlength", "255");
      expect(screen.getByLabelText("Loaned on")).toBeInTheDocument();
      expect(screen.queryByLabelText("Sold for")).not.toBeInTheDocument();
    });
  });
});
