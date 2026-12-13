import clsx from "clsx";
import { forwardRef, type ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost" | "destructive";
interface Props extends ButtonHTMLAttributes<HTMLButtonElement> { variant?: Variant; compact?: boolean }

const styles: Record<Variant, string> = {
  primary: "bg-blue-600 text-white hover:bg-blue-700 border border-transparent",
  secondary: "bg-surface text-text border border-control hover:bg-sunk",
  ghost: "bg-transparent text-text-2 border border-transparent hover:bg-sunk",
  destructive: "bg-red-50 text-red-700 border border-line hover:bg-surface",
};

export const Button = forwardRef<HTMLButtonElement, Props>(function Button({ variant = "secondary", compact, className, type = "button", ...rest }, ref) {
  return (
    <button
      ref={ref}
      type={type}
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-sm px-4 font-semibold transition-colors duration-fast disabled:cursor-not-allowed disabled:opacity-50",
        compact ? "h-8 text-[13px]" : "h-9",
        styles[variant],
        className,
      )}
      {...rest}
    />
  );
});
