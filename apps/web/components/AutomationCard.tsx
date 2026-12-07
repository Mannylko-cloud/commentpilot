"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import type { AutomationItem } from "@/lib/api";
import { AutomationIcon } from "./icons";
import { ToggleSwitch } from "./ToggleSwitch";

type Mode = "approval" | "automatic";

export function AutomationCard({ item }: { item: AutomationItem }) {
  const router = useRouter();
  const [enabled, setEnabled] = useState(item.enabled);
  const [mode, setMode] = useState<Mode>(item.mode);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function update(patch: { enabled?: boolean; mode?: Mode }) {
    setPending(true);
    setError(null);
    try {
      const response = await fetch(`/api/automations/${item.type}`, {
        method: "PATCH",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(patch),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok || !data) {
        throw new Error(data?.detail?.toString?.() ?? "Update failed");
      }
      setEnabled(Boolean(data.enabled));
      setMode(data.mode === "automatic" ? "automatic" : "approval");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
      setEnabled(item.enabled);
      setMode(item.mode);
    } finally {
      setPending(false);
    }
  }

  function handleToggle(next: boolean) {
    setEnabled(next); // optimistic; reverted on failure
    void update({ enabled: next });
  }

  function handleMode(next: Mode) {
    if (next === mode) return;
    setMode(next);
    void update({ mode: next });
  }

  return (
    <div
      className={`group relative flex flex-col rounded-2xl border bg-surface/80 p-4 transition duration-200 hover:bg-surface-2/70 ${
        enabled
          ? "border-accent/30 shadow-[0_0_32px_-18px] shadow-accent/70"
          : "border-line-soft hover:border-line"
      }`}
    >
      <div className="flex items-start gap-3">
        <div
          className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl border transition ${
            enabled
              ? "border-accent/40 bg-accent-dim text-accent"
              : "border-line bg-surface-2 text-muted"
          }`}
        >
          <AutomationIcon name={item.icon} />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h3 className="truncate text-sm font-semibold">{item.label}</h3>
          </div>
          <span className="mt-1 inline-block rounded-full border border-line bg-surface-2/80 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-muted">
            {item.tag}
          </span>
        </div>

        <ToggleSwitch
          checked={enabled}
          disabled={pending}
          label={`Toggle ${item.label}`}
          onChange={handleToggle}
        />
      </div>

      <p className="mt-3 text-[13px] leading-relaxed text-muted">
        {item.description}
      </p>

      <div className="mt-4 flex items-center justify-between gap-2 border-t border-line-soft pt-3">
        <div className="inline-flex rounded-lg border border-line bg-base/60 p-0.5">
          {(["approval", "automatic"] as Mode[]).map((option) => (
            <button
              key={option}
              type="button"
              disabled={pending}
              onClick={() => handleMode(option)}
              aria-pressed={mode === option}
              className={`rounded-md px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider transition disabled:opacity-50 ${
                mode === option
                  ? "bg-surface-2 text-white shadow-sm"
                  : "text-muted hover:text-white"
              }`}
            >
              {option === "approval" ? "Approval" : "Auto"}
            </button>
          ))}
        </div>

        <span
          className={`flex items-center gap-1.5 text-[11px] font-medium ${
            enabled ? "text-accent" : "text-muted"
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              enabled ? "bg-accent" : "bg-muted/60"
            }`}
          />
          {pending ? "Saving…" : enabled ? "Active" : "Off"}
        </span>
      </div>

      {error && (
        <p className="mt-2 text-[11px] text-rose-400" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
