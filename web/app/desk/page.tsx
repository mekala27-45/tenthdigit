import { deskSession } from "@/lib/data";
import { Workbench } from "@/components/tenthdigit/workbench";

// The workbench: a product queue, the desk's typed views for each case, and approval by role. The
// importer and its products are simulated. Without a service address the page replays turns the desk
// recorded on fixture rows, written by scripts/export_desk_session.py.
export default function Desk() {
  const session = deskSession();
  return (
    <article className="flex flex-col gap-8">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-1-medium">Desk</h1>
        <p className="max-w-prose text-body-regular text-text-secondary">
          Each product in the queue goes to the desk, which answers with typed views: a classification, the
          candidate lines, the quoted schedule text with its history, a question when a fact is missing, or an
          approval request when a person must look. Switch the role to see who may do what. Only a{" "}
          {session.approver_role} approves.
        </p>
        <p className="text-caption-1-regular text-text-secondary">
          {session.label}. Mode: {session.mode}. Rows: {session.rows}, as of {session.as_of}.
        </p>
      </header>
      <Workbench session={session} />
    </article>
  );
}
