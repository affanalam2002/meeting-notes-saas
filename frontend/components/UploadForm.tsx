"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { createMeeting } from "@/lib/api";

export default function UploadForm() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setError("Please choose a recording to upload.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const m = await createMeeting(title.trim() || file.name, file);
      router.push(`/meetings/${m.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-lg border border-neutral-800 bg-neutral-900/50 p-5 flex flex-col gap-4"
    >
      <div>
        <label className="block text-xs uppercase tracking-wide text-neutral-500 mb-1">
          Title
        </label>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Q3 planning with product"
          className="w-full bg-neutral-950 border border-neutral-800 rounded-md px-3 py-2 text-sm focus:outline-none focus:border-neutral-600"
        />
      </div>
      <div>
        <label className="block text-xs uppercase tracking-wide text-neutral-500 mb-1">
          Recording
        </label>
        <input
          ref={inputRef}
          type="file"
          accept="audio/*,video/mp4,video/webm"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="block text-sm text-neutral-300 file:mr-4 file:px-3 file:py-2 file:rounded-md file:border-0 file:bg-white file:text-black file:text-sm file:font-medium hover:file:bg-neutral-200"
        />
        {file && (
          <div className="text-xs text-neutral-500 mt-2">
            {file.name} · {(file.size / (1024 * 1024)).toFixed(1)} MB
          </div>
        )}
      </div>
      {error && <div className="text-sm text-red-400">{error}</div>}
      <div className="flex items-center gap-3">
        <button
          type="submit"
          disabled={submitting || !file}
          className="px-4 py-2 rounded-md bg-white text-black text-sm font-medium hover:bg-neutral-200 disabled:opacity-50"
        >
          {submitting ? "Uploading…" : "Upload & process"}
        </button>
        <span className="text-xs text-neutral-500">
          Transcription happens locally. Summarization uses the Claude API.
        </span>
      </div>
    </form>
  );
}
