import MeetingDetail from "@/components/MeetingDetail";

export default function MeetingPage({ params }: { params: { id: string } }) {
  return <MeetingDetail id={Number(params.id)} />;
}
