"use client";

export function ToggleSwitch({
  checked,
  disabled,
  label,
  onChange,
}: {
  checked: boolean;
  disabled?: boolean;
  label: string;
  onChange: (next: boolean) => void;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={`relative h-6 w-11 shrink-0 rounded-full border transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent/70 disabled:opacity-50 ${
        checked
          ? "border-accent/60 bg-accent shadow-[0_0_16px_-4px] shadow-accent/70"
          : "border-line bg-surface-2"
      }`}
    >
      <span
        className={`absolute top-1/2 h-4.5 w-4.5 -translate-y-1/2 rounded-full transition-all duration-200 ${
          checked ? "left-[22px] bg-black" : "left-[3px] bg-muted"
        }`}
        style={{ height: "18px", width: "18px" }}
      />
    </button>
  );
}
