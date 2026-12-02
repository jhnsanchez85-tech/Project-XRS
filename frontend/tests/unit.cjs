const fs = require("fs"),
  ts = require("typescript");
for (const extension of [".ts", ".tsx"])
  require.extensions[extension] = (module, file) =>
    module._compile(
      ts.transpileModule(fs.readFileSync(file, "utf8"), {
        compilerOptions: {
          module: ts.ModuleKind.CommonJS,
          jsx: ts.JsxEmit.ReactJSX,
          target: ts.ScriptTarget.ES2022,
        },
      }).outputText,
      file,
    );
const { test } = require("node:test");
const assert = require("node:assert/strict");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const { ProjectFields, HelpPanel } = require("../lib/workspace-panels.tsx");
const { projectFromForm, parseJSONField } = require("../lib/forms.ts");
const { ResearchDashboard } = require("../lib/research.tsx");
const { viewForPath } = require("../lib/navigation.ts");
test("project inputs preserve operational fields without merging them into scientific inputs", () => {
  const form = new FormData();
  form.set("name", " Test ");
  form.set("project_type", "Infrastructure");
  form.set("start_date", "2026-01-01");
  form.set("operational_constraints", '{"budget":"limited"}');
  const value = projectFromForm(form);
  assert.equal(value.name, "Test");
  assert.equal(value.project_type, "Infrastructure");
  assert.equal(value.end_date, null);
  assert.deepEqual(value.operational_constraints, { budget: "limited" });
  assert.equal(value.context, undefined);
});
test("malformed scenario JSON produces recoverable English feedback", () => {
  assert.throws(
    () => parseJSONField("{broken", "Context"),
    /Context: enter valid JSON. Your form has not been cleared/,
  );
});
test("operational forms and research aggregates escape user supplied text", () => {
  const form = renderToStaticMarkup(
    React.createElement(ProjectFields, {
      initial: {
        name: "<script>unsafe</script>",
        description: '" onfocus="bad',
      },
    }),
  );
  assert(!form.includes("<script>"));
  assert(form.includes("&lt;script&gt;"));
  const dashboard = renderToStaticMarkup(
    React.createElement(ResearchDashboard, {
      data: {
        target: 30,
        enrolled: 0,
        completed: 0,
        withdrawn: 0,
        sequences: { "<script>": 0 },
        engine_ready: false,
      },
    }),
  );
  assert(!dashboard.includes("<script>"));
  assert(dashboard.includes("not research outcomes"));
});
test("deep links map to authorized workspace categories and help remains non-suggestive", () => {
  assert.equal(viewForPath("/research"), "administration");
  assert.equal(viewForPath("/study/sus"), "study");
  assert.equal(viewForPath("/profile"), "profile");
  const guide = renderToStaticMarkup(React.createElement(HelpPanel));
  assert(guide.includes("not a causal intervention"));
  assert(guide.includes("does not reveal preferred actions"));
});
