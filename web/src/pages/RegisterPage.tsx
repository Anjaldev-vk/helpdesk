import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useLoginMutation, useRegisterMutation } from "../api";
import { loggedIn } from "../features/auth/authSlice";
import { useAppDispatch } from "../hooks";

export default function RegisterPage() {
  const [form, setForm] = useState({ email: "", password: "", company_name: "" });
  const [register, { isLoading, error }] = useRegisterMutation();
  const [login] = useLoginMutation();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [key]: e.target.value });

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      await register(form).unwrap();
      const tokens = await login({ email: form.email, password: form.password }).unwrap();
      dispatch(loggedIn(tokens));
      navigate("/tickets");
    } catch {
      // the error object below shows what the API said
    }
  }

  return (
    <main style={{ maxWidth: 360, margin: "4rem auto" }}>
      <h1>Create your workspace</h1>
      <form onSubmit={onSubmit}>
        <p><input placeholder="Company name" value={form.company_name} required onChange={set("company_name")} /></p>
        <p><input type="email" placeholder="Email" value={form.email} required onChange={set("email")} /></p>
        <p><input type="password" placeholder="Password" value={form.password} required onChange={set("password")} /></p>
        <button disabled={isLoading}>Create</button>
        {error && "data" in error && <pre role="alert">{JSON.stringify(error.data, null, 2)}</pre>}
      </form>
      <p>Already have an account? <Link to="/login">Sign in</Link></p>
    </main>
  );
}
