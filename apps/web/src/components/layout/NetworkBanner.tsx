import { useEffect, useState } from "react";

/** "Connection lost. VERIX will keep retrying." (UI spec 10). */
export function NetworkBanner() {
  const [offline, setOffline] = useState(typeof navigator !== "undefined" && !navigator.onLine);
  useEffect(() => {
    const on = () => setOffline(false), off = () => setOffline(true);
    window.addEventListener("online", on); window.addEventListener("offline", off);
    return () => { window.removeEventListener("online", on); window.removeEventListener("offline", off); };
  }, []);
  if (!offline) return null;
  return <div role="alert" className="bg-amber-50 px-4 py-1.5 text-center text-[13px] text-amber-700">Connection lost. VERIX will keep retrying.</div>;
}
