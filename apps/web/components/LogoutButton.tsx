"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export function LogoutButton() {
  const router = useRouter();
  const [pending, setPending] = useState(false);

  async function handleLogout() {
    setPending(true);
    try {
      await fetch("/api/auth/logout", { method: "POST" });
    } catch {
      // Even if the API is unreachable, leave the dashboard.
    } finally {
      router.replace("/login");
      router.refresh();
    }
  }

  return (
    <button
      type="button"
      onClick={handleLogout}
      disabled={pending}
      className="rounded-lg border border-line-soft px-3 py-2 text-xs font-medium text-muted transition hover:border-line hover:text-white disabled:opacity-50"
    >
      {pending ? "…" : "Logout"}
    </button>
  );
}
