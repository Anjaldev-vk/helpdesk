import { configureStore } from "@reduxjs/toolkit";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";

import { aiApi } from "../aiApi";
import VoiceRecorder from "./VoiceRecorder";

const mockTranscribe = vi.fn();

vi.mock("../aiApi", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../aiApi")>();
  return {
    ...actual,
    useTranscribeMutation: () => [mockTranscribe, { isLoading: false, error: undefined }],
  };
});

function renderRecorder(onTranscribed = vi.fn()) {
  const store = configureStore({
    reducer: { [aiApi.reducerPath]: aiApi.reducer },
    middleware: (getDefault) => getDefault().concat(aiApi.middleware),
  });
  return render(
    <Provider store={store}>
      <VoiceRecorder orgId={1} onTranscribed={onTranscribed} />
    </Provider>,
  );
}

describe("VoiceRecorder", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.clearAllMocks();
  });

  it("records audio, stops mic tracks, uploads, and fills the transcript", async () => {
    const stopTrack = vi.fn();
    const getUserMedia = vi.fn().mockResolvedValue({
      getTracks: () => [{ stop: stopTrack }],
    });
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });

    class FakeMediaRecorder {
      mimeType = "audio/webm;codecs=opus";
      ondataavailable: ((event: { data: Blob }) => void) | null = null;
      onstop: (() => void) | null = null;
      start = vi.fn();
      stop = vi.fn(() => {
        this.ondataavailable?.({ data: new Blob(["voice"], { type: "audio/webm" }) });
        this.onstop?.();
      });
    }
    vi.stubGlobal("MediaRecorder", FakeMediaRecorder);

    mockTranscribe.mockReturnValue({
      unwrap: () => Promise.resolve({ text: "Printer is offline on floor 2." }),
    });
    const onTranscribed = vi.fn();

    renderRecorder(onTranscribed);
    await userEvent.click(screen.getByRole("button", { name: "Record voice" }));
    expect(screen.getByRole("button", { name: "Stop recording" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Stop recording" }));

    await waitFor(() => {
      expect(onTranscribed).toHaveBeenCalledWith("Printer is offline on floor 2.");
    });
    expect(stopTrack).toHaveBeenCalledOnce();
    expect(mockTranscribe).toHaveBeenCalledWith(
      expect.objectContaining({ orgId: 1, filename: "recording.webm" }),
    );
  });

  it("shows an error when microphone permission is denied", async () => {
    vi.stubGlobal("navigator", {
      mediaDevices: { getUserMedia: vi.fn().mockRejectedValue(new Error("Permission denied")) },
    });
    vi.stubGlobal("MediaRecorder", vi.fn());

    renderRecorder();
    await userEvent.click(screen.getByRole("button", { name: "Record voice" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Microphone access was denied or unavailable.",
    );
  });
});
