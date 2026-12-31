import { useEffect, useRef, useState } from "react";

import { useTranscribeMutation } from "../aiApi";
import { errorText } from "../errors";

const EXTENSIONS: Record<string, string> = {
  "audio/webm": "webm",
  "audio/wav": "wav",
  "audio/mpeg": "mp3",
  "audio/mp4": "mp4",
};

interface Props {
  orgId: number;
  onTranscribed: (text: string) => void;
}

export default function VoiceRecorder({ orgId, onTranscribed }: Props) {
  const [transcribe, { isLoading, error }] = useTranscribeMutation();
  const [recording, setRecording] = useState(false);
  const [localError, setLocalError] = useState("");
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    return () => {
      if (recorderRef.current?.state === "recording") recorderRef.current.stop();
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  async function start() {
    setLocalError("");
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setLocalError("Voice recording is not supported in this browser.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks: BlobPart[] = [];

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.push(event.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        recorderRef.current = null;
        setRecording(false);

        const mimeType = recorder.mimeType || "audio/webm";
        const baseType = mimeType.split(";", 1)[0].trim().toLowerCase();
        const ext = EXTENSIONS[baseType] ?? "webm";
        const blob = new Blob(chunks, { type: baseType || "audio/webm" });
        if (blob.size === 0) {
          setLocalError("No audio was recorded.");
          return;
        }
        try {
          const result = await transcribe({
            orgId,
            audio: blob,
            filename: `recording.${ext}`,
          }).unwrap();
          if (result.text.trim()) onTranscribed(result.text.trim());
        } catch {
          // RTK Query error renders below
        }
      };

      streamRef.current = stream;
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch {
      setLocalError("Microphone access was denied or unavailable.");
    }
  }

  function stop() {
    recorderRef.current?.stop();
  }

  return (
    <div>
      <button type="button" onClick={recording ? stop : start} disabled={isLoading}>
        {isLoading ? "Transcribing..." : recording ? "Stop recording" : "Record voice"}
      </button>{" "}
      <small>Voice audio is sent to Groq for transcription and not retained by DeskPilot; see Groq's privacy policy.</small>
      {(localError || error) && (
        <p role="alert">{localError || errorText(error)}</p>
      )}
    </div>
  );
}
