export type AccountRole =
  "platform_user" | "participant" | "researcher" | "administrator";
export function isResearcher(role: AccountRole): boolean {
  return role === "researcher" || role === "administrator";
}
export function accountLabel(role: AccountRole): string {
  const labels = {
    en: {
      platform_user: "Platform user",
      participant: "Study participant",
      researcher: "Researcher",
      administrator: "Administrator",
    },
  };
  return labels.en[role];
}
