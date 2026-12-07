import type { OverviewResponse } from "@/lib/api";

const statusColor: Record<string, string> = {
  sent: "bg-ok",
  awaiting_approval: "bg-warn",
  skipped: "bg-muted",
  failed: "bg-rose-500",
};

export function ActivityList({
  items,
}: {
  items: OverviewResponse["recent_activity"];
}) {
  if (items.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-line bg-surface/40 px-5 py-10 text-center">
        <p className="text-sm font-medium">Abhi koi activity nahi hai</p>
        <p className="mx-auto mt-1.5 max-w-sm text-xs leading-relaxed text-muted">
          Instagram connect hone ke baad har comment, reply aur DM yahan
          real-time dikhega. Ye list sirf asli events se bharti hai — koi demo
          data nahi.
        </p>
      </div>
    );
  }

  return (
    <ul className="divide-y divide-line-soft rounded-xl border border-line-soft bg-surface/60">
      {items.map((item) => (
        <li key={item.id} className="flex items-start gap-3 px-4 py-3">
          <span
            className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
              statusColor[item.status] ?? "bg-muted"
            }`}
          />
          <div className="min-w-0">
            <p className="text-xs font-medium">
              {item.action_type.replaceAll("_", " ")}
              <span className="ml-2 text-muted">{item.status}</span>
            </p>
            <p className="mt-0.5 truncate text-xs text-muted">
              {item.text ?? item.reason ?? "—"}
            </p>
          </div>
          <time className="ml-auto shrink-0 text-[10px] text-muted">
            {new Date(item.created_at).toLocaleString("en-IN", {
              day: "2-digit",
              month: "short",
              hour: "2-digit",
              minute: "2-digit",
            })}
          </time>
        </li>
      ))}
    </ul>
  );
}
