"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { listMeetings, type MeetingListItem } from "@/lib/api";
import StatusBadge from "./StatusBadge";

export default function MeetingList() {
  const [items, setItems] = useState<MeetingListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function tick() {
      try {
        const data = await listMeetings();
        if (!cancelled) {
          setItems(data);
          setError(null);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Could not load");
      } finally {
        if (!cancelled) timer = setTimeout(tick, 3000);
      }
    }

    tick();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, []);

  if (error) return <div className="text-sm text-red-400">{error}</div>;
  if (items === null) return <div className="text-sm text-neutral-500">Loading…</div>;
  if (items.length === 0) {
    return (
      <div className="text-sm text-neutral-500">
        No meetings yet. Upload one above to get started.
      </div>
    );
  }

  return (
    <ul className="flex flex-col gap-2">
      {items.map((m) => (
        <li key={m.id}>
          <Link
            href={`/meetings/${m.id}`}
            className="flex items-center justify-between gap-4 rounded-md border border-neutral-800 bg-neutral-900/30 hover:bg-neutral-900 px-4 py-3 transition"
          >
            <div className="min-w-0">
              <div className="text-sm font-medium truncate">{m.title}</div>
              <div className="text-xs text-neutral-500">
                {new Date(m.created_at).toLocaleString()}
              </div>
            </div>
            <StatusBadge status={m.status} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
