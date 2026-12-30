import { useState, type FormEvent } from "react";

import {
  useCreateTeamMutation,
  useDeleteTeamMutation,
  useSetTeamMembersMutation,
  useTeamsQuery,
  type Member,
} from "../api";
import { errorText } from "../errors";

interface Props {
  orgId: number;
  isOwner: boolean;
  members: Member[];
}

export default function TeamsSection({ orgId, isOwner, members }: Props) {
  const { data: teams } = useTeamsQuery(orgId);
  const [createTeam, { error: createError }] = useCreateTeamMutation();
  const [deleteTeam, { error: deleteError }] = useDeleteTeamMutation();
  const [setMembers, { error: membersError }] = useSetTeamMembersMutation();
  const [name, setName] = useState("");
  const staff = members.filter((m) => m.role !== "member");

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    try {
      await createTeam({ orgId, name: name.trim() }).unwrap();
      setName("");
    } catch {
      // the error text below says what went wrong
    }
  }

  function toggle(teamId: number, current: number[], membershipId: number) {
    const next = current.includes(membershipId)
      ? current.filter((id) => id !== membershipId)
      : [...current, membershipId];
    void setMembers({ orgId, teamId, membershipIds: next });
  }

  function onDelete(teamId: number, teamName: string) {
    const warning =
      `Delete ${teamName}? Its tickets will have no team, which makes them visible to every agent.`;
    if (window.confirm(warning)) void deleteTeam({ orgId, teamId });
  }

  return (
    <section>
      <h2>Teams</h2>
      {teams?.length === 0 && <p>No teams yet.</p>}
      {teams?.map((team) => (
        <div key={team.id} style={{ margin: "12px 0" }}>
          <strong>{team.name}</strong>
          {isOwner && (
            <>
              {" "}<button onClick={() => onDelete(team.id, team.name)}>Delete</button>
              <div>
                {staff.map((m) => (
                  <label key={m.id} style={{ marginRight: 12 }}>
                    <input
                      type="checkbox"
                      checked={team.members?.includes(m.id) ?? false}
                      onChange={() => toggle(team.id, team.members ?? [], m.id)}
                    />{" "}
                    {m.email}
                  </label>
                ))}
              </div>
            </>
          )}
        </div>
      ))}

      {isOwner && (
        <form onSubmit={onCreate}>
          <input
            placeholder="New team (for example IT)"
            value={name}
            required
            onChange={(e) => setName(e.target.value)}
          />{" "}
          <button>Create team</button>
        </form>
      )}
      {[createError, deleteError, membersError].map(
        (error, i) => error && <p key={i} role="alert">{errorText(error)}</p>,
      )}
    </section>
  );
}
