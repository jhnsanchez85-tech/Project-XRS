export type View =
  | "projects"
  | "study"
  | "administration"
  | "about"
  | "profile"
  | "admin"
  | "help";
export const viewPaths: Record<View, string> = {
  projects: "/projects",
  study: "/study/tasks",
  administration: "/research",
  about: "/about",
  profile: "/profile",
  admin: "/admin",
  help: "/help",
};
export function viewForPath(path: string): View {
  if (path.startsWith("/study")) return "study";
  if (path.startsWith("/research")) return "administration";
  if (path.startsWith("/admin")) return "admin";
  if (path.startsWith("/profile")) return "profile";
  if (path.startsWith("/help")) return "help";
  if (path.startsWith("/about")) return "about";
  return "projects";
}
