import Image from "next/image";
import type { ReactNode } from "react";

export function AuthLayout({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}) {
  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-12">
      <div className="w-full max-w-sm">
        <div className="flex items-center justify-center gap-3">
          <Image
            src="/logo.jpg"
            alt="CommentPilot logo"
            width={44}
            height={44}
            priority
            className="h-11 w-11 rounded-xl object-cover shadow-[0_0_28px_-6px] shadow-accent/60"
          />
          <div className="leading-tight">
            <p className="text-sm font-semibold tracking-wide">CommentPilot</p>
            <p className="text-[11px] text-muted">Instagram automation</p>
          </div>
        </div>

        <div className="mt-8 rounded-2xl border border-line-soft bg-surface/80 p-6 shadow-[0_30px_80px_-40px] shadow-black">
          <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
          <p className="mt-1.5 text-[13px] leading-relaxed text-muted">{subtitle}</p>

          <div className="mt-5">{children}</div>

          <div className="mt-5 border-t border-line-soft pt-4 text-center text-xs text-muted">
            {footer}
          </div>
        </div>

        <p className="mt-4 text-center text-[11px] text-muted">
          Meta official API · no bulk or cold DMs
        </p>
      </div>
    </main>
  );
}
