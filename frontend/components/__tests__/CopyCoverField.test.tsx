import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { LibraryItem } from "../../api/types";
import CopyCoverField from "../CopyCoverField";

const upload = vi.fn();
const setSpine = vi.fn();
const remove = vi.fn();
vi.mock("../../hooks/useCopyCover", () => ({
  useUploadCopyCover: () => ({ mutate: upload, isPending: false }),
  useSetCoverSpine: () => ({ mutate: setSpine, isPending: false }),
  useRemoveCopyCover: () => ({ mutate: remove, isPending: false }),
}));

// jsdom can't decode images; the picked file's size is whatever the test says.
let imageSize: { width: number; height: number } | null = { width: 2000, height: 1187 };
vi.mock("../../utils/copyCover", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../../utils/copyCover")>()),
  readImageSize: () => Promise.resolve(imageSize),
}));

const copy = (fields: Partial<LibraryItem> = {}): LibraryItem =>
  ({ id: 5, gameId: 1, format: "physical", spineScanUrl: null, spineImageUrl: null, ...fields }) as LibraryItem;

const withSpine = {
  spineScanUrl: "/uploads/case-scans/a.jpg",
  spineImageUrl: "/uploads/case-spines/b.jpg",
  spineLeft: 0.4792,
  spineRight: 0.5208,
};

const pick = (name = "cover.jpg", type = "image/jpeg") =>
  fireEvent.change(screen.getByTestId("copy-cover-input"), {
    target: { files: [new File(["x"], name, { type })] },
  });

// The shown cover's thumbnail "loads" at this size.
const loadCover = (width: number, height: number) => {
  const image = screen.getByRole("img", { name: "The copy's cover" });
  Object.defineProperty(image, "naturalWidth", { value: width });
  Object.defineProperty(image, "naturalHeight", { value: height });
  fireEvent.load(image);
};

describe("CopyCoverField", () => {
  beforeEach(() => {
    upload.mockReset();
    setSpine.mockReset();
    remove.mockReset();
    imageSize = { width: 2000, height: 1187 };
  });

  it("asks to save the copy first while there's no saved physical copy", () => {
    render(<CopyCoverField gameId={1} copy={null} gameShelf />);
    expect(screen.getByText(/Save the copy first/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add cover" })).not.toBeInTheDocument();
  });

  it("shows the Cover alone while the Game Shelf lab is off", () => {
    render(<CopyCoverField gameId={1} copy={copy(withSpine)} />);
    expect(screen.getByRole("img", { name: "The copy's cover" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Replace" })).toBeInTheDocument();
    expect(screen.queryByText("Case spine (Game Shelf)")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Adjust spine" })).not.toBeInTheDocument();
  });

  it("uploads a full cover and opens the spine picker once it's saved", async () => {
    upload.mockImplementation((_vars, options) => options.onSuccess(copy(withSpine)));
    const { rerender } = render(<CopyCoverField gameId={1} copy={copy()} gameShelf />);

    pick();

    await vi.waitFor(() => expect(upload).toHaveBeenCalled());
    expect(upload.mock.calls[0][0]).toMatchObject({ itemId: 5 });
    // The refetched copy now has its cover and spine, and the picker is open on them.
    rerender(<CopyCoverField gameId={1} copy={copy(withSpine)} gameShelf />);
    expect(await screen.findByRole("dialog", { name: "Adjust the spine" })).toBeInTheDocument();
  });

  it("uploads a front cover without opening the picker", async () => {
    imageSize = { width: 750, height: 1000 };
    upload.mockImplementation((_vars, options) =>
      options.onSuccess(copy({ spineScanUrl: "/uploads/case-scans/a.jpg" }))
    );
    render(<CopyCoverField gameId={1} copy={copy()} gameShelf />);

    pick();

    await vi.waitFor(() => expect(upload).toHaveBeenCalled());
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("asks for the slipcase's cover, and takes a wide one", async () => {
    imageSize = { width: 2500, height: 1000 };
    render(<CopyCoverField gameId={1} copy={copy({ outerSlipcase: true })} gameShelf slipcaseChosen />);
    expect(screen.getByText(/Use the slipcase's own cover/)).toBeInTheDocument();

    pick();

    await vi.waitFor(() => expect(upload).toHaveBeenCalled());
  });

  it("asks to save first when the copy was only just put in a slipcase", () => {
    render(<CopyCoverField gameId={1} copy={copy()} gameShelf slipcaseChosen />);
    expect(screen.getByText(/Save the copy before adding its slipcase's cover/)).toBeInTheDocument();
  });

  it("says a cover too wide for a normal case may be a slipcase's", async () => {
    imageSize = { width: 2542, height: 1200 };
    render(<CopyCoverField gameId={1} copy={copy()} />);

    pick();

    expect(await screen.findByText(/too wide for a normal case's cover/)).toBeInTheDocument();
    expect(upload).not.toHaveBeenCalled();
  });

  it("refuses a picture of the spine alone before uploading it", async () => {
    imageSize = { width: 100, height: 1400 };
    render(<CopyCoverField gameId={1} copy={copy()} />);

    pick();

    expect(await screen.findByText(/A picture of the spine alone isn't enough/)).toBeInTheDocument();
    expect(upload).not.toHaveBeenCalled();
  });

  it("refuses a small image, saying how tall it is", async () => {
    imageSize = { width: 1600, height: 900 };
    render(<CopyCoverField gameId={1} copy={copy()} />);

    pick();

    expect(await screen.findByText("The image must be at least 1,000 pixels tall (this one is 900).")).toBeInTheDocument();
  });

  it("shows the server's reason when the upload fails", async () => {
    upload.mockImplementation((_vars, options) =>
      options.onError({ isAxiosError: true, response: { data: { detail: "Only physical copies have a cover" } } })
    );
    render(<CopyCoverField gameId={1} copy={copy()} />);

    pick();

    expect(await screen.findByText("Only physical copies have a cover")).toBeInTheDocument();
  });

  it("shows the cover with Remove, and the spine with Adjust", async () => {
    const user = userEvent.setup();
    render(<CopyCoverField gameId={1} copy={copy(withSpine)} gameShelf />);

    expect(screen.getByRole("img", { name: "The copy's case spine" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Remove" }));
    expect(remove).toHaveBeenCalledWith(5, expect.anything());
    await user.click(screen.getByRole("button", { name: "Adjust spine" }));
    expect(screen.getByRole("dialog", { name: "Adjust the spine" })).toBeInTheDocument();
  });

  it("asks for the full cover when the cover is the front only", () => {
    render(<CopyCoverField gameId={1} copy={copy({ spineScanUrl: "/uploads/case-scans/a.jpg" })} gameShelf />);

    loadCover(750, 1000);

    expect(screen.getByText(/This cover is the front only/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Adjust spine" })).not.toBeInTheDocument();
  });

  it("says so when a full cover's platform has no case on the shelf", () => {
    render(<CopyCoverField gameId={1} copy={copy({ spineScanUrl: "/uploads/case-scans/a.jpg" })} gameShelf />);

    loadCover(2000, 1187);

    expect(screen.getByText(/no case on the Game Shelf/)).toBeInTheDocument();
  });
});
