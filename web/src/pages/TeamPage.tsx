import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { useInviteMemberMutation, useMeQuery, useMembersQuery } from "../api";
import TeamsSection from "../components/TeamsSection";
import { errorText } from "../errors";

export default function TeamPage() {
  const { data: me } = useMeQuery();
  const org = me?.organizations[0];
  const { data: members } = useMembersQuery(org?.id ?? 0, { skip: !org });
  const [invite, { isLoading, isSuccess, error }] = useInviteMemberMutation();
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"agent" | "member">("member");

  async function onInvite(event: FormEvent) {
    event.preventDefault();
    if (!org) return;
    try {
      await invite({ orgId: org.id, email, role }).unwrap();
      setEmail("");
    } catch {
      // the error text below says what went wrong
    }
  }

  if (!org) return <p>Loading...</p>;

  return (
    <main style={{ maxWidth: 720, margin: "2rem auto" }}>
      <p><Link to="/tickets">Back to tickets</Link></p>
      <h1>{org.name} team</h1>
      <ul>
        {members?.map((m) => <li key={m.id}>{m.email} - {m.role}</li>)}
      </ul>

      <TeamsSection orgId={org.id} isOwner={org.role === "owner"} members={members ?? []} />

      {org.role === "owner" && (
        <form onSubmit={onInvite}>
          <h2>Invite someone</h2>
          <input
            type="email"
            placeholder="Email"
            value={email}
            required
            onChange={(e) => setEmail(e.target.value)}
          />{" "}
          <select value={role} onChange={(e) => setRole(e.target.value as "agent" | "member")}>
            <option value="member">Employee</option>
            <option value="agent">Support agent</option>
          </select>{" "}
          <button disabled={isLoading}>Send invite</button>
          {isSuccess && <p>Invitation sent. In development the email prints in your Celery worker window.</p>}
          {error && <p role="alert">{errorText(error)}</p>}
        </form>
      )}
    </main>
  );
}
