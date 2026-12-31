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
import { errorText } from "../errors";

// Mirrors the server's rules for button visibility; the server stays the authority
const NEXT_STATUS: Record<string, string[]> = {
  open: ["in_progress", "closed"],
  in_progress: ["open", "resolved"],
  resolved: ["in_progress", "closed"],
  closed: [],
};

export default function TicketPage() {
  const ticketId = Number(useParams().ticketId);
  const { data: me } = useMeQuery();
  const org = me?.organizations[0];
  const orgId = org?.id ?? 0;
  const isStaff = org?.role === "owner" || org?.role === "agent";
  const skip = !org || !Number.isInteger(ticketId);

  const { data: ticket, error, isLoading } = useTicketQuery({ orgId, ticketId }, { skip });
  const { data: comments } = useCommentsQuery({ orgId, ticketId }, { skip });
  const { data: members } = useMembersQuery(orgId, { skip: skip || !isStaff });
  const { data: teams } = useTeamsQuery(orgId, { skip });
  const { data: agentRuns } = useAgentRunsQuery({ orgId, ticketId }, { skip: skip || !isStaff });
  const [addComment, { isLoading: sending, error: commentError }] = useAddCommentMutation();
  const [updateTicket, { error: updateError }] = useUpdateTicketMutation();

  const [body, setBody] = useState("");
  const [internal, setInternal] = useState(false);

  if (isLoading || !me) return <p>Loading...</p>;
  if (error || !ticket) {
    const notFound = error && "status" in error && error.status === 404;
    return <p>{notFound ? "Ticket not found." : "Could not load this ticket."}</p>;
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
  }) =>
    updateTicket({ orgId, ticketId, ...patch });

  const staffMembers = (members ?? []).filter((m) => m.role !== "member");

  return (
    <main style={{ maxWidth: 720, margin: "2rem auto" }}>
      <p><Link to="/tickets">Back to tickets</Link></p>
      <h1>{ticket.title}</h1>
      <p>
        {ticket.status} - {ticket.priority}
        {ticket.due_at && ` - respond by ${new Date(ticket.due_at).toLocaleString()}`}
      </p>
      {org && ticket.assignee === org.membership_id && <p>Assigned to you.</p>}
      <p style={{ whiteSpace: "pre-wrap" }}>{ticket.description}</p>

      {isStaff && (
        <section>
          <h2>Manage</h2>
          {NEXT_STATUS[ticket.status]?.map((s) => (
            <button key={s} onClick={() => change({ status: s })}>Move to {s}</button>
          ))}
          <p>
            <label>
              Priority{" "}
              <select value={ticket.priority} onChange={(e) => change({ priority: e.target.value })}>
                <option value="low">low</option>
                <option value="medium">medium</option>
                <option value="high">high</option>
              </select>
            </label>
          </p>
          <p>
            <label>
              Assignee{" "}
              <select
                value={ticket.assignee ?? ""}
                onChange={(e) => change({ assignee: e.target.value ? Number(e.target.value) : null })}
              >
                <option value="">Unassigned</option>
                {staffMembers.map((m) => (
                  <option key={m.id} value={m.id}>{m.email}</option>
                ))}
              </select>
            </label>
          </p>
          <p>
            <label>
              Team{" "}
              <select
                value={ticket.team ?? ""}
                onChange={(e) => change({ team: e.target.value ? Number(e.target.value) : null })}
              >
                <option value="">No team</option>
                {teams?.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
            </label>{" "}
            <small>Moving a ticket to a team you are not in removes it from your list.</small>
          </p>
          {updateError && <p role="alert">{errorText(updateError)}</p>}
        </section>
      )}

      {isStaff && ticket.ai_analyzed_at && (
        <section>
          <h2>AI suggestion</h2>
          <p>Category: {ticket.ai_category}, suggested priority: {ticket.ai_priority}</p>
          {ticket.ai_needs_human ? (
            <p>The AI found no answer in your documents. Please handle this one yourself.</p>
          ) : (
            <>
              {/* LLM output is untrusted: render it as plain text, never as HTML */}
              <p style={{ whiteSpace: "pre-wrap" }}>{ticket.ai_draft}</p>
              <p>Sources: {ticket.ai_sources?.join(", ")}</p>
              <button onClick={() => { setBody(ticket.ai_draft ?? ""); setInternal(false); }}>
                Use as reply (you can edit it first)
              </button>
            </>
          )}
        </section>
      )}

      {isStaff && (
        <section>
          <h2>Agent history</h2>
          {!agentRuns || agentRuns.length === 0 ? (
            <p>No agent runs logged yet.</p>
          ) : (
            <ul>
              {agentRuns.map((run) => {
                const timestamp = run.run_id.split("#")[0];
                const chunkStep = run.steps.find((s) => s.step === "retrieve");
                return (
                  <li key={run.run_id}>
                    <strong>{run.status}</strong> - {run.model || "unknown"} ({run.latency_ms}ms) -{" "}
                    {new Date(timestamp).toLocaleString()}
                    {chunkStep?.chunk_ids && chunkStep.chunk_ids.length > 0 && (
                      <> - chunks [{chunkStep.chunk_ids.join(", ")}]</>
                    )}
                    {run.error && <> - {run.error}</>}
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      )}

      <section>
        <h2>Conversation</h2>
        {comments?.length === 0 && <p>No replies yet.</p>}
        {comments?.map((c) => (
          <article
            key={c.id}
            style={{ borderLeft: `3px solid ${c.is_internal ? "orange" : "#ccc"}`, paddingLeft: 8, margin: "8px 0" }}
          >
            <small>
              {c.author === me.id ? "You" : `User #${c.author}`} - {new Date(c.created_at).toLocaleString()}
              {c.is_internal && " - internal note"}
            </small>
            <p style={{ whiteSpace: "pre-wrap" }}>{c.body}</p>
          </article>
        ))}

        <form onSubmit={onSend}>
          <p>
            <textarea
              placeholder="Write a reply"
              value={body}
              onChange={(e) => setBody(e.target.value)}
              style={{ width: "100%" }}
            />
          </p>
          {isStaff && (
            <label>
              <input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} />
              {" "}Internal note (staff only)
            </label>
          )}
          <p><button disabled={sending || !body.trim()}>Send</button></p>
          {commentError && <p role="alert">{errorText(commentError)}</p>}
        </form>
      </section>
    </main>
  );
}
