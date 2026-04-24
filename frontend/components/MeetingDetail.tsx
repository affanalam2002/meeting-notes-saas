"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { deleteMeeting, getMeeting, type Meeting } from "@/lib/api";
import StatusBadge from "./StatusBadge";

const TERMINAL = new Set(["ready", "failed"]);

export default function MeetingDetail({ id }: { id: number }) {
  const router = useRouter();
  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function tick() {
      try {
        const m = await getMeeting(id);
        if (cancelled) return;
        setMeeting(m);
        setError(null);
        if (!TERMINAL.has(m.status)) {
          timer = setTimeout(tick, 2000);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Could not load");
      }
    }

    tick();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [id]);

  async function handleDelete() {
    if (!confirm("Delete this meeting and its recording?")) return;
    await deleteMeeting(id);
    router.push("/");
  }

  if (error) return <div className="text-sm text-red-400">{error}</div>;
  if (!meeting) return <div className="text-sm text-neutral-500">Loading…</div>;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-xl font-semibold">{meeting.title}</h1>
          <div className="text-xs text-neutral-500 mt-1 truncate">
            {meeting.filename} · uploaded{" "}
            {new Date(meeting.created_at).toLocaleString()}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge status={meeting.status} />
          <button
            onClick={handleDelete}
            className="text-xs text-neutral-400 hover:text-red-400"
          >
            Delete
          </button>
        </div>
      </div>

      {meeting.status === "failed" && (
        <div className="rounded-md border border-red-900 bg-red-950/50 p-4 text-sm text-red-300">
          Processing failed: {meeting.error}
        </div>
      )}

      {meeting.summary && (
        <section>
          <h2 className="text-xs uppercase tracking-wide text-neutral-500 mb-2">Summary</h2>
          <p className="text-sm leading-relaxed">{meeting.summary}</p>
        </section>
      )}

      {meeting.topics.length > 0 && (
        <section>
          <h2 className="text-xs uppercase tracking-wide text-neutral-500 mb-2">Topics</h2>
          <div className="flex flex-wrap gap-2">
            {meeting.topics.map((t, i) => (
              <span
                key={i}
                className="text-xs px-2 py-1 rounded-full bg-neutral-900 border border-neutral-800"
              >
                {t}
              </span>
            ))}
          </div>
        </section>
      )}

      {meeting.action_items.length > 0 && (
        <section>
          <h2 className="text-xs uppercase tracking-wide text-neutral-500 mb-2">
            Action items
          </h2>
          <ul className="flex flex-col gap-2">
            {meeting.action_items.map((a, i) => (
              <li
                key={i}
                className="text-sm rounded-md border border-neutral-800 bg-neutral-900/40 p-3"
              >
                <div>{a.description}</div>
                <div className="text-xs text-neutral-500 mt-1">
                  {a.assignee ? `assigned: ${a.assignee}` : "unassigned"}
                  {a.due ? ` · due ${a.due}` : ""}
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {meeting.decisions.length > 0 && (
        <section>
          <h2 className="text-xs uppercase tracking-wide text-neutral-500 mb-2">Decisions</h2>
          <ul className="list-disc list-inside text-sm space-y-1">
            {meeting.decisions.map((d, i) => (
              <li key={i}>{d}</li>
            ))}
          </ul>
        </section>
      )}

      {meeting.transcript && (
        <section>
          <h2 className="text-xs uppercase tracking-wide text-neutral-500 mb-2">
            Full transcript
          </h2>
          <details className="rounded-md border border-neutral-800 bg-neutral-900/30 p-3">
            <summary className="text-sm cursor-pointer text-neutral-300 hover:text-white">
              Expand ({meeting.transcript.length.toLocaleString()} chars)
            </summary>
            <p className="mt-3 text-sm whitespace-pre-wrap leading-relaxed text-neutral-300">
              {meeting.transcript}
            </p>
          </details>
        </section>
      )}
    </div>
  );
}
