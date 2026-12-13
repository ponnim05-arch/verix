import clsx from "clsx";
import type { InputHTMLAttributes, SelectHTMLAttributes } from "react";

export function Input({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={clsx("h-9 rounded-sm border border-control bg-surface px-3 text-text placeholder:text-text-3", className)}
      {...rest}
    />
  );
}

/** Native select, styled: keyboard and screen-reader behaviour comes for free (see DECISIONS D9). */
export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={clsx("h-9 rounded-sm border border-control bg-surface px-3 text-text", className)} {...rest}>
      {children}
    </select>
  );
}
