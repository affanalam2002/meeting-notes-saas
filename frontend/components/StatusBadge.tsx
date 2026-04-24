import type { MeetingStatus } from "@/lib/api";

const STYLES: Record<MeetingStatus, string> = {
  pending: "bg-neutral-800 text-neutral-400",
  transcribing: "bg-blue-900/60 text-blue-300",
  summarizing: "bg-purple-900/60 text-purple-300",
  ready: "bg-green-900/60 text-green-300",
  failed: "bg-red-900/60 text-red-300",
};

export default function StatusBadge({ status }: { status: MeetingStatus }) {
  return (
    <span
      className={`inline-block text-xs uppercase tracking-wide px-2 py-0.5 rounded ${STYLES[status]}`}
    >
      {status}
    </span>
  );
}
