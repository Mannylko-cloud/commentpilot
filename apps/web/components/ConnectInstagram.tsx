"use client";

import { useState } from "react";

/**
 * Connect form. The deployment token (META_ACCESS_TOKEN) is used when present;
 * the field is only for pasting a fresh token from the Meta dashboard.
 */
export function ConnectInstagram({
  connected,
  username,
  tokenPresent,
}: {
  connected: boolean;
  username: string | null;
  tokenPresent: boolean;
}) {
  const [token, setToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  async function connect() {
    setBusy(true);
    setError(null);
    try {
      const response = await fetch("/api/instagram/connect", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(token.trim() ? { access_token: token.trim() } : {}),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        setError(payload.detail ?? "Connect nahi ho paya.");
        return;
      }
      setDone(payload.account?.username ?? "account");
      setToken("");
      window.location.reload();
    } catch {
      setError("Server se connection nahi bana. Dobara try karo.");
    } finally {
      setBusy(false);
    }
  }

  async function disconnect() {
    setBusy(true);
    setError(null);
    try {
      await fetch("/api/instagram/disconnect", { method: "POST" });
      window.location.reload();
    } catch {
      setError("Disconnect nahi ho paya. Dobara try karo.");
    } finally {
      setBusy(false);
    }
  }

  if (connected) {
    return (
      <div className="flex flex-col gap-2 rounded-xl border border-line-soft bg-base/40 p-3 sm:flex-row sm:items-center">
        <p className="text-xs text-muted">
          Connected as{" "}
          <span className="font-medium text-white">@{username}</span>
        </p>
        <button
          type="button"
          onClick={disconnect}
          disabled={busy}
          className="rounded-lg border border-line px-3 py-1.5 text-xs font-medium text-muted transition hover:border-rose-400/60 hover:text-rose-300 disabled:opacity-50 sm:ml-auto"
        >
          {busy ? "Removing…" : "Disconnect"}
        </button>
      </div>
    );
  }

  return (
    <div className="w-full space-y-2">
      <label className="block text-[11px] font-medium text-muted">
        Meta access token (optional)
      </label>
      <div className="flex flex-col gap-2 sm:flex-row">
        <input
          type="password"
          value={token}
          onChange={(event) => setToken(event.target.value)}
          placeholder={
            tokenPresent
              ? "Server token already set — leave empty"
              : "Paste the token from the Meta dashboard"
          }
          className="min-w-0 flex-1 rounded-lg border border-line bg-base/60 px-3 py-2 text-xs text-white outline-none placeholder:text-muted/70 focus:border-accent/60"
        />
        <button
          type="button"
          onClick={connect}
          disabled={busy}
          className="rounded-lg bg-accent px-4 py-2 text-xs font-semibold text-base transition hover:brightness-110 disabled:opacity-50"
        >
          {busy ? "Checking…" : "Connect Instagram"}
        </button>
      </div>
      {error && <p className="text-[11px] leading-relaxed text-rose-300">{error}</p>}
      {done && (
        <p className="text-[11px] leading-relaxed text-ok">
          @{done} connected. Page reload ho raha hai…
        </p>
      )}
      <p className="text-[11px] leading-relaxed text-muted/80">
        Token Render me <code>META_ACCESS_TOKEN</code> ke roop me rakho to field
        khaali chhod dena. Token encrypted form me save hota hai.
      </p>
    </div>
  );
}
