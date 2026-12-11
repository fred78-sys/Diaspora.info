"use client";
import { FormEvent, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export default function AdminLogin() {
  const [email,setEmail] = useState("");
  const [password,setPassword] = useState("");
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault(); setError(""); setBusy(true);
    try {
      const res = await fetch(`${API}/auth/login`, {
        method:"POST", credentials:"include", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({email,password})
      });
      const data = await res.json();
      if(!res.ok) throw new Error(data.detail || "Sign in failed");
      window.location.href="/admin";
    } catch(err) { setError(err instanceof Error ? err.message : "Unable to sign in"); }
    finally { setBusy(false); }
  }
  return <main className="min-h-screen grid place-items-center p-5">
    <form onSubmit={submit} className="w-full max-w-md bg-white border border-black/10 p-8 shadow-sm">
      <p className="text-xs font-black tracking-widest text-red-600">DIASPORA TALK / NEWSROOM</p>
      <h1 className="mt-3 text-3xl font-black">Editor sign in</h1>
      <p className="mt-2 text-sm text-neutral-600">Authorized newsroom accounts only.</p>
      <label className="mt-7 block text-sm font-bold">Email</label>
      <input className="mt-2 w-full border p-3" type="email" autoComplete="username" required value={email} onChange={e=>setEmail(e.target.value)}/>
      <label className="mt-4 block text-sm font-bold">Password</label>
      <input className="mt-2 w-full border p-3" type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/>
      {error && <p role="alert" className="mt-4 text-sm text-red-700">{error}</p>}
      <button disabled={busy} className="mt-6 w-full bg-black p-3 font-bold text-white disabled:opacity-50">{busy ? "Signing in…" : "Sign in securely"}</button>
    </form>
  </main>;
}
