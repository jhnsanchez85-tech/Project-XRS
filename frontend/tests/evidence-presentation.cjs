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
const { test } = require("node:test"),
  assert = require("node:assert/strict"),
  React = require("react"),
  { renderToStaticMarkup } = require("react-dom/server");
const {
  GroundedEvidence,
  ContrastiveExplanation,
  CounterfactualExplanation,
} = require("../lib/grounded-evidence.tsx");
const {
  describe,
  OperationalPerformance,
} = require("../lib/operational-performance.tsx");
test("RDF presentation preserves the exact original evidence and escapes unsafe URI text", () => {
  const raw = JSON.stringify({
    subject: "urn:test:<script>",
    predicate: "urn:test:relation",
    object: "urn:test:object",
  });
  const html = renderToStaticMarkup(
    React.createElement(GroundedEvidence, {
      evidence: { kind: "knowledge_graph", text: raw },
    }),
  );
  assert.ok(html.includes("Grounded RDF triple"));
  assert.ok(html.includes("Original evidence (unchanged)"));
  assert.ok(html.includes("urn:test:&lt;script&gt;"));
  assert.ok(!html.includes("<script>"));
});
test("contrast and counterfactual serializer fixtures retain precise values and raw data", () => {
  // Serializer fixtures only, never operational observations or engine output.
  const raw =
    '{"score_margin":0.12345678912345678,"contribution_deltas_preferred_minus_alternative":{"fixture":-0.25}}';
  const html = renderToStaticMarkup(
    React.createElement(ContrastiveExplanation, { raw }),
  );
  assert.ok(html.includes("0.12345678912345678"));
  assert.ok(html.includes("-0.25"));
  assert.ok(html.includes("Signed comparison"));
  const fallback = renderToStaticMarkup(
    React.createElement(CounterfactualExplanation, {
      raw: "No alternative exists.",
    }),
  );
  assert.ok(fallback.includes("No alternative exists."));
  assert.ok(fallback.includes("Model sensitivity only"));
});
test("performance statistics use measured values only, with sample SD and nearest-rank P95", () => {
  assert.equal(describe([]), null);
  assert.deepEqual(describe([1, 2, 3, 4, 5]), {
    n: 5,
    mean: 3,
    median: 3,
    sd: Math.sqrt(2.5),
    p95: 5,
  });
  assert.equal(describe([2]).sd, null);
  const html = renderToStaticMarkup(
    React.createElement(OperationalPerformance, { runs: [] }),
  );
  assert.ok(html.includes("No saved execution timings available"));
  assert.ok(!html.includes("Mean seconds"));
});
