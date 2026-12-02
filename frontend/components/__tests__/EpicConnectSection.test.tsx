import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { ThemeProvider } from "@mui/material/styles";
import { AxiosError, AxiosHeaders } from "axios";
import { MemoryRouter } from "react-router-dom";
import { toast } from "react-toastify";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { EpicStatus } from "../../api/integrations";
import { createVgtTheme } from "../../theme/createVgtTheme";
import EpicConnectSection from "../EpicConnectSection";

vi.mock("react-toastify", () => ({
  toast: { success: vi.fn(), error: vi.fn(), info: vi.fn(), dismiss: vi.fn() },
}));

const LOGIN_URL = "https://www.epicgames.com/id/login?redirectUrl=x";
const PAGE =
  '{"redirectUrl":"https://localhost/launcher/authorized?code=abc123","authorizationCode":"abc123","sid":null}';
const PASTE_LABEL = "What the Epic page showed";

let status: EpicStatus = { connected: false, displayName: null, loginUrl: LOGIN_URL };
const connect = vi.fn();
const disconnect = vi.fn();
const resetEpic = vi.fn();
vi.mock("../../hooks/useIntegrations", () => ({
  useEpicStatus: () => ({ data: status }),
  useConnectEpic: () => ({ mutateAsync: connect, isPending: false }),
  useDisconnectEpic: () => ({ mutateAsync: disconnect, isPending: false }),
  useResetEpicImport: () => ({ mutateAsync: resetEpic, isPending: false }),
}));

function renderSection() {
  return render(
    <ThemeProvider theme={createVgtTheme("light", "normal", "#7c4dff")}>
      <MemoryRouter>
        <EpicConnectSection />
      </MemoryRouter>
    </ThemeProvider>
  );
}

describe("EpicConnectSection", () => {
  const popup = { close: vi.fn() };

  beforeEach(() => {
    vi.clearAllMocks();
    status = { connected: false, displayName: null, loginUrl: LOGIN_URL };
    vi.spyOn(window, "open").mockReturnValue(popup as unknown as Window);
  });

  it("opens Epic's sign-in in a popup and shows the steps", () => {
    renderSection();

    expect(screen.getByText("Not connected")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Sign in to Epic Games" }));

    expect(window.open).toHaveBeenCalledWith(
      LOGIN_URL,
      "vgt-epic-login",
      expect.stringContaining("popup")
    );
    expect(screen.getByLabelText(PASTE_LABEL)).toBeInTheDocument();
    expect(screen.getByText(/Select all of it and copy it/)).toBeInTheDocument();
  });

  it("connects as soon as the page's text is pasted, then closes the popup", async () => {
    connect.mockResolvedValue({ connected: true, displayName: "Jill", loginUrl: LOGIN_URL });
    renderSection();
    fireEvent.click(screen.getByRole("button", { name: "Sign in to Epic Games" }));

    fireEvent.change(screen.getByLabelText(PASTE_LABEL), { target: { value: PAGE } });

    await waitFor(() => expect(connect).toHaveBeenCalledWith(PAGE));
    await waitFor(() => expect(popup.close).toHaveBeenCalled());
    expect(toast.success).toHaveBeenCalledWith("Connected to Epic as Jill.", expect.anything());
  });

  it("waits for the Connect button when only the code is pasted", async () => {
    connect.mockResolvedValue({ connected: true, displayName: null, loginUrl: LOGIN_URL });
    renderSection();
    fireEvent.click(screen.getByRole("button", { name: "Sign in to Epic Games" }));

    fireEvent.change(screen.getByLabelText(PASTE_LABEL), { target: { value: "abc123" } });
    expect(connect).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Connect" }));

    await waitFor(() => expect(connect).toHaveBeenCalledWith("abc123"));
  });

  it("explains a rejected sign-in and keeps the popup open", async () => {
    connect.mockRejectedValue(
      new AxiosError("bad", "ERR_BAD_REQUEST", undefined, undefined, {
        status: 422,
        statusText: "Unprocessable",
        data: {},
        headers: {},
        config: { headers: new AxiosHeaders() },
      })
    );
    renderSection();
    fireEvent.click(screen.getByRole("button", { name: "Sign in to Epic Games" }));

    fireEvent.change(screen.getByLabelText(PASTE_LABEL), { target: { value: PAGE } });

    expect(await screen.findByText(/Epic didn't accept that sign-in/)).toBeInTheDocument();
    expect(popup.close).not.toHaveBeenCalled();
  });

  it("shows who is connected and disconnects after confirming", async () => {
    status = { connected: true, displayName: "Jill", loginUrl: LOGIN_URL };
    disconnect.mockResolvedValue({ connected: false, displayName: null, loginUrl: LOGIN_URL });
    renderSection();

    expect(screen.getByText("Connected as Jill")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Sign in to Epic Games" })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Disconnect" }));
    fireEvent.click(screen.getAllByRole("button", { name: "Disconnect" }).at(-1)!);

    await waitFor(() => expect(disconnect).toHaveBeenCalled());
  });

  it("resets the Epic import after confirming", async () => {
    resetEpic.mockResolvedValue({ cleared: 3 });
    renderSection();

    fireEvent.click(screen.getByRole("button", { name: "Reset Epic import" }));
    expect(screen.getByText("Reset Epic import?")).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole("button", { name: "Reset Epic import" }).at(-1)!);

    await waitFor(() => expect(resetEpic).toHaveBeenCalled());
    expect(toast.success).toHaveBeenCalledWith(
      "Reset Epic import — deleted 3 sync entries",
      expect.anything()
    );
  });

  it("has no platform pickers: copies land on PC or the platform Epic says", () => {
    status = { connected: true, displayName: "Jill", loginUrl: LOGIN_URL };
    renderSection();

    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
  });
});
