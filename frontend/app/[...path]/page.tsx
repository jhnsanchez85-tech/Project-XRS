import Workspace from "../../components/workspace";
import { viewForPath } from "../../lib/navigation";
import { notFound } from "next/navigation";
export default async function RoutedWorkspace({ params }: { params: Promise<{ path: string[] }> }) {
  const { path } = await params;
  if (!["projects", "workspace", "login", "register", "reset", "runs", "study", "research", "admin", "profile", "about", "help"].includes(path[0])) notFound();
  return <Workspace initialView={viewForPath("/" + path.join("/"))} initialAuth={path[0] === "register" ? "signup" : path[0] === "reset" ? "recover" : "login"} initialProjectId={path[0] === "projects" && path[1] ? path[1] : undefined} initialRunId={path[0] === "runs" ? path[1] : undefined} />;
}
