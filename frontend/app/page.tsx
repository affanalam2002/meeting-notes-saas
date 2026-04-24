import MeetingList from "@/components/MeetingList";
import UploadForm from "@/components/UploadForm";

export default function Home() {
  return (
    <div className="flex flex-col gap-8">
      <section>
        <h2 className="text-sm uppercase tracking-wide text-neutral-500 mb-3">
          New meeting
        </h2>
        <UploadForm />
      </section>
      <section>
        <h2 className="text-sm uppercase tracking-wide text-neutral-500 mb-3">
          Recent meetings
        </h2>
        <MeetingList />
      </section>
    </div>
  );
}
