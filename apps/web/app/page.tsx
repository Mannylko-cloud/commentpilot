import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ActivityList } from "@/components/ActivityList";
import { AutomationCard } from "@/components/AutomationCard";
import { ConnectInstagram } from "@/components/ConnectInstagram";
import { MobileNav } from "@/components/MobileNav";
import { Sidebar } from "@/components/Sidebar";
import { StatCard } from "@/components/StatCard";
import { TopBar } from "@/components/TopBar";
import { SparkIcon } from "@/components/icons";
import { api } from "@/lib/api";

export const dynamic = "force-dynamic";

const HANDLE = "@deejaymannyofficial";

export default async function OverviewPage() {
  const cookieHeader = (await cookies())
    .getAll()
    .map((cookie) => `${cookie.name}=${cookie.value}`)
    .join("; ");

  // Every dashboard endpoint is per-user; no session means the login screen.
  const session = await api.me(cookieHeader);
  if (!session) redirect("/login");

  const [status, overview, automations] = await Promise.all([
    api.status(cookieHeader),
    api.overview(cookieHeader),
    api.automations(cookieHeader),
  ]);

  const connected = status?.instagram.account_connected ?? false;
  const stats = overview?.stats;

  return (
    <div className="flex min-h-screen">
      <Sidebar />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar handle={HANDLE} connected={connected} user={session.user} />

        <main className="mx-auto w-full max-w-[1180px] flex-1 px-4 pb-24 pt-5 sm:px-6 lg:pb-10">
          {!overview || !automations ? (
            <div className="rounded-2xl border border-rose-500/30 bg-rose-500/5 p-6">
              <h2 className="text-sm font-semibold text-rose-300">
                API se connection nahi ho paya
              </h2>
              <p className="mt-1.5 text-xs leading-relaxed text-muted">
                Backend <code className="text-rose-300">http://127.0.0.1:8000</code>{" "}
                par chal raha hona chahiye. Server start karke page refresh karo.
              </p>
            </div>
          ) : (
            <div className="space-y-7">
              {!connected && (
                <div className="flex flex-col gap-3 rounded-2xl border border-warn/25 bg-warn/[0.06] p-4 sm:flex-row sm:items-center">
                  <div className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-warn/10 text-warn">
                    <SparkIcon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-warn/95">
                      Instagram abhi connected nahi hai
                    </p>
                    <p className="mt-0.5 text-xs leading-relaxed text-muted">
                      Meta app aur permissions ready hain. Ab apna Instagram
                      professional account jodo — token Meta dashboard se aata
                      hai, aur encrypted form me save hota hai.
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-1.5">
                    {status?.instagram.permissions.map((permission) => (
                      <span
                        key={permission.scope}
                        className="rounded-full border border-line bg-base/50 px-2 py-1 text-[10px] text-muted"
                        title={permission.scope}
                      >
                        {permission.scope.replace("instagram_business_", "")} ·{" "}
                        {permission.state}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {!connected && (
                <section className="rounded-2xl border border-line-soft bg-surface/60 p-4">
                  <h2 className="text-sm font-semibold">Instagram connect karo</h2>
                  <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">
                    Meta dashboard ke "Generate access tokens" section se token
                    copy karo. App use token se account check karta hai — token
                    tabhi save hota hai jab Meta account confirm kare.
                  </p>
                  <div className="mt-3">
                    <ConnectInstagram
                      connected={false}
                      username={null}
                      tokenPresent={status?.instagram.token_present ?? false}
                    />
                  </div>
                </section>
              )}

              {connected && (
                <ConnectInstagram
                  connected
                  username={status?.instagram.connected_username ?? null}
                  tokenPresent={status?.instagram.token_present ?? false}
                />
              )}

              <section>
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-accent">
                      Automation types
                    </p>
                    <h1 className="mt-1.5 text-2xl font-semibold tracking-tight sm:text-[28px]">
                      What do you want to set up?
                    </h1>
                    <p className="mt-1.5 max-w-xl text-sm leading-relaxed text-muted">
                      Har automation ko ON/OFF karo aur chuno ki reply pehle
                      approval pe aaye ya seedha automatic jaaye.
                    </p>
                  </div>
                  <div className="flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1.5">
                    <span className="h-1.5 w-1.5 rounded-full bg-accent" />
                    <span className="text-xs font-medium tabular-nums">
                      {automations.enabled_count} / {automations.total_count}{" "}
                      active
                    </span>
                  </div>
                </div>

                <div className="mt-5 grid gap-3.5 sm:grid-cols-2 xl:grid-cols-3">
                  {automations.items.map((item) => (
                    <AutomationCard key={item.type} item={item} />
                  ))}
                </div>
              </section>

              <section>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <StatCard
                    label="Comments"
                    value={stats?.total_comments ?? 0}
                    hint="Webhook se aaye"
                  />
                  <StatCard
                    label="Auto replies"
                    value={stats?.auto_replies ?? 0}
                    hint="Public + private"
                  />
                  <StatCard
                    label="DMs"
                    value={stats?.total_dms ?? 0}
                    hint="Bheje gaye messages"
                  />
                  <StatCard
                    label="Booking enquiries"
                    value={stats?.bookings ?? 0}
                    hint="AI assistant se"
                  />
                </div>
              </section>

              <section
                id="activity"
                className="grid gap-4 lg:grid-cols-[1.6fr_1fr]"
              >
                <div>
                  <div className="mb-2.5 flex items-center justify-between">
                    <h2 className="text-sm font-semibold">AI activity</h2>
                    <span className="text-[11px] text-muted">
                      latest 5 events
                    </span>
                  </div>
                  <ActivityList items={overview.recent_activity} />
                </div>

                <div id="settings">
                  <div className="mb-2.5 flex items-center justify-between">
                    <h2 className="text-sm font-semibold">API & permissions</h2>
                    <span className="text-[11px] text-muted">live</span>
                  </div>
                  <div className="rounded-xl border border-line-soft bg-surface/60 p-4">
                    <dl className="space-y-3 text-xs">
                      <div className="flex items-center justify-between gap-3">
                        <dt className="text-muted">Meta app</dt>
                        <dd
                          className={
                            status?.instagram.meta_app_configured
                              ? "text-ok"
                              : "text-warn"
                          }
                        >
                          {status?.instagram.meta_app_configured
                            ? "Configured"
                            : "Not configured"}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between gap-3">
                        <dt className="text-muted">Webhook</dt>
                        <dd
                          className={
                            status?.instagram.webhook_configured
                              ? "text-ok"
                              : "text-warn"
                          }
                        >
                          {status?.instagram.webhook_configured
                            ? "Configured"
                            : "Not configured"}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between gap-3">
                        <dt className="text-muted">AI provider</dt>
                        <dd className="text-white">
                          {status?.ai.provider} ·{" "}
                          {status?.ai.configured ? "ready" : "needs key"}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between gap-3">
                        <dt className="text-muted">Daily send cap</dt>
                        <dd className="text-white tabular-nums">
                          {status?.limits.daily_send_cap ?? "—"}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between gap-3">
                        <dt className="text-muted">Awaiting approval</dt>
                        <dd className="text-white tabular-nums">
                          {stats?.awaiting_approval ?? 0}
                        </dd>
                      </div>
                    </dl>
                    <p className="mt-3 border-t border-line-soft pt-3 text-[11px] leading-relaxed text-muted">
                      Private reply limits, 24-hour messaging window aur daily
                      send cap har send se pehle check honge.
                    </p>
                  </div>
                </div>
              </section>

              <p className="pb-2 text-center text-[11px] text-muted">
                Meta official API · private reply limits enforced · no bulk or
                cold DMs
              </p>
            </div>
          )}
        </main>

        <MobileNav />
      </div>
    </div>
  );
}
