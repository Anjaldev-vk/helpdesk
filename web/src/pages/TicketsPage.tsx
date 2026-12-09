import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, useCreateTicketMutation, useMeQuery, useTicketsQuery } from "../api";
import { loggedOut } from "../features/auth/authSlice";
import { useAppDispatch } from "../hooks";

export default function TicketsPage() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const { data: me, isLoading: meLoading } = useMeQuery();
  const org = me?.organizations[0];

  const [page, setPage] = useState(1);
  const { data, isFetching } = useTicketsQuery(
    { orgId: org?.id ?? 0, page },
    { skip: !org },
  );
  const [createTicket, { isLoading: creating }] = useCreateTicketMutation();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");

  function logout() {
    dispatch(loggedOut());
    dispatch(api.util.resetApiState()); // never leave one user's data cached for the next
    navigate("/login");
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (!org) return;
    await createTicket({ orgId: org.id, title, description, priority: "medium" }).unwrap();
    setTitle("");
    setDescription("");
    setPage(1);
  }

  if (meLoading) return <p>Loading...</p>;
  if (!org) return <p>No workspace found.</p>;

  return (
    <main style={{ maxWidth: 720, margin: "2rem auto" }}>
      <header style={{ display: "flex", justifyContent: "space-between" }}>
        <h1>{org.name} tickets</h1>
        <div>
          {me?.email} ({org.role}) <Link to="/team">Team</Link> <button onClick={logout}>Log out</button>
        </div>
      </header>

      <form onSubmit={onCreate}>
        <p><input placeholder="Title" value={title} required onChange={(e) => setTitle(e.target.value)} /></p>
        <p><textarea placeholder="Describe the problem" value={description} required
          onChange={(e) => setDescription(e.target.value)} /></p>
        <button disabled={creating}>New ticket</button>
      </form>

      <ul>
        {data?.results.map((t) => (
          <li key={t.id}>
            <Link to={`/tickets/${t.id}`}><strong>{t.title}</strong></Link> - {t.status}, {t.priority}
          </li>
        ))}
      </ul>
      {data?.results.length === 0 && <p>No tickets yet.</p>}

      <button disabled={!data?.previous || isFetching} onClick={() => setPage(page - 1)}>Previous</button>
      <button disabled={!data?.next || isFetching} onClick={() => setPage(page + 1)}>Next</button>
    </main>
  );
}
