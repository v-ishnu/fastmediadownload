"use client";

import { Monitor, Moon, Sun } from "@/components/icons/VuesaxIcon";

import { useTheme, type ThemeMode } from "./ThemeProvider";

const OPTIONS: { mode: ThemeMode; label: string; Icon: typeof Sun }[] = [
  { mode: "light", label: "Light", Icon: Sun },
  { mode: "dark", label: "Dark", Icon: Moon },
  { mode: "system", label: "System", Icon: Monitor },
];

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();

  return (
    <div
      role="group"
      aria-label="Theme mode"
      className="inline-flex items-center rounded-lg border border-[var(--border)] bg-[var(--surface-2)] p-0.5"
    >
      {OPTIONS.map(({ mode, label, Icon }) => {
        const active = theme === mode;
        return (
          <button
            key={mode}
            type="button"
            onClick={() => setTheme(mode)}
            aria-label={`${label} theme`}
            aria-pressed={active}
            title={`${label} theme`}
            className={`inline-flex h-7 w-7 items-center justify-center rounded-md transition-colors ${
              active
                ? "bg-[var(--surface)] text-[var(--fg)] shadow-xs"
                : "text-[var(--fg-muted)] hover:text-[var(--fg)]"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
          </button>
        );
      })}
    </div>
  );
}
