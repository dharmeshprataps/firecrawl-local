import { config } from "../../../config";
import { scrapeTimeout } from "./lib";
const enabled = !!config.TEST_SUITE_SELF_HOSTED && !!process.env.LOCAL_FIXTURE_ORIGIN && !!process.env.OLLAMA_BASE_URL;
const origin = process.env.LOCAL_FIXTURE_ORIGIN ?? "http://fixtures.firecrawl.test:8765";
const schema = { type: "object", properties: { latestQuarter: { type: "string" }, latestSales: { type: "number" }, latestNetProfit: { type: "number" }, previousQuarter: { type: "string" }, previousSales: { type: "number" }, previousNetProfit: { type: "number" } }, required: ["latestQuarter", "latestSales", "latestNetProfit", "previousQuarter", "previousSales", "previousNetProfit"], additionalProperties: false };
const expected = { latestQuarter: "Sep 2026", latestSales: 21794, latestNetProfit: 411, previousQuarter: "Jun 2026", previousSales: 15548, previousNetProfit: 718 };
async function read(path: string, requested = schema) {
  const r = await fetch(`${config.TEST_API_URL}/v2/scrape`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: origin + path, formats: ["markdown", { type: "json", schema: requested, prompt: "Extract the latest two consolidated quarters' sales and net profit, preserving source units and period labels." }], maxAge: 0, timeout: 45000 }) });
  return { status: r.status, body: await r.json() };
}
describe.skipIf(!enabled)("Local financial JSON source grounding", () => {
  it("returns all six captured facts with explicit row/column evidence", async () => {
    const { status, body } = await read("/quarterly-results.html");
    expect(status).toBe(200); expect(body.success).toBe(true); expect(body.data.json).toEqual(expected);
    expect(body.data.metadata.extractionGrounding).toMatchObject({ method: "deterministic-quarterly-table", status: "row-column-verified", inputTruncated: false });
    expect(body.data.metadata.extractionGrounding.fields).toHaveLength(6);
  }, scrapeTimeout);
  it("does not fabricate financial JSON when the requested source table is absent", async () => {
    const { status, body } = await read("/structured.html");
    expect(status !== 200 || body.success === false).toBe(true); expect(body.data?.json).toBeUndefined();
  }, scrapeTimeout);
});
