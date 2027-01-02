import { useState, type FormEvent } from "react";

import {
  useCreateTeamMutation,
  useDeleteTeamMutation,
  useSetTeamMembersMutation,
  useTeamsQuery,
  type Member,
} from "../api";
import { errorText } from "../errors";
import { Button, Card, EmptyState, ErrorMessage, Input } from "./ui";

interface Props {
  orgId: number;
  isOwner: boolean;
  members: Member[];
}

export default function TeamsSection({ orgId, isOwner, members }: Props) {
  const { data: teams } = useTeamsQuery(orgId);
  const [createTeam, { isLoading: creating, error: createError }] = useCreateTeamMutation();
  const [deleteTeam, { isLoading: deleting, error: deleteError }] = useDeleteTeamMutation();
  const [setMembers, { error: membersError }] = useSetTeamMembersMutation();
  const [name, setName] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);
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

  async function confirmDelete(teamId: number) {
    try {
      await deleteTeam({ orgId, teamId }).unwrap();
      setConfirmDeleteId(null);
    } catch {
      // deleteError below shows what went wrong
    }
  }

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900">Teams</h2>
      </div>

      {teams?.length === 0 && (
        <EmptyState
          title="No teams yet."
          description={isOwner ? "Create a team below to route tickets to specific staff." : undefined}
        />
      )}

      {teams && teams.length > 0 && (
        <div className="space-y-3">
          {teams.map((team) => {
            const isConfirming = confirmDeleteId === team.id;
            return (
              <Card key={team.id} className="space-y-3 p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <strong className="text-base font-semibold text-slate-900">{team.name}</strong>
                  {isOwner && !isConfirming && (
                    <Button
                      type="button"
                      variant="danger"
                      onClick={() => setConfirmDeleteId(team.id)}
                      className="px-3 py-1.5 text-xs"
                    >
                      Delete
                    </Button>
                  )}
                </div>

                {isOwner && isConfirming && (
                  <div
                    role="alert"
                    className="space-y-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900"
                  >
                    <p>
                      Delete {team.name}? Its tickets will have no team, which makes them visible to
                      every agent.
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        type="button"
                        variant="danger"
                        loading={deleting}
                        onClick={() => void confirmDelete(team.id)}
                        className="px-3 py-1.5 text-xs"
                      >
                        Confirm delete
                      </Button>
                      <Button
                        type="button"
                        variant="secondary"
                        disabled={deleting}
                        onClick={() => setConfirmDeleteId(null)}
                        className="px-3 py-1.5 text-xs"
                      >
                        Cancel
                      </Button>
                    </div>
                  </div>
                )}

                {isOwner && (
                  <div className="flex flex-wrap gap-x-4 gap-y-2 border-t border-slate-100 pt-3">
                    {staff.map((m) => (
                      <label
                        key={m.id}
                        className="inline-flex max-w-full items-center gap-2 text-sm text-slate-700"
                      >
                        <input
                          type="checkbox"
                          checked={team.members?.includes(m.id) ?? false}
                          onChange={() => toggle(team.id, team.members ?? [], m.id)}
                          className="h-4 w-4 shrink-0 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span className="break-all">{m.email}</span>
                      </label>
                    ))}
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}

      {isOwner && (
        <Card>
          <form onSubmit={onCreate} className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex-1">
              <Input
                label="New team"
                placeholder="New team (for example IT)"
                value={name}
                required
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            <Button type="submit" loading={creating} className="w-full sm:w-auto">
              Create team
            </Button>
          </form>
        </Card>
      )}

      {[createError, deleteError, membersError].map(
        (error, i) => error && <ErrorMessage key={i} message={errorText(error)} />,
      )}
    </section>
  );
}
