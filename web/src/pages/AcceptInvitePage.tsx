import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { useAcceptInviteMutation } from "../api";
import AuthSplitLayout from "../components/AuthSplitLayout";
import { Button, Card, ErrorMessage, Input } from "../components/ui";
import { errorText } from "../errors";

export default function AcceptInvitePage() {
  const token = useSearchParams()[0].get("token") ?? "";
  const [password, setPassword] = useState("");
  const [accept, { isLoading, error }] = useAcceptInviteMutation();
  const navigate = useNavigate();

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      await accept({ token, password }).unwrap();
      navigate("/login");
    } catch {
      // the error text below says what went wrong
    }
  }

  return (
    <AuthSplitLayout
      title="Join your team"
      subtitle={
        token
          ? "New here? Choose a password. Already have an account? Enter your current password."
          : undefined
      }
    >
      <Card>
        {!token ? (
          <div className="space-y-4">
            <ErrorMessage message="This invitation link is incomplete." />
            <p className="text-sm text-ink-muted">
              <Link to="/login" className="font-medium text-signal-blue hover:underline">
                Go to sign in
              </Link>
            </p>
          </div>
        ) : (
          <form onSubmit={onSubmit} className="space-y-4">
            <Input
              label="Password"
              type="password"
              placeholder="Password"
              value={password}
              required
              onChange={(e) => setPassword(e.target.value)}
            />
            {error && <ErrorMessage message={errorText(error)} />}
            <Button type="submit" loading={isLoading} className="w-full">
              Join
            </Button>
          </form>
        )}
      </Card>
    </AuthSplitLayout>
  );
}
