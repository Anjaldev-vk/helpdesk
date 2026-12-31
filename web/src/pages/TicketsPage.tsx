import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { aiApi } from "../aiApi";
import { api, useCreateTicketMutation, useMeQuery, useTeamsQuery, useTicketsQuery } from "../api";
import VoiceRecorder from "../components/VoiceRecorder";
import { loggedOut } from "../features/auth/authSlice";
import { useAppDispatch } from "../hooks";
import { useTicketFilters } from "../stores/ticketFilters";
import { useDebouncedValue } from "../useDebouncedValue";

const STATUSES = ["open", "in_progress", "resolved", "closed"];
const PRIORITIES = ["low", "medium", "high"];

export default function TicketsPage() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const { data: me, isLoading: meLoading } = useMeQuery();
  const org = me?.organizations[0];

  const { search, status, priority, setSearch, setStatus, setPriority, reset } =
    useTicketFilters();
  const debouncedSearch = useDebouncedValue(search);
  const [page, setPage] = useState(1);

  const { data, isFetching } = useTicketsQuery(
    {
      orgId: org?.id ?? 0,
      page,
      search: debouncedSearch.trim() || undefined,
      status: status || undefined,
      priority: priority || undefined,
    },
    { skip: !org },
  );
  const [createTicket, { isLoading: creating }] = useCreateTicketMutation();
  const { data: teams } = useTeamsQuery(org?.id ?? 0, { skip: !org });
  const [teamId, setTeamId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const hasFilters = Boolean(search || status || priority);

  function logout() {
    dispatch(loggedOut());
    dispatch(api.util.resetApiState()); // never leave one user's data cached for the next
    dispatch(aiApi.util.resetApiState());
    reset(); // or one user's filters
    navigate("/login");
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (!org) return;
    await createTicket({
      orgId: org.id,
      title,
      description,
      priority: "medium",
      team: teamId ? Number(teamId) : undefined,
    }).unwrap();
    setTeamId("");
    setTitle("");
    setDescription("");
    reset();
    setPage(1);
  }

  if (meLoading) return <p>Loading...</p>;
  if (!org) return <p>No workspace found.</p>;

  return (
    <main style={{ maxWidth: 720, margin: "2rem auto" }}>
      <header style={{ display: "flex", justifyContent: "space-between" }}>
        <h1>{org.name} tickets</h1>
        <div>
          {me?.email} ({org.role}) <Link to="/team">Team</Link>{" "}
          <Link to="/documents">Documents</Link> <Link to="/ask">Ask</Link>{" "}
          <button onClick={logout}>Log out</button>
        </div>
      </header>

      <form onSubmit={onCreate}>
        <p><input placeholder="Title" value={title} required onChange={(e) => setTitle(e.target.value)} /></p>
        <p><textarea placeholder="Describe the problem" value={description} required
          onChange={(e) => setDescription(e.target.value)} /></p>
        <VoiceRecorder
          orgId={org.id}
          onTranscribed={(text) =>
            setDescription((prev) => (prev.trim() ? `${prev.trim()}\n${text}` : text))
          }
        />
        <p>
          <select value={teamId} onChange={(e) => setTeamId(e.target.value)}>
            <option value="">No team (any agent can pick it up)</option>
            {teams?.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
        </p>
        <button disabled={creating}>New ticket</button>
      </form>

      <p>
        <input
          placeholder="Search tickets"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1); }}
        />{" "}
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">Any status</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>{" "}
        <select value={priority} onChange={(e) => { setPriority(e.target.value); setPage(1); }}>
          <option value="">Any priority</option>
          {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
        </select>{" "}
        <button onClick={() => { reset(); setPage(1); }} disabled={!hasFilters}>Clear</button>
      </p>

      <ul>
        {data?.results.map((t) => (
          <li key={t.id}>
            <Link to={`/tickets/${t.id}`}><strong>{t.title}</strong></Link> - {t.status}, {t.priority}
          </li>
        ))}
      </ul>
      {data?.results.length === 0 && (
        <p>{hasFilters ? "No tickets match these filters." : "No tickets yet."}</p>
      )}

      <button disabled={!data?.previous || isFetching} onClick={() => setPage(page - 1)}>Previous</button>
      <button disabled={!data?.next || isFetching} onClick={() => setPage(page + 1)}>Next</button>
    </main>
  );
}
