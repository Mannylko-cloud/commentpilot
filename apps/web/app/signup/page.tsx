"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AuthLayout } from "@/components/AuthLayout";

export default function SignupPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError(null);

    try {
      const response = await fetch("/api/auth/signup", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ name, email, password }),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) {
        const detail = data?.detail;
        throw new Error(
          typeof detail === "string"
            ? detail
            : "Signup nahi ho paya. Email aur password check karo.",
        );
      }
      router.replace("/");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Signup nahi ho paya.");
      setPending(false);
    }
  }

  return (
    <AuthLayout
      title="Apna account banao"
      subtitle="Har account ka data alag rehta hai — apne automations, apni settings."
      footer={
        <>
          Account pehle se hai?{" "}
          <Link href="/login" className="font-medium text-accent hover:underline">
            Login karo
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-3.5">
        <label className="block">
          <span className="mb-1.5 block text-xs font-medium text-muted">
            Naam (optional)
          </span>
          <input
            type="text"
            autoComplete="name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Manny"
            className="w-full rounded-lg border border-line bg-base/70 px-3 py-2.5 text-sm text-white outline-none transition placeholder:text-muted/60 focus:border-accent/60"
          />
        </label>

        <label className="block">
          <span className="mb-1.5 block text-xs font-medium text-muted">Email</span>
          <input
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@example.com"
            className="w-full rounded-lg border border-line bg-base/70 px-3 py-2.5 text-sm text-white outline-none transition placeholder:text-muted/60 focus:border-accent/60"
          />
        </label>

        <label className="block">
          <span className="mb-1.5 block text-xs font-medium text-muted">Password</span>
          <input
            type="password"
            required
            minLength={10}
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="••••••••••"
            className="w-full rounded-lg border border-line bg-base/70 px-3 py-2.5 text-sm text-white outline-none transition placeholder:text-muted/60 focus:border-accent/60"
          />
          <span className="mt-1.5 block text-[11px] text-muted">
            Kam se kam 10 characters.
          </span>
        </label>

        {error && (
          <p
            role="alert"
            className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-[12px] text-rose-300"
          >
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={pending}
          className="w-full rounded-lg bg-accent px-4 py-2.5 text-sm font-semibold text-black transition hover:bg-accent/90 disabled:opacity-60"
        >
          {pending ? "Account ban raha hai…" : "Sign up"}
        </button>
      </form>
    </AuthLayout>
  );
}
