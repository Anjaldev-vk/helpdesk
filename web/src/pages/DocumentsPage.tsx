import { useRef, useState, type FormEvent } from "react";

import {
  useDeleteDocumentMutation,
  useDocumentsQuery,
  useUploadDocumentMutation,
} from "../aiApi";
import { useMeQuery } from "../api";
import { Button, Card, EmptyState, ErrorMessage, Spinner } from "../components/ui";
import { errorText } from "../errors";

const MAX_BYTES = 1_000_000;

export default function DocumentsPage() {
  const { data: me } = useMeQuery();
  const org = me?.organizations[0];
  const isStaff = org?.role === "owner" || org?.role === "agent";
  const { data: documents, isLoading, error } = useDocumentsQuery(org?.id ?? 0, { skip: !org });
  const [upload, { isLoading: uploading, error: uploadError }] = useUploadDocumentMutation();
  const [remove, { isLoading: removing, error: removeError }] = useDeleteDocumentMutation();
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

  if (!org || isLoading) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-500">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  return (
    <main className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
          {org.name} documents
        </h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Company knowledge base indexed for RAG search and AI ticket drafts
        </p>
      </div>

      {isStaff && (
        <Card>
          <h2 className="mb-3 text-base font-semibold text-slate-900">Upload document</h2>
          <form onSubmit={onUpload} className="space-y-3">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <input
                ref={inputRef}
                type="file"
                accept=".txt,.md"
                onChange={(e) => onPick(e.target.files?.[0] ?? null)}
                className="block w-full min-w-0 flex-1 text-sm text-slate-600 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-slate-700 hover:file:bg-slate-50"
              />
              <Button
                type="submit"
                disabled={!file || uploading}
                loading={uploading}
                className="w-full sm:w-auto"
              >
                {uploading ? "Uploading..." : "Upload"}
              </Button>
            </div>
            <p className="text-xs text-slate-500">
              .txt or .md, up to 1 MB. The first upload after a restart can take a minute while the
              search model loads.
              {file ? ` Selected: ${file.name}` : ""}
            </p>
            {localError && <ErrorMessage message={localError} />}
            {uploadError && <ErrorMessage message={errorText(uploadError)} />}
          </form>
        </Card>
      )}

      {error && <ErrorMessage message={errorText(error)} />}
      {removeError && <ErrorMessage message={errorText(removeError)} />}

      {documents?.length === 0 ? (
        <EmptyState
          title="No documents yet."
          description={isStaff ? "Upload your first help document above." : undefined}
        />
      ) : (
        <Card className="p-0 overflow-hidden">
          <ul className="divide-y divide-slate-200">
            {documents?.map((d) => (
              <li
                key={d.id}
                className="flex flex-wrap items-center justify-between gap-3 px-6 py-4"
              >
                <div className="min-w-0 flex-1">
                  <p className="break-all text-sm font-medium text-slate-900">{d.filename}</p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Uploaded {new Date(d.created_at).toLocaleDateString()}
                  </p>
                </div>
                {isStaff && (
                  <Button
                    type="button"
                    variant="danger"
                    disabled={removing}
                    onClick={() => onDelete(d.id, d.filename)}
                    className="px-3 py-1.5 text-xs"
                  >
                    Delete
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </main>
  );
}
