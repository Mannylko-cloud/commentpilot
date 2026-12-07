import { ChevronLeftIcon, HelpIcon, MenuIcon } from "./icons";
import { LogoutButton } from "./LogoutButton";

export function TopBar({
  handle,
  connected,
  user,
}: {
  handle: string;
  connected: boolean;
  user?: { email: string; role: string };
}) {
  return (
    <header className="sticky top-0 z-20 border-b border-line-soft bg-base/80 backdrop-blur-md">
      <div className="flex items-center gap-3 px-4 py-3 sm:px-6">
        <button
          type="button"
          aria-label="Back"
          className="grid h-9 w-9 place-items-center rounded-lg border border-line-soft text-muted transition hover:border-line hover:text-white"
        >
          <ChevronLeftIcon className="h-4 w-4" />
        </button>

        <div className="flex min-w-0 items-center gap-3">
          <div className="relative">
            <div className="grid h-9 w-9 place-items-center rounded-full bg-gradient-to-tr from-fuchsia-500 via-rose-500 to-amber-400 p-[2px]">
              <span className="grid h-full w-full place-items-center rounded-full bg-surface text-[11px] font-bold">
                DM
              </span>
            </div>
            <span
              className={`absolute -right-0.5 -bottom-0.5 h-3 w-3 rounded-full border-2 border-base ${
                connected ? "bg-ok" : "bg-warn"
              }`}
            />
          </div>
          <div className="min-w-0 leading-tight">
            <p className="truncate text-sm font-medium">{handle}</p>
            <p className="text-[11px] text-muted">
              {connected ? "Connected" : "Not connected — setup mode"}
            </p>
          </div>
        </div>

        <div className="ml-auto flex items-center gap-2">
          {user && (
            <div className="hidden text-right leading-tight md:block">
              <p className="max-w-[190px] truncate text-xs font-medium">
                {user.email}
              </p>
              <p className="text-[10px] uppercase tracking-wider text-muted">
                {user.role}
              </p>
            </div>
          )}
          <button
            type="button"
            className="hidden items-center gap-2 rounded-lg border border-line-soft px-3 py-2 text-xs font-medium text-muted transition hover:border-line hover:text-white sm:flex"
          >
            <HelpIcon className="h-4 w-4" /> Help
          </button>
          <LogoutButton />
          <button
            type="button"
            aria-label="Menu"
            className="grid h-9 w-9 place-items-center rounded-lg border border-line-soft text-muted transition hover:border-line hover:text-white"
          >
            <MenuIcon className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
