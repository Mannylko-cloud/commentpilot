import Image from "next/image";
import Link from "next/link";
import {
  ChartIcon,
  CalendarIcon,
  GridIcon,
  HomeIcon,
  SendIcon,
  ShareIcon,
} from "./icons";

const nav = [
  { label: "Overview", href: "/", icon: HomeIcon, active: true },
  { label: "Activity", href: "/#activity", icon: SendIcon, active: false },
  { label: "Bookings", href: "/#bookings", icon: CalendarIcon, active: false },
  { label: "Analytics", href: "/#analytics", icon: ChartIcon, active: false },
  { label: "Settings", href: "/#settings", icon: GridIcon, active: false },
];

export function Sidebar() {
  return (
    <aside className="sticky top-0 hidden h-screen w-[248px] shrink-0 flex-col border-r border-line-soft bg-surface/60 px-4 py-6 lg:flex">
      <div className="flex items-center gap-3 px-2">
        <Image
          src="/logo.jpg"
          alt="CommentPilot logo"
          width={40}
          height={40}
          priority
          className="h-10 w-10 rounded-xl object-cover shadow-[0_0_24px_-6px] shadow-accent/60"
        />
        <div className="leading-tight">
          <p className="text-sm font-semibold tracking-wide">CommentPilot</p>
          <p className="text-[11px] text-muted">Instagram automation</p>
        </div>
      </div>

      <nav className="mt-8 space-y-1">
        {nav.map((item) => {
          const Icon = item.icon;
          return (
            <Link
              key={item.label}
              href={item.href}
              aria-current={item.active ? "page" : undefined}
              className={`group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition ${
                item.active
                  ? "bg-surface-2 text-white shadow-inner shadow-white/5"
                  : "text-muted hover:bg-surface-2/60 hover:text-white"
              }`}
            >
              <Icon className={`h-[18px] w-[18px] ${item.active ? "text-accent" : ""}`} />
              {item.label}
              {!item.active && (
                <span className="ml-auto rounded-full border border-line px-1.5 py-0.5 text-[9px] uppercase tracking-wider text-muted">
                  soon
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto rounded-xl border border-line-soft bg-surface-2/60 p-3.5">
        <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-wider text-muted">
          <ShareIcon className="h-3.5 w-3.5" /> Build progress
        </div>
        <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-line">
          <div className="h-full w-[38%] rounded-full bg-accent" />
        </div>
        <p className="mt-2 text-xs text-muted">Stage 3 of 8 · Auth & accounts</p>
      </div>
    </aside>
  );
}
