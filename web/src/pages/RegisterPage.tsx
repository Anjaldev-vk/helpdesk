import { useState, type ChangeEvent, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { useLoginMutation, useRegisterMutation } from "../api";
import AuthSplitLayout from "../components/AuthSplitLayout";
import GoogleAuthButton from "../components/GoogleAuthButton";
import { Button, Card, ErrorMessage, Input } from "../components/ui";
import { useCompleteAuth } from "../features/auth/useCompleteAuth";

export default function RegisterPage() {
  const [form, setForm] = useState({ email: "", password: "", company_name: "" });
  const [register, { isLoading, error }] = useRegisterMutation();
  const [login] = useLoginMutation();
  const completeAuth = useCompleteAuth();

  const set = (key: keyof typeof form) => (e: ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [key]: e.target.value });

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      await register(form).unwrap();
      const tokens = await login({ email: form.email, password: form.password }).unwrap();
      completeAuth(tokens);
    } catch {
      // the error object below shows what the API said
    }
  }

  return (
    <AuthSplitLayout
      title="Create workspace"
      subtitle="Set up a support desk for your company."
      footer={
        <p className="text-sm text-ink-muted">
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-signal-blue hover:underline">
            Sign in
          </Link>
        </p>
      }
    >
      <Card>
        <form onSubmit={onSubmit} className="space-y-4">
          <Input
            label="Company name"
            placeholder="Company name"
            value={form.company_name}
            required
            onChange={set("company_name")}
          />
          <Input
            label="Email"
            type="email"
            placeholder="Email"
            value={form.email}
            required
            onChange={set("email")}
          />
          <Input
            label="Password"
            type="password"
            placeholder="Password"
            value={form.password}
            required
            onChange={set("password")}
          />
          {error && "data" in error && (
            <ErrorMessage>
              <pre className="whitespace-pre-wrap font-mono text-xs">
                {JSON.stringify(error.data, null, 2)}
              </pre>
            </ErrorMessage>
          )}
          <Button type="submit" loading={isLoading} className="w-full">
            Create workspace
          </Button>
        </form>

        <GoogleAuthButton />
      </Card>
    </AuthSplitLayout>
  );
}
