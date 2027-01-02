import { useState, type FormEvent } from "react";

import { useInviteMemberMutation, useMeQuery, useMembersQuery } from "../api";
import TeamsSection from "../components/TeamsSection";
import { Badge, Button, Card, ErrorMessage, Input, Select, Spinner } from "../components/ui";
import { errorText } from "../errors";

type RoleVariant = "owner" | "agent" | "member";

export default function TeamPage() {
  const { data: me } = useMeQuery();
  const org = me?.organizations[0];
  const { data: members, isLoading: membersLoading, error: membersError } = useMembersQuery(
    org?.id ?? 0,
    { skip: !org },
  );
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

  if (!org) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-500">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  return (
    <main className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{org.name} team</h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Workspace members and support routing teams
        </p>
      </div>

      <Card className="p-0 overflow-hidden">
        <div className="border-b border-slate-200 px-6 py-4">
          <h2 className="text-base font-semibold text-slate-900">Members</h2>
        </div>

        {membersLoading ? (
          <div className="flex items-center justify-center py-8 text-slate-500">
            <Spinner className="h-5 w-5" />
          </div>
        ) : membersError ? (
          <div className="p-6">
            <ErrorMessage message={errorText(membersError)} />
          </div>
        ) : (
          <ul className="divide-y divide-slate-200">
            {members?.map((m) => (
              <li
                key={m.id}
                className="flex flex-wrap items-center justify-between gap-2 px-6 py-3.5"
              >
                <span className="min-w-0 break-all text-sm font-medium text-slate-900">
                  {m.email}
                </span>
                <Badge variant={m.role as RoleVariant}>{m.role}</Badge>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <TeamsSection orgId={org.id} isOwner={org.role === "owner"} members={members ?? []} />

      {org.role === "owner" && (
        <Card>
          <h2 className="mb-4 text-base font-semibold text-slate-900">Invite someone</h2>
          <form onSubmit={onInvite} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-[1fr_12rem_auto] sm:items-end">
              <Input
                label="Email"
                type="email"
                placeholder="Email"
                value={email}
                required
                onChange={(e) => setEmail(e.target.value)}
              />
              <Select
                label="Role"
                value={role}
                onChange={(e) => setRole(e.target.value as "agent" | "member")}
              >
                <option value="member">Employee</option>
                <option value="agent">Support agent</option>
              </Select>
              <Button type="submit" loading={isLoading} className="w-full sm:w-auto">
                Send invite
              </Button>
            </div>
            {isSuccess && (
              <p className="rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm text-emerald-700">
                Invitation sent. In development the email prints in your Celery worker window.
              </p>
            )}
            {error && <ErrorMessage message={errorText(error)} />}
          </form>
        </Card>
      )}
    </main>
  );
}
