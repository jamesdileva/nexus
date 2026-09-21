import { useState, type ReactNode } from 'react';

interface CollapsibleSectionProps {
  title: string;
  sectionId: string;
  defaultOpen?: boolean;
  children: ReactNode;
}

export const SECTION_STORAGE_KEY = 'nexus-dashboard-sections';

function readStoredMap(): Record<string, boolean> {
  try {
    const raw = window.localStorage.getItem(SECTION_STORAGE_KEY);
    if (!raw) {
      return {};
    }
    const parsed: unknown = JSON.parse(raw);
    if (typeof parsed !== 'object' || parsed === null) {
      return {};
    }
    return Object.fromEntries(
      Object.entries(parsed as Record<string, unknown>).filter(
        (entry): entry is [string, boolean] => typeof entry[1] === 'boolean',
      ),
    );
  } catch {
    return {};
  }
}

function readStoredOpen(sectionId: string): boolean | null {
  const stored = readStoredMap();
  return sectionId in stored ? stored[sectionId] : null;
}

function storeOpen(sectionId: string, open: boolean): void {
  try {
    window.localStorage.setItem(
      SECTION_STORAGE_KEY,
      JSON.stringify({ ...readStoredMap(), [sectionId]: open }),
    );
  } catch {
    // Persistence is best-effort; the section still toggles in memory.
  }
}

export default function CollapsibleSection({
  title,
  sectionId,
  defaultOpen = true,
  children,
}: CollapsibleSectionProps) {
  const [open, setOpen] = useState<boolean>(
    () => readStoredOpen(sectionId) ?? defaultOpen,
  );

  function toggle() {
    setOpen((value) => {
      storeOpen(sectionId, !value);
      return !value;
    });
  }

  return (
    <section aria-labelledby={`${sectionId}-heading`}>
      <h2 id={`${sectionId}-heading`}>
        <button
          type="button"
          data-testid={`section-toggle-${sectionId}`}
          aria-expanded={open}
          aria-controls={`${sectionId}-body`}
          onClick={toggle}
          style={{
            all: 'unset',
            cursor: 'pointer',
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.5rem',
          }}
        >
          <span aria-hidden="true">{open ? '▾' : '▸'}</span> {title}
        </button>
      </h2>
      {open && <div id={`${sectionId}-body`}>{children}</div>}
    </section>
  );
}
