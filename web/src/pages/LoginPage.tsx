import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { useLoginMutation } from "../api";
import AuthSplitLayout from "../components/AuthSplitLayout";
import GoogleAuthButton from "../components/GoogleAuthButton";
import { Button, Card, ErrorMessage, Input } from "../components/ui";
import { useCompleteAuth } from "../features/auth/useCompleteAuth";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [login, { isLoading, isError }] = useLoginMutation();
  const completeAuth = useCompleteAuth();

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      const tokens = await login({ email, password }).unwrap();
      completeAuth(tokens);
    } catch {
      // isError renders the message below
    }
  }

  return (
    <AuthSplitLayout
      title="Sign in to your desk"
      subtitle="Enter your workspace email and password."
      footer={
        <p className="text-sm text-ink-muted">
          New company?{" "}
          <Link to="/register" className="font-medium text-signal-blue hover:underline">
            Create workspace
          </Link>
        </p>
      }
    >
      <Card>
        <form onSubmit={onSubmit} className="space-y-4">
          <Input
            label="Email"
            type="email"
            placeholder="Email"
            value={email}
            required
            onChange={(e) => setEmail(e.target.value)}
          />
          <Input
            label="Password"
            type="password"
            placeholder="Password"
            value={password}
            required
            onChange={(e) => setPassword(e.target.value)}
          />
          {isError && (
            <ErrorMessage message="Wrong email or password, or too many attempts." />
          )}
          <Button type="submit" loading={isLoading} className="w-full">
            {isLoading ? "Signing in..." : "Sign in"}
          </Button>
        </form>

        <GoogleAuthButton />
      </Card>
    </AuthSplitLayout>
  );
}
