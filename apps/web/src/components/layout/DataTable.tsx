import type { ReactNode } from "react";

/** One density for Library, Reports and Overview (UI spec 8, 13.1): header on sunk, 44px rows, hairlines, no zebra. */
export function DataTable({ columns, children, label }: { columns: string[]; children: ReactNode; label: string }) {
  return (
    <div className="panel overflow-x-auto">
      <table className="w-full border-collapse text-left" aria-label={label}>
        <thead><tr className="h-10 bg-sunk">{columns.map((c) => <th key={c} scope="col" className="t-caption px-4 font-medium">{c}</th>)}</tr></thead>
        <tbody className="[&>tr]:h-11 [&>tr]:border-t [&>tr]:border-line">{children}</tbody>
      </table>
    </div>
  );
}
