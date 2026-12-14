import { useRef, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import {
  useDeleteDocumentMutation,
  useDocumentsQuery,
  useUploadDocumentMutation,
} from "../aiApi";
import { useMeQuery } from "../api";
import { errorText } from "../errors";

const MAX_BYTES = 1_000_000;

export default function DocumentsPage() {
  const { data: me } = useMeQuery();
  const org = me?.organizations[0];
  const isStaff = org?.role === "owner" || org?.role === "agent";
  const { data: documents, isLoading, error } = useDocumentsQuery(org?.id ?? 0, { skip: !org });
  const [upload, { isLoading: uploading, error: uploadError }] = useUploadDocumentMutation();
  const [remove, { error: removeError }] = useDeleteDocumentMutation();
  const [file, setFile] = useState<File | null>(null);
  const [localError, setLocalError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  function onPick(selected: File | null) {
    setLocalError("");
    setFile(null);
    if (!selected) return;
    if (!/\.(txt|md)$/i.test(selected.name)) {
      setLocalError("Only .txt and .md files are supported for now.");
    } else if (selected.size > MAX_BYTES) {
      setLocalError("That file is larger than 1 MB.");
    } else {
      setFile(selected);
    }
  }

  async function onUpload(event: FormEvent) {
    event.preventDefault();
    if (!org || !file) return;
    try {
      await upload({ orgId: org.id, file }).unwrap();
      setFile(null);
      if (inputRef.current) inputRef.current.value = "";
    } catch {
      // uploadError shows the reason
    }
  }

  async function onDelete(documentId: number, filename: string) {
    if (!org || !window.confirm(`Delete ${filename}? Its content will no longer be searchable.`)) {
      return;
    }
    try {
      await remove({ orgId: org.id, documentId }).unwrap();
    } catch {
      // removeError shows the reason
    }
  }

  if (!org || isLoading) return <p>Loading...</p>;

  return (
    <main style={{ maxWidth: 720, margin: "2rem auto" }}>
      <p><Link to="/tickets">Back to tickets</Link> | <Link to="/ask">Ask your documents</Link></p>
      <h1>{org.name} documents</h1>

      {isStaff && (
        <form onSubmit={onUpload}>
          <input
            ref={inputRef}
            type="file"
            accept=".txt,.md"
            onChange={(e) => onPick(e.target.files?.[0] ?? null)}
          />{" "}
          <button disabled={!file || uploading}>{uploading ? "Uploading..." : "Upload"}</button>
          <p>
            <small>
              .txt or .md, up to 1 MB. The first upload after a restart can take a minute while the
              search model loads.
            </small>
          </p>
          {localError && <p role="alert">{localError}</p>}
          {uploadError && <p role="alert">{errorText(uploadError)}</p>}
        </form>
      )}

      {error && <p role="alert">{errorText(error)}</p>}
      {removeError && <p role="alert">{errorText(removeError)}</p>}
      {documents?.length === 0 && (
        <p>No documents yet.{isStaff ? " Upload your first help document above." : ""}</p>
      )}
      <ul>
        {documents?.map((d) => (
          <li key={d.id}>
            {d.filename} <small>({new Date(d.created_at).toLocaleDateString()})</small>{" "}
            {isStaff && <button onClick={() => onDelete(d.id, d.filename)}>Delete</button>}
          </li>
        ))}
      </ul>
    </main>
  );
}
