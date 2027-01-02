import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";

import { useAgentRunsQuery } from "../aiApi";
import {
  useAddCommentMutation,
  useCommentsQuery,
  useMeQuery,
  useMembersQuery,
  useTeamsQuery,
  useTicketQuery,
  useUpdateTicketMutation,
} from "../api";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorMessage,
  Select,
  Spinner,
  Textarea,
} from "../components/ui";
import { errorText } from "../errors";
import { useNow } from "../useNow";

// Mirrors the server's rules for button visibility; the server stays the authority
const NEXT_STATUS: Record<string, string[]> = {
  open: ["in_progress", "closed"],
  in_progress: ["open", "resolved"],
  resolved: ["in_progress", "closed"],
  closed: [],
};

type StatusVariant = "open" | "in_progress" | "resolved" | "closed";
type PriorityVariant = "low" | "medium" | "high";

export default function TicketPage() {
  const ticketId = Number(useParams().ticketId);
  const { data: me } = useMeQuery();
  const org = me?.organizations[0];
  const orgId = org?.id ?? 0;
  const isStaff = org?.role === "owner" || org?.role === "agent";
  const skip = !org || !Number.isInteger(ticketId);

  const { data: ticket, error, isLoading } = useTicketQuery({ orgId, ticketId }, { skip });
  const {
    data: comments,
    isLoading: commentsLoading,
    error: commentsError,
  } = useCommentsQuery({ orgId, ticketId }, { skip });
  const { data: members } = useMembersQuery(orgId, { skip: skip || !isStaff });
  const { data: teams } = useTeamsQuery(orgId, { skip });
  const {
    data: agentRuns,
    isLoading: runsLoading,
    error: runsError,
  } = useAgentRunsQuery({ orgId, ticketId }, { skip: skip || !isStaff });

  const [addComment, { isLoading: sending, error: commentError }] = useAddCommentMutation();
  const [updateTicket, { error: updateError }] = useUpdateTicketMutation();

  const [body, setBody] = useState("");
  const [internal, setInternal] = useState(false);
  const now = useNow();

  if (isLoading || !me) {
    return (
      <div className="flex items-center justify-center py-16 text-slate-500">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }
  if (error || !ticket) {
    const notFound = error && "status" in error && error.status === 404;
    return (
      <div className="space-y-4">
        <Link to="/tickets" className="text-sm font-medium text-indigo-600 hover:text-indigo-500">
          ← Back to tickets
        </Link>
        <ErrorMessage
          message={notFound ? "Ticket not found." : "Could not load this ticket."}
        />
      </div>
    );
  }

  async function onSend(event: FormEvent) {
    event.preventDefault();
    try {
      await addComment({ orgId, ticketId, body, is_internal: internal }).unwrap();
      setBody("");
      setInternal(false);
    } catch {
      // commentError shows the reason
    }
  }

  const change = (patch: {
    status?: string;
    priority?: string;
    assignee?: number | null;
    team?: number | null;
  }) => updateTicket({ orgId, ticketId, ...patch });

  const staffMembers = (members ?? []).filter((m) => m.role !== "member");
  const isOverdue = Boolean(
    ticket.due_at &&
      (ticket.status === "open" || ticket.status === "in_progress") &&
      new Date(ticket.due_at).getTime() < now,
  );
  const teamName = ticket.team
    ? (teams?.find((t) => t.id === ticket.team)?.name ?? `Team #${ticket.team}`)
    : "No team";

  return (
    <main className="space-y-6">
      <div className="space-y-2">
        <Link to="/tickets" className="inline-block text-sm font-medium text-indigo-600 hover:text-indigo-500">
          ← Back to tickets
        </Link>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0 flex-1 space-y-1">
            <h1 className="break-words text-2xl font-semibold tracking-tight text-slate-900">
              {ticket.title}
            </h1>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
              <span>Created {new Date(ticket.created_at).toLocaleString()}</span>
              {ticket.due_at && (
                <span className={isOverdue ? "font-medium text-red-600" : ""}>
                  Respond by {new Date(ticket.due_at).toLocaleString()}
                </span>
              )}
              {org && ticket.assignee === org.membership_id && (
                <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 font-medium text-indigo-700">
                  Assigned to you.
                </span>
              )}
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant={ticket.status as StatusVariant}>{ticket.status}</Badge>
            <Badge variant={ticket.priority as PriorityVariant}>{ticket.priority}</Badge>
            {isOverdue && (
              <span className="inline-flex items-center rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-700">
                Overdue
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2 min-w-0">
          <Card>
            <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
              Description
            </h2>
            <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-800">
              {ticket.description}
            </p>
          </Card>

          <Card className="space-y-4">
            <h2 className="text-base font-semibold text-slate-900">Conversation</h2>
            {commentsError && <ErrorMessage message={errorText(commentsError)} />}
            {commentsLoading ? (
              <div className="flex justify-center py-6 text-slate-500">
                <Spinner />
              </div>
            ) : comments?.length === 0 ? (
              <EmptyState title="No replies yet." description="Post an update or reply below." />
            ) : (
              <div className="space-y-3">
                {comments?.map((c) => (
                  <article
                    key={c.id}
                    className={`rounded-lg border p-3.5 ${
                      c.is_internal
                        ? "border-amber-300 bg-amber-50/70"
                        : "border-slate-200 bg-slate-50/60"
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                      <span className="font-medium text-slate-700">
                        {c.author === me.id ? "You" : `User #${c.author}`} ·{" "}
                        {new Date(c.created_at).toLocaleString()}
                      </span>
                      {c.is_internal && (
                        <span className="inline-flex items-center rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                          Internal note
                        </span>
                      )}
                    </div>
                    <p className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-800">
                      {c.body}
                    </p>
                  </article>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <form onSubmit={onSend} className="space-y-4">
              <Textarea
                label="Reply"
                placeholder="Write a reply"
                rows={4}
                value={body}
                onChange={(e) => setBody(e.target.value)}
              />
              {isStaff && (
                <label className="flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={internal}
                    onChange={(e) => setInternal(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  Internal note (staff only)
                </label>
              )}
              {commentError && <ErrorMessage message={errorText(commentError)} />}
              <div>
                <Button type="submit" loading={sending} disabled={!body.trim()}>
                  Send
                </Button>
              </div>
            </form>
          </Card>
        </div>

        <aside className="space-y-6 min-w-0">
          {isStaff ? (
            <Card className="space-y-4">
              <h2 className="text-base font-semibold text-slate-900">Manage</h2>
              {NEXT_STATUS[ticket.status]?.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {NEXT_STATUS[ticket.status].map((s) => (
                    <Button
                      key={s}
                      type="button"
                      variant="secondary"
                      onClick={() => change({ status: s })}
                    >
                      Move to {s}
                    </Button>
                  ))}
                </div>
              )}
              <Select
                label="Priority"
                value={ticket.priority}
                onChange={(e) => change({ priority: e.target.value })}
              >
                <option value="low">low</option>
                <option value="medium">medium</option>
                <option value="high">high</option>
              </Select>
              <Select
                label="Assignee"
                value={ticket.assignee ?? ""}
                onChange={(e) =>
                  change({ assignee: e.target.value ? Number(e.target.value) : null })
                }
              >
                <option value="">Unassigned</option>
                {staffMembers.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.email}
                  </option>
                ))}
              </Select>
              <div className="space-y-1.5">
                <Select
                  label="Team"
                  value={ticket.team ?? ""}
                  onChange={(e) =>
                    change({ team: e.target.value ? Number(e.target.value) : null })
                  }
                >
                  <option value="">No team</option>
                  {teams?.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name}
                    </option>
                  ))}
                </Select>
                <small className="block text-xs text-slate-500">
                  Moving a ticket to a team you are not in removes it from your list.
                </small>
              </div>
              {updateError && <ErrorMessage message={errorText(updateError)} />}
            </Card>
          ) : (
            <Card className="space-y-2 text-sm">
              <h2 className="text-base font-semibold text-slate-900">Details</h2>
              <p className="text-slate-600">
                <span className="font-medium text-slate-800">Team:</span> {teamName}
              </p>
              <p className="text-slate-600">
                <span className="font-medium text-slate-800">Status:</span> {ticket.status}
              </p>
              <p className="text-slate-600">
                <span className="font-medium text-slate-800">Priority:</span> {ticket.priority}
              </p>
            </Card>
          )}

          {isStaff && ticket.ai_analyzed_at && (
            <Card className="space-y-3">
              <h2 className="text-base font-semibold text-slate-900">AI suggestion</h2>
              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
                <span>
                  Category: <strong className="text-slate-900">{ticket.ai_category}</strong>
                </span>
                <span>
                  Suggested priority:{" "}
                  <strong className="text-slate-900">{ticket.ai_priority}</strong>
                </span>
              </div>
              {ticket.ai_needs_human ? (
                <p className="text-sm text-slate-600">
                  The AI found no answer in your documents. Please handle this one yourself.
                </p>
              ) : (
                <>
                  {/* LLM output is untrusted: render it as plain text, never as HTML */}
                  <p className="whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-3 text-sm text-slate-800 border border-slate-200">
                    {ticket.ai_draft}
                  </p>
                  <p className="text-xs text-slate-500">
                    Sources: {ticket.ai_sources?.join(", ")}
                  </p>
                  <Button
                    type="button"
                    variant="secondary"
                    className="w-full"
                    onClick={() => {
                      setBody(ticket.ai_draft ?? "");
                      setInternal(false);
                    }}
                  >
                    Use as reply (you can edit it first)
                  </Button>
                </>
              )}
            </Card>
          )}

          {isStaff && (
            <Card className="space-y-3">
              <h2 className="text-base font-semibold text-slate-900">Agent history</h2>
              {runsError && <ErrorMessage message={errorText(runsError)} />}
              {runsLoading ? (
                <div className="flex justify-center py-4 text-slate-500">
                  <Spinner />
                </div>
              ) : !agentRuns || agentRuns.length === 0 ? (
                <p className="text-sm text-slate-500">No agent runs logged yet.</p>
              ) : (
                <ul className="space-y-2.5 text-xs text-slate-600">
                  {agentRuns.map((run) => {
                    const timestamp = run.run_id.split("#")[0];
                    const chunkStep = run.steps.find((s) => s.step === "retrieve");
                    return (
                      <li
                        key={run.run_id}
                        className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 space-y-1"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-1">
                          <strong className="text-slate-900">{run.status}</strong>
                          <span>{run.latency_ms}ms</span>
                        </div>
                        <p className="truncate text-slate-500">
                          {run.model || "unknown"} - {new Date(timestamp).toLocaleString()}
                        </p>
                        {chunkStep?.chunk_ids && chunkStep.chunk_ids.length > 0 && (
                          <p className="text-slate-600">
                            chunks [{chunkStep.chunk_ids.join(", ")}]
                          </p>
                        )}
                        {run.error && <p className="text-red-600 break-words">{run.error}</p>}
                      </li>
                    );
                  })}
                </ul>
              )}
            </Card>
          )}
        </aside>
      </div>
    </main>
  );
}
