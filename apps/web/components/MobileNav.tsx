import Link from "next/link";
import { ChartIcon, GridIcon, HomeIcon, SendIcon, ShareIcon } from "./icons";

const tabs = [
  { label: "Home", href: "/", icon: HomeIcon, active: true },
  { label: "AutoDM", href: "/#automation", icon: SendIcon, active: false },
  { label: "Apps", href: "/#apps", icon: GridIcon, active: false },
  { label: "Social", href: "/#social", icon: ShareIcon, active: false },
  { label: "Analytics", href: "/#analytics", icon: ChartIcon, active: false },
];

export function MobileNav() {
  return (
    <nav className="fixed inset-x-0 bottom-0 z-30 border-t border-line-soft bg-base/95 backdrop-blur-md lg:hidden">
      <ul className="mx-auto flex max-w-md items-stretch justify-between px-3 py-1.5">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          return (
            <li key={tab.label} className="flex-1">
              <Link
                href={tab.href}
                className={`flex flex-col items-center gap-1 rounded-lg px-1 py-1.5 text-[10px] font-medium ${
                  tab.active ? "text-accent" : "text-muted"
                }`}
              >
                <Icon className="h-[18px] w-[18px]" />
                {tab.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
