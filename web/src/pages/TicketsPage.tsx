import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import {
  useCreateTicketMutation,
  useMeQuery,
  useMembersQuery,
  useTeamsQuery,
  useTicketsQuery,
} from "../api";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorMessage,
  Input,
  Select,
  Spinner,
  Textarea,
} from "../components/ui";
import VoiceRecorder from "../components/VoiceRecorder";
import { errorText } from "../errors";
import { useTicketFilters } from "../stores/ticketFilters";
import { useDebouncedValue } from "../useDebouncedValue";
import { useNow } from "../useNow";

const STATUSES = ["open", "in_progress", "resolved", "closed"] as const;
const PRIORITIES = ["low", "medium", "high"] as const;

type StatusVariant = (typeof STATUSES)[number];
type PriorityVariant = (typeof PRIORITIES)[number];

export default function TicketsPage() {
  const { data: me, isLoading: meLoading } = useMeQuery();
  const org = me?.organizations[0];
  const isStaff = org?.role === "owner" || org?.role === "agent";

  const { search, status, priority, setSearch, setStatus, setPriority, reset } =
    useTicketFilters();
  const debouncedSearch = useDebouncedValue(search);
  const now = useNow();
  const [page, setPage] = useState(1);

  const { data, isLoading, isFetching, error: ticketsError } = useTicketsQuery(
    {
      orgId: org?.id ?? 0,
      page,
      search: debouncedSearch.trim() || undefined,
      status: status || undefined,
      priority: priority || undefined,
    },
    { skip: !org },
  );
  const [createTicket, { isLoading: creating, error: createError }] = useCreateTicketMutation();
  const { data: teams } = useTeamsQuery(org?.id ?? 0, { skip: !org });
  const { data: members } = useMembersQuery(org?.id ?? 0, { skip: !org || !isStaff });

  const [showCreate, setShowCreate] = useState(false);
  const [teamId, setTeamId] = useState("");
  const [createPriority, setCreatePriority] = useState<PriorityVariant>("medium");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const hasFilters = Boolean(search || status || priority);

  const teamNames = new Map((teams ?? []).map((t) => [t.id, t.name]));
  const memberEmails = new Map((members ?? []).map((m) => [m.id, m.email]));

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (!org) return;
    try {
      await createTicket({
        orgId: org.id,
        title,
        description,
        priority: createPriority,
        team: teamId ? Number(teamId) : undefined,
      }).unwrap();
      setTeamId("");
      setCreatePriority("medium");
      setTitle("");
      setDescription("");
      setShowCreate(false);
      reset();
      setPage(1);
    } catch {
      // createError displays below
    }
  }

  if (meLoading) {
    return (
      <div className="flex items-center justify-center py-16 text-slate-500">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }
  if (!org) {
    return (
      <EmptyState
        title="No workspace found"
        description="Your account does not belong to a workspace yet."
      />
    );
  }

  return (
    <main className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            {org.name} tickets
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Signed in as {me?.email} ({org.role})
          </p>
        </div>
        <Button
          type="button"
          variant={showCreate ? "secondary" : "primary"}
          onClick={() => setShowCreate((open) => !open)}
        >
          {showCreate ? "Close" : "New ticket"}
        </Button>
      </div>

      {showCreate && (
        <Card>
          <h2 className="mb-4 text-base font-semibold text-slate-900">Create a ticket</h2>
          <form onSubmit={onCreate} className="space-y-4">
            <Input
              label="Title"
              placeholder="Title"
              value={title}
              required
              onChange={(e) => setTitle(e.target.value)}
            />
            <Textarea
              label="Description"
              placeholder="Describe the problem"
              rows={4}
              value={description}
              required
              onChange={(e) => setDescription(e.target.value)}
            />
            <VoiceRecorder
              orgId={org.id}
              onTranscribed={(text) =>
                setDescription((prev) => (prev.trim() ? `${prev.trim()}\n${text}` : text))
              }
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <Select
                label="Priority"
                value={createPriority}
                onChange={(e) => setCreatePriority(e.target.value as PriorityVariant)}
              >
                {PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </Select>
              <Select
                label="Team"
                value={teamId}
                onChange={(e) => setTeamId(e.target.value)}
              >
                <option value="">No team (any agent can pick it up)</option>
                {teams?.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name}
                  </option>
                ))}
              </Select>
            </div>
            {createError && <ErrorMessage message={errorText(createError)} />}
            <div className="flex flex-wrap items-center gap-2">
              <Button type="submit" loading={creating}>
                {creating ? "Creating..." : "Create ticket"}
              </Button>
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1 min-w-0">
            <Input
              label="Search"
              placeholder="Search tickets"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <div className="w-full sm:w-40">
            <Select
              label="Status"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">Any status</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </Select>
          </div>
          <div className="w-full sm:w-40">
            <Select
              label="Priority"
              value={priority}
              onChange={(e) => {
                setPriority(e.target.value);
                setPage(1);
              }}
            >
              <option value="">Any priority</option>
              {PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </Select>
          </div>
          <Button
            type="button"
            variant="secondary"
            onClick={() => {
              reset();
              setPage(1);
            }}
            disabled={!hasFilters}
            className="w-full sm:w-auto"
          >
            Clear
          </Button>
        </div>
      </Card>

      {ticketsError && <ErrorMessage message={errorText(ticketsError)} />}

      {isLoading ? (
        <div className="flex items-center justify-center py-12 text-slate-500">
          <Spinner className="h-6 w-6" />
        </div>
      ) : data?.results.length === 0 ? (
        <EmptyState
          title={hasFilters ? "No tickets match these filters." : "No tickets yet."}
          description={
            hasFilters
              ? "Try clearing or changing your search filters."
              : "Create your first ticket using the New ticket button above."
          }
          action={
            hasFilters ? (
              <Button
                type="button"
                variant="secondary"
                onClick={() => {
                  reset();
                  setPage(1);
                }}
              >
                Clear filters
              </Button>
            ) : (
              <Button type="button" onClick={() => setShowCreate(true)}>
                New ticket
              </Button>
            )
          }
        />
      ) : (
        <ul className="space-y-3">
          {data?.results.map((t) => {
            const isOverdue = Boolean(
              t.due_at &&
                (t.status === "open" || t.status === "in_progress") &&
                new Date(t.due_at).getTime() < now,
            );
            const teamLabel = t.team ? (teamNames.get(t.team) ?? `Team #${t.team}`) : "No team";
            const assigneeLabel = isStaff
              ? t.assignee
                ? (memberEmails.get(t.assignee) ?? `Member #${t.assignee}`)
                : "Unassigned"
              : t.assignee
                ? "Assigned"
                : "Unassigned";

            return (
              <li key={t.id}>
                <Link to={`/tickets/${t.id}`} className="block group">
                  <Card
                    className={`p-4 transition-colors group-hover:border-indigo-300 ${
                      isOverdue ? "border-red-200 bg-red-50/40" : ""
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="min-w-0 flex-1">
                        <h2 className="break-words text-base font-semibold text-slate-900 group-hover:text-indigo-600">
                          {t.title}
                        </h2>
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant={t.status as StatusVariant}>{t.status}</Badge>
                        <Badge variant={t.priority as PriorityVariant}>{t.priority}</Badge>
                        {isOverdue && (
                          <span className="inline-flex items-center rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-700">
                            Overdue
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                      <span>Team: {teamLabel}</span>
                      <span className="truncate max-w-full">Assignee: {assigneeLabel}</span>
                      <span>Created {new Date(t.created_at).toLocaleDateString()}</span>
                      {t.due_at && (
                        <span className={isOverdue ? "font-medium text-red-600" : ""}>
                          Due {new Date(t.due_at).toLocaleString()}
                        </span>
                      )}
                    </div>
                  </Card>
                </Link>
              </li>
            );
          })}
        </ul>
      )}

      {(data?.previous || data?.next) && (
        <div className="flex items-center justify-between pt-2">
          <Button
            type="button"
            variant="secondary"
            disabled={!data?.previous || isFetching}
            onClick={() => setPage(page - 1)}
          >
            Previous
          </Button>
          <span className="text-xs text-slate-500">Page {page}</span>
          <Button
            type="button"
            variant="secondary"
            disabled={!data?.next || isFetching}
            onClick={() => setPage(page + 1)}
          >
            Next
          </Button>
        </div>
      )}
    </main>
  );
}
