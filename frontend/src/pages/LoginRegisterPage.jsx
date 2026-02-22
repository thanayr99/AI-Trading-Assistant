import { useState } from "react";
import { useNavigate } from "react-router-dom";

import api from "../services/api";
import { setToken } from "../services/auth";

export default function LoginRegisterPage() {
  const navigate = useNavigate();
  const [isRegister, setIsRegister] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");

  const update = (e) => setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      if (isRegister) {
        await api.post("/auth/register", form);
      }
      const { data } = await api.post("/auth/login", { email: form.email, password: form.password });
      setToken(data.access_token);
      navigate("/");
    } catch (err) {
      setError(err?.response?.data?.detail || "Authentication failed");
    }
  };

  const connectUpstox = () => {
    api.get("/upstox/login-url").then((res) => {
      window.location.href = res.data.url;
    }).catch(() => {
      setError("Login first, then connect Upstox.");
    });
  };

  return (
    <section className="mx-auto mt-10 max-w-lg glass">
      <h1 className="mb-2 text-2xl font-bold">{isRegister ? "Register" : "Login"}</h1>
      <p className="mb-4 text-sm text-slate-500">This platform provides AI-based predictions for educational purposes only.</p>
      {error && <p className="mb-4 rounded bg-red-100 p-2 text-sm text-red-700">{error}</p>}

      <form onSubmit={submit} className="space-y-3">
        {isRegister && (
          <input className="w-full rounded border p-2" name="name" placeholder="Name" value={form.name} onChange={update} required />
        )}
        <input className="w-full rounded border p-2" name="email" placeholder="Email" value={form.email} onChange={update} required />
        <input className="w-full rounded border p-2" name="password" type="password" placeholder="Password" value={form.password} onChange={update} required />
        <button className="w-full rounded bg-blue-600 px-4 py-2 text-white" type="submit">{isRegister ? "Create account" : "Login"}</button>
      </form>

      <button className="mt-3 w-full rounded border px-4 py-2" onClick={connectUpstox}>Connect Upstox</button>
      <button className="mt-3 text-sm text-teal-700" onClick={() => setIsRegister((v) => !v)}>
        {isRegister ? "Already have an account? Login" : "Need an account? Register"}
      </button>
    </section>
  );
}
