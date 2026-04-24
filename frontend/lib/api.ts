const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type MeetingStatus = "pending" | "transcribing" | "summarizing" | "ready" | "failed";

export type ActionItem = {
  description: string;
  assignee?: string | null;
  due?: string | null;
};

export type MeetingListItem = {
  id: number;
  title: string;
  status: MeetingStatus;
  created_at: string;
};

export type Meeting = {
  id: number;
  title: string;
  filename: string;
  status: MeetingStatus;
  error?: string | null;
  transcript?: string | null;
  summary?: string | null;
  topics: string[];
  action_items: ActionItem[];
  decisions: string[];
  created_at: string;
  updated_at: string;
};

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error((await res.json()).detail ?? res.statusText);
  return res.json() as Promise<T>;
}

export async function listMeetings(): Promise<MeetingListItem[]> {
  return handle(await fetch(`${API_URL}/meetings`));
}

export async function getMeeting(id: number): Promise<Meeting> {
  return handle(await fetch(`${API_URL}/meetings/${id}`));
}

export async function createMeeting(title: string, file: File): Promise<Meeting> {
  const form = new FormData();
  form.append("title", title);
  form.append("file", file);
  return handle(await fetch(`${API_URL}/meetings`, { method: "POST", body: form }));
}

export async function deleteMeeting(id: number): Promise<void> {
  const res = await fetch(`${API_URL}/meetings/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Delete failed");
}
