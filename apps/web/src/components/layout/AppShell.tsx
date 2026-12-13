import clsx from "clsx";
import { useQuery } from "@tanstack/react-query";
import { FileStack, FolderOpen, Home, ListChecks, MoreHorizontal, Upload } from "lucide-react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { api } from "@/lib/api";
import { IS_MOCK } from "@/lib/mode";
import { Button } from "../primitives/Button";
import { SampleBadge } from "../domain/SampleBadge";
import { NetworkBanner } from "./NetworkBanner";

const NAV = [
  { to: "/", label: "Overview", icon: Home, end: true },
  { to: "/upload", label: "Upload", icon: Upload },
  { to: "/documents", label: "Documents", icon: FolderOpen },
  { to: "/review", label: "Review", icon: ListChecks, badge: true },
  { to: "/reports", label: "Reports", icon: FileStack },
];

/** Logo: lowercase "verix" with a notched square outline echoing the evidence rectangle. */
function Wordmark() {
  return (
    <div className="flex items-center gap-2 px-5 py-5">
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M2 4a2 2 0 0 1 2-2h8v2H4v12h12V8h2v8a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V4Z" fill="currentColor" />
        <path d="M7 10.5 9.5 13 17 4.5" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span className="font-display text-[22px] font-medium lowercase leading-none">verix</span>
    </div>
  );
}

export function AppShell() {
  const nav = useNavigate();
  const { pathname } = useLocation();
  const review = useQuery({ queryKey: ["review"], queryFn: api.review });
  const pending = review.data?.length ?? 0;
  const onUpload = pathname === "/upload";
  return (
    <div className="flex min-h-screen">
      <aside aria-label="Primary" className="fixed inset-y-0 left-0 z-30 hidden w-16 flex-col bg-ink-900 text-white/90 md:flex lg:w-[232px]">
        <div className="hidden lg:block"><Wordmark /></div>
        <div className="flex justify-center py-5 lg:hidden"><span className="font-display text-xl">v</span></div>
        <nav className="flex flex-1 flex-col gap-1 px-2 lg:px-3" aria-label="Main">
          {NAV.map(({ to, label, icon: Icon, end, badge }) => (
            <NavLink key={to} to={to} end={end} aria-label={label}
              className={({ isActive }) => clsx("relative flex h-10 items-center gap-3 rounded-sm px-3 text-white/80 transition-colors duration-fast hover:bg-white/5",
                isActive && "bg-white/10 text-white before:absolute before:inset-y-1 before:left-0 before:w-0.5 before:bg-blue-600")}>
              <Icon size={20} strokeWidth={1.5} aria-hidden="true" className="shrink-0 opacity-70" />
              <span className="hidden lg:inline">{label}</span>
              {badge && pending > 0 && <span className="num ml-auto hidden rounded-pill bg-white/15 px-2 text-[12px] lg:inline" aria-label={`${pending} pending`}>{pending}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-white/10 bg-ink-950 p-4 text-[12px] text-white/60 lg:block"><span className="hidden lg:inline">Local reviewer</span></div>
      </aside>
      <div className="flex min-h-screen min-w-0 flex-1 flex-col md:pl-16 lg:pl-[232px]">
        <NetworkBanner />
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-line bg-canvas px-4 md:px-8">
          <Crumbs />
          <div className="ml-auto flex items-center gap-3">
            {IS_MOCK && <SampleBadge />}
            {!onUpload && <Button variant="primary" compact className="whitespace-nowrap" onClick={() => nav("/upload")}>Upload documents</Button>}
          </div>
        </header>
        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 pb-24 pt-8 md:px-8 md:pb-12">
          <Outlet />
        </main>
      </div>
      <nav aria-label="Mobile" className="fixed inset-x-0 bottom-0 z-30 flex h-14 border-t border-line bg-surface md:hidden">
        {[...NAV.slice(0, 4), { to: "/reports", label: "More", icon: MoreHorizontal }].map(({ to, label, icon: Icon }) => (
          <NavLink key={label} to={to} end={to === "/"} className={({ isActive }) => clsx("flex min-h-[44px] flex-1 flex-col items-center justify-center gap-0.5 text-[11px]", isActive ? "text-blue-600" : "text-text-3")}>
            <Icon size={20} strokeWidth={1.5} aria-hidden="true" />{label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}

function Crumbs() {
  const { pathname } = useLocation();
  const seg = pathname.split("/").filter(Boolean);
  return <div className="hidden text-[13px] text-text-3 sm:block" aria-label="Breadcrumb">{seg.length ? seg.map((s) => s.replace(/^doc_.*/, "document")).join(" / ") : "Overview"}</div>;
}
