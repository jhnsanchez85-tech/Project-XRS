import type { Project } from "./client";
export function parseJSONField(
  value: FormDataEntryValue | null,
  label: string,
): unknown {
  try {
    return JSON.parse(String(value || "{}"));
  } catch {
    throw new Error(
      `${label}: enter valid JSON. Your form has not been cleared.`,
    );
  }
}
export function projectFromForm(form: FormData): Partial<Project> {
  const text = (name: string) => String(form.get(name) || "").trim();
  return {
    name: text("name"),
    description: text("description"),
    project_type: text("project_type"),
    phase: text("phase"),
    objectives: text("objectives"),
    responsible: text("responsible"),
    start_date: text("start_date") || null,
    end_date: text("end_date") || null,
    operational_constraints: parseJSONField(
      form.get("operational_constraints"),
      "Operational constraints",
    ) as Record<string, string>,
  };
}
