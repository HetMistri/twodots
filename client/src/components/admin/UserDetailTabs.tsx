import { useId, useRef, type KeyboardEvent, type ReactNode } from "react";

export type AdminDetailTab = {
  id: string;
  label: string;
  content: ReactNode;
};

export default function UserDetailTabs({
  tabs,
  active,
  onChange,
}: {
  tabs: AdminDetailTab[];
  active: string;
  onChange: (id: string) => void;
}) {
  const baseId = useId();
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const activeTab = tabs.find((tab) => tab.id === active) ?? tabs[0];

  const tabId = (id: string) => `${baseId}-tab-${id}`;
  const panelId = (id: string) => `${baseId}-panel-${id}`;

  function select(index: number) {
    const next = tabs[index];
    if (!next) return;
    onChange(next.id);
    tabRefs.current[next.id]?.focus();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    let next: number | null = null;
    if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
    else if (event.key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = tabs.length - 1;
    if (next === null) return;
    event.preventDefault();
    select(next);
  }

  if (!activeTab) return null;

  return (
    <div>
      <div className="tabs" role="tablist" aria-label="User details">
        {tabs.map((tab, index) => {
          const selected = tab.id === activeTab.id;
          return (
            <button
              key={tab.id}
              ref={(el) => {
                tabRefs.current[tab.id] = el;
              }}
              type="button"
              role="tab"
              id={tabId(tab.id)}
              aria-selected={selected}
              aria-controls={panelId(tab.id)}
              tabIndex={selected ? 0 : -1}
              onClick={() => onChange(tab.id)}
              onKeyDown={(event) => handleKeyDown(event, index)}
            >
              {tab.label}
            </button>
          );
        })}
      </div>
      <div role="tabpanel" id={panelId(activeTab.id)} aria-labelledby={tabId(activeTab.id)} tabIndex={0}>
        {activeTab.content}
      </div>
    </div>
  );
}
