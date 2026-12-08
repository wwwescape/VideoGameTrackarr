import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { LibraryItem } from "../../api/types";
import CaseSpineField from "../CaseSpineField";

const upload = vi.fn();
const setEdges = vi.fn();
const remove = vi.fn();
vi.mock("../../hooks/useCopySpine", () => ({
  useUploadSpineScan: () => ({ mutate: upload, isPending: false }),
  useSetSpineEdges: () => ({ mutate: setEdges, isPending: false }),
  useRemoveSpineScan: () => ({ mutate: remove, isPending: false }),
}));

// jsdom can't decode images; the picked file's size is whatever the test says.
let imageSize: { width: number; height: number } | null = { width: 2000, height: 1187 };
vi.mock("../../utils/caseSpineScan", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../../utils/caseSpineScan")>()),
  readImageSize: () => Promise.resolve(imageSize),
}));

const copy = (fields: Partial<LibraryItem> = {}): LibraryItem =>
  ({ id: 5, gameId: 1, format: "physical", spineScanUrl: null, spineImageUrl: null, ...fields }) as LibraryItem;

const pick = (name = "scan.jpg", type = "image/jpeg") =>
  fireEvent.change(screen.getByTestId("case-spine-input"), {
    target: { files: [new File(["x"], name, { type })] },
  });

describe("CaseSpineField", () => {
  beforeEach(() => {
    upload.mockReset();
    setEdges.mockReset();
    remove.mockReset();
    imageSize = { width: 2000, height: 1187 };
  });

  it("asks to save the copy first while there's no saved physical copy", () => {
    render(<CaseSpineField gameId={1} copy={null} />);
    expect(screen.getByText(/Save the copy first/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add case scan" })).not.toBeInTheDocument();
  });

  it("uploads a wrap-around scan and opens the picker once it's saved", async () => {
    upload.mockImplementation((_vars, options) => options.onSuccess());
    const { rerender } = render(<CaseSpineField gameId={1} copy={copy()} />);

    pick();

    await vi.waitFor(() => expect(upload).toHaveBeenCalled());
    expect(upload.mock.calls[0][0]).toMatchObject({ itemId: 5 });
    // The refetched copy now has its scan, and the picker is open on it.
    rerender(
      <CaseSpineField
        gameId={1}
        copy={copy({
          spineScanUrl: "/uploads/case-scans/a.jpg",
          spineImageUrl: "/uploads/case-spines/b.jpg",
          spineLeft: 0.4792,
          spineRight: 0.5208,
        })}
      />
    );
    expect(await screen.findByRole("dialog", { name: "Adjust the spine" })).toBeInTheDocument();
  });

  it("refuses a front cover before uploading it", async () => {
    imageSize = { width: 750, height: 1000 };
    render(<CaseSpineField gameId={1} copy={copy()} />);

    pick();

    expect(await screen.findByText(/A front cover on its own has no spine/)).toBeInTheDocument();
    expect(upload).not.toHaveBeenCalled();
  });

  it("refuses a small image, saying how tall it is", async () => {
    imageSize = { width: 1600, height: 900 };
    render(<CaseSpineField gameId={1} copy={copy()} />);

    pick();

    expect(await screen.findByText("The image must be at least 1000 pixels tall (this one is 900).")).toBeInTheDocument();
  });

  it("shows the server's reason when the upload fails", async () => {
    upload.mockImplementation((_vars, options) =>
      options.onError({ isAxiosError: true, response: { data: { detail: "This copy's platform has no case" } } })
    );
    render(<CaseSpineField gameId={1} copy={copy()} />);

    pick();

    expect(await screen.findByText("This copy's platform has no case")).toBeInTheDocument();
  });

  it("shows the spine with Replace, Adjust and Remove once there is one", async () => {
    const user = userEvent.setup();
    render(
      <CaseSpineField
        gameId={1}
        copy={copy({ spineScanUrl: "/uploads/case-scans/a.jpg", spineImageUrl: "/uploads/case-spines/b.jpg" })}
      />
    );

    expect(screen.getByRole("img", { name: "The copy's case spine" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Replace" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Remove" }));
    expect(remove).toHaveBeenCalledWith(5, expect.anything());
    await user.click(screen.getByRole("button", { name: "Adjust spine" }));
    expect(screen.getByRole("dialog", { name: "Adjust the spine" })).toBeInTheDocument();
  });

  it("offers no Adjust for a spine-only upload", () => {
    render(<CaseSpineField gameId={1} copy={copy({ spineImageUrl: "/uploads/case-spines/b.jpg" })} />);
    expect(screen.queryByRole("button", { name: "Adjust spine" })).not.toBeInTheDocument();
  });
});
