import * as TG from "@radix-ui/react-toggle-group";
import clsx from "clsx";

interface Props<T extends string> { value: T; onChange: (v: T) => void; options: { value: T; label: string }[]; label: string }

export function Segmented<T extends string>({ value, onChange, options, label }: Props<T>) {
  return (
    <TG.Root type="single" value={value} aria-label={label} onValueChange={(v) => v && onChange(v as T)}
      className="inline-flex rounded-sm border border-line bg-sunk p-0.5">
      {options.map((o) => (
        <TG.Item key={o.value} value={o.value}
          className={clsx("h-8 rounded-sm px-3 text-[13px] font-semibold transition-colors duration-fast",
            value === o.value ? "bg-surface text-text shadow-e1" : "text-text-3 hover:text-text")}>
          {o.label}
        </TG.Item>
      ))}
    </TG.Root>
  );
}
