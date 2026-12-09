import { useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { useAcceptInviteMutation } from "../api";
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

  if (!token) return <p>This invitation link is incomplete.</p>;

  return (
    <main style={{ maxWidth: 360, margin: "4rem auto" }}>
      <h1>Join your team</h1>
      <p>New here? Choose a password. Already have an account? Enter your current password.</p>
      <form onSubmit={onSubmit}>
        <p>
          <input
            type="password"
            placeholder="Password"
            value={password}
            required
            onChange={(e) => setPassword(e.target.value)}
          />
        </p>
        <button disabled={isLoading}>Join</button>
        {error && <p role="alert">{errorText(error)}</p>}
      </form>
    </main>
  );
}
