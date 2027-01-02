import { createApi, fetchBaseQuery } from "@reduxjs/toolkit/query/react";
import type { BaseQueryFn, FetchArgs, FetchBaseQueryError } from "@reduxjs/toolkit/query";

import { loggedOut, tokensRefreshed } from "./features/auth/authSlice";
import type { RootState } from "./store";

export interface Tokens {
  access: string;
  refresh: string;
}
export interface Me {
  id: number;
  email: string;
  organizations: { id: number; membership_id: number; name: string; role: string }[];
}
export interface TicketDetail extends Ticket {
  team: number | null;
  assignee: number | null; // a membership id, not a user id
  created_by: number;
  due_at: string | null;
  // present only for owners and agents
  ai_category?: string;
  ai_priority?: string;
  ai_draft?: string;
  ai_sources?: string[];
  ai_needs_human?: boolean | null;
  ai_analyzed_at?: string | null;
}
export interface Comment {
  id: number;
  body: string;
  is_internal: boolean;
  author: number;
  created_at: string;
}
export interface Member {
  id: number;
  email: string;
  role: string;
}
export interface Team {
  id: number;
  name: string;
  members?: number[]; // staff only
}
export interface Ticket {
  id: number;
  title: string;
  description: string;
  status: string;
  priority: string;
  team?: number | null;
  assignee?: number | null;
  due_at?: string | null;
  created_by?: number;
  created_at: string;
}
export interface Page<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

const prepareHeaders = (headers: Headers, { getState }: { getState: () => unknown }) => {
  const token = (getState() as RootState).auth.accessToken;
  if (token) headers.set("Authorization", `Bearer ${token}`);
  return headers;
};

// The refresh endpoint always lives under /api, whichever service is being called
const refreshQuery = fetchBaseQuery({ baseUrl: "/api" });

export function withReauth(
  baseUrl: string,
): BaseQueryFn<string | FetchArgs, unknown, FetchBaseQueryError> {
  const raw = fetchBaseQuery({ baseUrl, prepareHeaders });
  return async (args, api, extra) => {
    let result = await raw(args, api, extra);
    if (result.error?.status === 401) {
      const refresh = (api.getState() as RootState).auth.refreshToken;
      if (!refresh) {
        api.dispatch(loggedOut());
        return result;
      }
      const refreshed = await refreshQuery(
        { url: "/auth/refresh/", method: "POST", body: { refresh } },
        api,
        extra,
      );
      if (refreshed.data) {
        api.dispatch(tokensRefreshed((refreshed.data as { access: string }).access));
        result = await raw(args, api, extra);
      } else {
        api.dispatch(loggedOut());
      }
    }
    return result;
  };
}

export const api = createApi({
  reducerPath: "api",
  baseQuery: withReauth("/api"),
  tagTypes: ["Ticket", "Comment", "Team"],
  endpoints: (build) => ({
    login: build.mutation<Tokens, { email: string; password: string }>({
      query: (body) => ({ url: "/auth/login/", method: "POST", body }),
    }),
    googleLogin: build.mutation<Tokens, { credential: string }>({
      query: (body) => ({ url: "/auth/google/", method: "POST", body }),
    }),
    register: build.mutation<unknown, { email: string; password: string; company_name: string }>({
      query: (body) => ({ url: "/auth/register/", method: "POST", body }),
    }),
    me: build.query<Me, void>({ query: () => "/auth/me/" }),
    tickets: build.query<
      Page<Ticket>,
      { orgId: number; page?: number; search?: string; status?: string; priority?: string }
    >({
      query: ({ orgId, ...params }) => ({ url: `/orgs/${orgId}/tickets/`, params }),
      providesTags: ["Ticket"],
    }),
    createTicket: build.mutation<
      Ticket,
      { orgId: number; title: string; description: string; priority: string; team?: number }
    >({
      query: ({ orgId, ...body }) => ({ url: `/orgs/${orgId}/tickets/`, method: "POST", body }),
      invalidatesTags: ["Ticket"],
    }),
    ticket: build.query<TicketDetail, { orgId: number; ticketId: number }>({
      query: ({ orgId, ticketId }) => `/orgs/${orgId}/tickets/${ticketId}/`,
      providesTags: (_r, _e, { ticketId }) => [{ type: "Ticket", id: ticketId }],
    }),
    updateTicket: build.mutation<
      TicketDetail,
      {
        orgId: number;
        ticketId: number;
        status?: string;
        priority?: string;
        assignee?: number | null;
        team?: number | null;
      }
    >({
      query: ({ orgId, ticketId, ...body }) => ({
        url: `/orgs/${orgId}/tickets/${ticketId}/`,
        method: "PATCH",
        body,
      }),
      invalidatesTags: ["Ticket"], // refreshes the list and every detail
    }),
    comments: build.query<Comment[], { orgId: number; ticketId: number }>({
      query: ({ orgId, ticketId }) => `/orgs/${orgId}/tickets/${ticketId}/comments/`,
      providesTags: (_r, _e, { ticketId }) => [{ type: "Comment", id: ticketId }],
    }),
    addComment: build.mutation<
      Comment,
      { orgId: number; ticketId: number; body: string; is_internal: boolean }
    >({
      query: ({ orgId, ticketId, ...body }) => ({
        url: `/orgs/${orgId}/tickets/${ticketId}/comments/`,
        method: "POST",
        body,
      }),
      invalidatesTags: (_r, _e, { ticketId }) => [{ type: "Comment", id: ticketId }],
    }),
    members: build.query<Member[], number>({
      query: (orgId) => `/orgs/${orgId}/members/`,
    }),
    teams: build.query<Team[], number>({
      query: (orgId) => `/orgs/${orgId}/teams/`,
      providesTags: ["Team"],
    }),
    createTeam: build.mutation<Team, { orgId: number; name: string }>({
      query: ({ orgId, ...body }) => ({ url: `/orgs/${orgId}/teams/`, method: "POST", body }),
      invalidatesTags: ["Team"],
    }),
    deleteTeam: build.mutation<void, { orgId: number; teamId: number }>({
      query: ({ orgId, teamId }) => ({ url: `/orgs/${orgId}/teams/${teamId}/`, method: "DELETE" }),
      invalidatesTags: ["Team", "Ticket"],
    }),
    setTeamMembers: build.mutation<Team, { orgId: number; teamId: number; membershipIds: number[] }>({
      query: ({ orgId, teamId, membershipIds }) => ({
        url: `/orgs/${orgId}/teams/${teamId}/members/`,
        method: "PUT",
        body: { membership_ids: membershipIds },
      }),
      invalidatesTags: ["Team", "Ticket"],
    }),
    acceptInvite: build.mutation<
      { organization: number; role: string },
      { token: string; password: string }
    >({
      query: (body) => ({ url: "/invitations/accept/", method: "POST", body }),
    }),
    inviteMember: build.mutation<
      unknown,
      { orgId: number; email: string; role: "agent" | "member" }
    >({
      query: ({ orgId, ...body }) => ({
        url: `/orgs/${orgId}/invitations/`,
        method: "POST",
        body,
      }),
    }),
  }),
});

export const {
  useLoginMutation,
  useGoogleLoginMutation,
  useRegisterMutation,
  useMeQuery,
  useTicketsQuery,
  useCreateTicketMutation,
  useTicketQuery,
  useUpdateTicketMutation,
  useCommentsQuery,
  useAddCommentMutation,
  useMembersQuery,
  useTeamsQuery,
  useCreateTeamMutation,
  useDeleteTeamMutation,
  useSetTeamMembersMutation,
  useAcceptInviteMutation,
  useInviteMemberMutation,
} = api;
