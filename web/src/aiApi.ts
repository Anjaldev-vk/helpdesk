import { createApi } from "@reduxjs/toolkit/query/react";

import { withReauth } from "./api";

export interface DocumentItem {
  id: number;
  filename: string;
  created_at: string;
}
export interface AskResult {
  found: boolean;
  answer: string;
  sources: string[];
}
export interface TranscribeResult {
  text: string;
}

export const aiApi = createApi({
  reducerPath: "aiApi",
  baseQuery: withReauth("/ai"),
  tagTypes: ["Document"],
  endpoints: (build) => ({
    documents: build.query<DocumentItem[], number>({
      query: (orgId) => `/orgs/${orgId}/documents`,
      providesTags: ["Document"],
    }),
    uploadDocument: build.mutation<DocumentItem, { orgId: number; file: File }>({
      query: ({ orgId, file }) => {
        const body = new FormData();
        body.append("file", file);
        return { url: `/orgs/${orgId}/documents`, method: "POST", body };
      },
      invalidatesTags: ["Document"],
    }),
    deleteDocument: build.mutation<void, { orgId: number; documentId: number }>({
      query: ({ orgId, documentId }) => ({
        url: `/orgs/${orgId}/documents/${documentId}`,
        method: "DELETE",
      }),
      invalidatesTags: ["Document"],
    }),
    ask: build.mutation<AskResult, { orgId: number; question: string }>({
      query: ({ orgId, ...body }) => ({
        url: `/orgs/${orgId}/ask`,
        method: "POST",
        body,
      }),
    }),
    transcribe: build.mutation<TranscribeResult, { orgId: number; audio: Blob; filename: string }>({
      query: ({ orgId, audio, filename }) => {
        const body = new FormData();
        body.append("file", audio, filename);
        return { url: `/orgs/${orgId}/transcribe`, method: "POST", body };
      },
    }),
  }),
});

export const {
  useDocumentsQuery,
  useUploadDocumentMutation,
  useDeleteDocumentMutation,
  useAskMutation,
  useTranscribeMutation,
} = aiApi;
