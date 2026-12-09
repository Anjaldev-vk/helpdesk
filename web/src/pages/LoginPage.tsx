import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useLoginMutation } from "../api";
import { loggedIn } from "../features/auth/authSlice";
import { useAppDispatch } from "../hooks";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [login, { isLoading, isError }] = useLoginMutation();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      const tokens = await login({ email, password }).unwrap();
      dispatch(loggedIn(tokens));
      navigate("/tickets");
    } catch {
      // isError renders the message below
    }
  }

  return (
    <main style={{ maxWidth: 360, margin: "4rem auto" }}>
      <h1>Sign in</h1>
      <form onSubmit={onSubmit}>
        <p>
          <input
            type="email"
            placeholder="Email"
            value={email}
            required
            onChange={(e) => setEmail(e.target.value)}
          />
        </p>
        <p>
          <input
            type="password"
            placeholder="Password"
            value={password}
            required
            onChange={(e) => setPassword(e.target.value)}
          />
        </p>
        <button disabled={isLoading}>{isLoading ? "Signing in..." : "Sign in"}</button>
        {isError && <p role="alert">Wrong email or password, or too many attempts.</p>}
      </form>
      <p>New company? <Link to="/register">Create a workspace</Link></p>
    </main>
  );
}
