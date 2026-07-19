import { useEffect, useRef, useState } from "react";
import { ChevronDown } from "lucide-react";
import { Chip } from "./Chip";
import { cn } from "@/utils/cn";

export interface MultiSelectOption {
  value: string;
  label: string;
}

interface MultiSelectProps {
  values: string[];
  onChange: (values: string[]) => void;
  options: MultiSelectOption[];
  placeholder?: string;
  className?: string;
}

/** Selection is always displayed as chips, never comma-separated text (03.md §20). */
export function MultiSelect({ values, onChange, options, placeholder = "Select…", className }: MultiSelectProps) {
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  function toggleValue(value: string) {
    onChange(values.includes(value) ? values.filter((item) => item !== value) : [...values, value]);
  }

  function closeAndRefocus() {
    setOpen(false);
    triggerRef.current?.focus();
  }

  // Focus stays on the trigger button throughout (ARIA combobox-button pattern);
  // aria-activedescendant on the button points into the listbox below it.
  function handleTriggerKeyDown(event: React.KeyboardEvent) {
    if (!open) {
      if (event.key === "ArrowDown" || event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        setOpen(true);
        setActiveIndex(0);
      }
      return;
    }

    switch (event.key) {
      case "Escape":
        event.preventDefault();
        closeAndRefocus();
        break;
      case "ArrowDown":
        event.preventDefault();
        setActiveIndex((index) => Math.min(index + 1, options.length - 1));
        break;
      case "ArrowUp":
        event.preventDefault();
        setActiveIndex((index) => Math.max(index - 1, 0));
        break;
      case "Enter":
      case " ":
        event.preventDefault();
        if (activeIndex >= 0 && activeIndex < options.length) {
          toggleValue(options[activeIndex].value);
        }
        break;
      case "Tab":
        setOpen(false);
        break;
    }
  }

  const selectedOptions = options.filter((option) => values.includes(option.value));
  const activeOptionId =
    open && activeIndex >= 0 && activeIndex < options.length
      ? `multiselect-option-${options[activeIndex].value}`
      : undefined;

  return (
    <div ref={containerRef} className={cn("relative", className)}>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setOpen((value) => !value)}
        onKeyDown={handleTriggerKeyDown}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-activedescendant={activeOptionId}
        className={cn(
          "flex h-9 w-full items-center justify-between rounded-md border border-border bg-surface px-sm text-body text-text-primary",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-1",
        )}
      >
        <span className={cn("truncate", selectedOptions.length === 0 && "text-text-muted")}>
          {selectedOptions.length === 0 ? placeholder : `${selectedOptions.length} selected`}
        </span>
        <ChevronDown size={14} aria-hidden="true" className="shrink-0 text-text-muted" />
      </button>
      {open && (
        <ul
          role="listbox"
          aria-multiselectable="true"
          className="absolute z-30 mt-xs max-h-60 w-full overflow-auto rounded-md border border-border bg-surface p-xs shadow-dropdown"
        >
          {options.map((option, index) => {
            const selected = values.includes(option.value);
            const active = index === activeIndex;
            return (
              <li key={option.value}>
                <button
                  id={`multiselect-option-${option.value}`}
                  type="button"
                  role="option"
                  aria-selected={selected}
                  onMouseEnter={() => setActiveIndex(index)}
                  onClick={() => toggleValue(option.value)}
                  className={cn(
                    "flex w-full items-center justify-between rounded-sm px-sm py-xs text-left text-body-sm transition-colors",
                    selected ? "bg-accent/10 text-accent" : "text-text-primary hover:bg-border-muted",
                    active && "ring-1 ring-inset ring-accent",
                  )}
                >
                  {option.label}
                </button>
              </li>
            );
          })}
        </ul>
      )}
      {selectedOptions.length > 0 && (
        <div className="mt-xs flex flex-wrap gap-xs">
          {selectedOptions.map((option) => (
            <Chip key={option.value} label={option.label} onRemove={() => toggleValue(option.value)} />
          ))}
        </div>
      )}
    </div>
  );
}
