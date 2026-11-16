/** Small, auditable extractor: no model/code generation and no guessed cells. */
export type CellEvidence = { path: string; period: string; row: string; column: number; raw: string; value: string | number | null };
export type ExtractionGrounding = { method: string; status: string; periods?: string[]; tableIndex?: number; fields: CellEvidence[]; inputTruncated: boolean };
export class GroundingError extends Error {
  readonly code = "LOCAL_EXTRACTION_GROUNDING_FAILED";
}
const words = (s: string) => s.replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
const clean = (s: string) => s.replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/<[^>]*>/g, "").replace(/\\([+*_])/g, "$1").replace(/[*`]/g, "").replace(/&nbsp;|\u00a0/g, " ").trim();
const months = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
function period(s: string) {
  const match = clean(s).match(/^([a-z]{3})[a-z]*\s*[-/]?\s*(20\d{2}|19\d{2})$/i);
  if (!match) return undefined;
  const month = months.indexOf(match[1].toLowerCase());
  return month < 0 ? undefined : { label: clean(s), key: Number(match[2]) * 12 + month };
}
function cells(line: string) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split(/(?<!\\)\|/).map(clean);
}
function rowKind(label: string): "sales" | "profit" | undefined {
  const n = words(label).replace(/\b(?:rs|inr|crores?|cr|million|millions)\b/g, "").trim();
  if (/^(?:net )?sales$|^(?:total )?revenue(?: from operations)?$/.test(n)) return "sales";
  if (/^(?:net profit|net income|profit after tax|pat)$/.test(n)) return "profit";
  return undefined;
}
export function tableNumber(raw: string): number | null {
  const text = clean(raw).replace(/^(?:₹|INR|Rs\.?|\$)\s*/i, "").replace(/\s*(?:crores?|cr\.?)$/i, "");
  if (!text || /^(?:[-–—]|n\/?a|null)$/i.test(text)) return null;
  const digits = "(?:\\d+|\\d{1,3}(?:,\\d{3})+|\\d{1,2}(?:,\\d{2})*,\\d{3})(?:\\.\\d+)?";
  if (!new RegExp("^(?:[+-]?" + digits + "|\\(" + digits + "\\))$").test(text)) throw new GroundingError("A requested table cell is not an unambiguous number");
  const result = Number(text.replace(/[(),]/g, "")) * (text.startsWith("(") ? -1 : 1);
  if (!Number.isFinite(result)) throw new GroundingError("A requested table cell is outside the numeric range");
  if ((Number.isInteger(result) && !Number.isSafeInteger(result)) || (!Number.isInteger(result) && text.replace(/[^\d]/g, "").replace(/^0+/, "").length > 15)) throw new GroundingError("A requested number cannot be represented without precision loss");
  return result;
}
type Table = { index: number; context: string; header: string[]; rows: { label: string; kind: "sales" | "profit"; values: string[] }[]; periods: { label: string; key: number; column: number }[] };
function tables(markdown: string): Table[] {
  const lines = markdown.split(/\r?\n/), found: Table[] = []; let ordinal = 0;
  for (let i = 0; i < lines.length - 2; i++) {
    if (!lines[i].includes("|") || !/^\s*\|?\s*:?-{3,}/.test(lines[i + 1])) continue;
    const index = ordinal++;
    const header = cells(lines[i]), rows: Table["rows"] = [];
    const periods = header.map((v, column) => ({ ...period(v), column })).filter((v): v is Table["periods"][number] => v.key !== undefined);
    let end = i + 2;
    for (; end < lines.length && lines[end].includes("|"); end++) {
      const values = cells(lines[end]); const kind = rowKind(values[0] ?? "");
      if (kind) rows.push({ label: values[0], kind, values });
    }
    if (periods.length >= 2 && rows.length) {
      periods.sort((a, b) => b.key - a.key);
      const context = lines.slice(Math.max(0, i - 12), i).join(" ");
      // A three-month gap does not turn explicitly monthly/annual figures into quarterly figures.
      const nonQuarterly = /\b(?:monthly|annual|yearly|half[- ]yearly|semi[- ]annual)\s+(?:financial\s+)?(?:figures?|results?|statements?|sales|revenue)\b/i.test(context);
      if (!nonQuarterly && periods[0].key - periods[1].key === 3 && new Set(periods.map(p => p.key)).size === periods.length) found.push({ index, context, header, rows, periods });
    }
    i = end - 1;
  }
  return found;
}
function schemaNode(node: any, root: any, depth = 0): any {
  if (depth > 10 || !node || typeof node !== "object") throw new GroundingError("Unsupported or recursive financial schema");
  if (node.$ref) {
    if (!/^#\/(?:\$defs|definitions)\/[A-Za-z0-9_-]+$/.test(node.$ref)) throw new GroundingError("Unsupported financial schema reference");
    return schemaNode(node.$ref.slice(2).split("/").reduce((a: any, k: string) => a?.[k], root), root, depth + 1);
  }
  if (node.anyOf || node.oneOf) {
    const branches = (node.anyOf ?? node.oneOf).filter((n: any) => n.type !== "null");
    if (branches.length !== 1) throw new GroundingError("Ambiguous financial schema alternatives");
    return { ...schemaNode(branches[0], root, depth + 1), nullable: true };
  }
  return node;
}
function nullable(node: any) { return node.nullable || node.type === "null" || (Array.isArray(node.type) && node.type.includes("null")); }
function requestedBases(hints: string) { return new Set(words(hints).match(/\b(?:consolidated|standalone)\b/g) ?? []); }
function affirmsBasis(context: string, basis: string) {
  return new RegExp("\\b" + basis + "\\s+(?:(?:quarterly|financial)\\s+)?(?:figures?|results|statements?)\\b", "i").test(context);
}
// Required schema annotations select a table; optional annotations are checked only if emitted.
function requiredBasisHints(rawNode: any, root: any, depth = 0): string {
  if (depth > 12) throw new GroundingError("Financial schema exceeds bounded extraction limits");
  const node = schemaNode(rawNode, root);
  let hints = (node.title ?? "") + " " + (node.description ?? "");
  for (const key of node.required ?? []) {
    if (node.properties?.[key]) hints += " " + key + " " + requiredBasisHints(node.properties[key], root, depth + 1);
  }
  if (node.items) hints += " " + requiredBasisHints(node.items, root, depth + 1);
  return hints;
}

/** Undefined means unrelated request; a recognized but unsafe request throws. */
export function extractGroundedQuarterly(markdown: string, prompt: string | undefined, schema: any): { extract: any; grounding: ExtractionGrounding } | undefined {
  const request = words((prompt ?? "") + " " + JSON.stringify(schema ?? {}));
  const fiscalSelection = /\b(?:q[1-4]|fy(?:\s*\d{2,4})?|fiscal\s+(?:year|quarter)|financial\s+year)\b/.test(request);
  if (!/\b(?:sales|revenue|profit|income|pat)\b/.test(request) || (!fiscalSelection && !/\b(?:quarters?|quarterly|periods?|latest|last|recent|current|previous|prior)\b/.test(request))) return undefined;
  if (fiscalSelection) throw new GroundingError("Explicit fiscal quarter/year selection is unsupported; financial values were not delegated to a model");
  if (!/\b(?:quarters?|quarterly|periods?)\b/.test(request) || (/\b(?:annual|yearly)\b/.test(request) && !/\b(?:quarter|quarterly)\b/.test(request))) throw new GroundingError("Specify supported quarterly period semantics; financial values were not delegated to a model");
  if (!schema || !/\b(?:latest|last|recent|current|previous|prior)\b/.test(request)) throw new GroundingError("Quarterly financial extraction requires a schema and explicit latest/previous period semantics");
  if (Buffer.byteLength(markdown, "utf8") > 2 * 1024 * 1024) throw new GroundingError("Financial source exceeds the bounded table parser; select the quarterly section");
  let candidates = tables(markdown);
  if (!candidates.length) throw new GroundingError("No unambiguous quarterly financial table was found; numerical JSON was not generated");
  const basisHints = requestedBases((prompt ?? "") + " " + requiredBasisHints(schema, schema));
  if (basisHints.size > 1) throw new GroundingError("Mixed financial reporting bases require an explicitly selected source table");
  if (basisHints.size) {
    const basis = [...basisHints][0];
    candidates = candidates.filter(t => affirmsBasis(t.context, basis));
    if (!candidates.length) throw new GroundingError("The requested financial reporting basis is not affirmatively established by the source");
  }
  const outcomes = candidates.map(table => {
    const evidence: CellEvidence[] = [];
    const walk = (rawNode: any, path: string[], inheritedRank?: number, depth = 0, ancestorUnits = ""): any => {
      if (depth > 12 || evidence.length > 64) throw new GroundingError("Financial schema exceeds bounded extraction limits");
      const node = schemaNode(rawNode, schema), type = Array.isArray(node.type) ? node.type.find((t: string) => t !== "null") : node.type;
      const ownWords = words(path[path.length - 1] ?? "");
      const description = words((node.title ?? "") + " " + (node.description ?? ""));
      const hint = ownWords + " " + description;
      const rankFrom = (s: string, allowBoth = false) => {
        const latest = /\b(?:latest|current|recent)\b/.test(s), previous = /\b(?:previous|prior|penultimate)\b/.test(s);
        if (latest && previous) { if (allowBoth) return undefined; throw new GroundingError("Conflicting financial period hints"); }
        return previous ? 1 : latest ? 0 : undefined;
      };
      const keyRank = rankFrom(ownWords), descriptionRank = path.length ? rankFrom(description, type === "object" || type === "array") : undefined;
      const ranks = [inheritedRank, keyRank, descriptionRank].filter((v): v is number => v !== undefined);
      if (new Set(ranks).size > 1) throw new GroundingError("Conflicting latest/previous source bindings");
      const rank = ranks[0];
      const unitHints = ancestorUnits + " " + ownWords + " " + description;
      if (type === "object" || node.properties) {
        const out: Record<string, unknown> = {}; const required = new Set(node.required ?? []);
        for (const [key, child] of Object.entries(node.properties ?? {})) {
          const before = evidence.length;
          try { out[key] = walk(child, [...path, key], rank, depth + 1, unitHints); }
          catch (error) { evidence.splice(before); if (required.has(key)) throw error; }
        }
        return out;
      }
      if (type === "array") {
        const item = schemaNode(node.items, schema);
        if (path.length && !/\b(?:quarters?|periods?)\b/.test(ownWords) && !Object.keys(item.properties ?? {}).some(k => /\b(?:quarter|period)\b/.test(words(k)))) throw new GroundingError("An unrelated array cannot be interpreted as two financial periods");
        if (!/\b(?:two|2)\b/.test(request) || (node.maxItems !== undefined && node.maxItems < 2) || (node.minItems ?? 0) > 2) throw new GroundingError("Quarter array extraction supports an explicitly requested latest two periods");
        return [walk(node.items, [...path, "0"], 0, depth + 1, unitHints), walk(node.items, [...path, "1"], 1, depth + 1, unitHints)];
      }
      if (rank === undefined) throw new GroundingError("A requested financial field is not bound to latest or previous quarter");
      const selected = table.periods[rank];
      if (!selected) throw new GroundingError("A requested quarter is missing from the source headers");
      const fieldBases = requestedBases((prompt ?? "") + " " + unitHints);
      if (fieldBases.size > 1) throw new GroundingError("Mixed financial reporting bases require an explicitly selected source table");
      if (fieldBases.size && !affirmsBasis(table.context, [...fieldBases][0])) throw new GroundingError("The requested financial reporting basis is not affirmatively established by the source");
      if (/\b(?:quarter|period|label)\b/.test(hint) && !/\b(?:sales|revenue|profit|income|pat)\b/.test(hint)) {
        if (type !== "string") throw new GroundingError("Quarter labels must retain source text");
        evidence.push({ path: path.join("."), period: selected.label, row: "header", column: selected.column, raw: selected.label, value: selected.label });
        return selected.label;
      }
      const profit = /\b(?:net profit|net income|profit after tax|pat)\b/.test(hint), sales = /\b(?:sales|revenue)\b/.test(hint);
      if (profit && sales) throw new GroundingError("Conflicting financial metric roles");
      const kind = /\b(?:margin|growth|percent|percentage|attributable|owners|shareholders|adjusted)\b/.test(hint) ? undefined : profit ? "profit" : sales ? "sales" : undefined;
      if (!kind || !["number", "integer", "string"].includes(type)) throw new GroundingError("A requested field has no supported source row binding");
      const allUnits = words(prompt ?? "") + " " + unitHints;
      if (/\b(?:absolute|unscaled|whole)\s+(?:rupees?|inr|rs)\b/.test(allUnits) || /\b(?:usd|dollars?|euros?|pounds?|millions?|billions?|lakhs?)\b/.test(allUnits) || (/\brupees?\b/.test(allUnits) && !/\b(?:crores?|cr)\b/.test(allUnits))) throw new GroundingError("Unit conversion is not inferred from financial table cells");
      if (/\b(?:crores?|cr)\b/.test(allUnits) && !/\b(?:crores?|cr)\b/i.test(table.context)) throw new GroundingError("Requested crore units are not established by the source table");
      if (/\b(?:inr|rs|rupees?)\b/.test(allUnits) && !/\b(?:inr|rs|rupees?)\b/i.test(table.context)) throw new GroundingError("Requested currency is not established by the source table");
      const rows = table.rows.filter(r => r.kind === kind);
      if (rows.length !== 1 || rows[0].values.length !== table.header.length) throw new GroundingError("Missing, duplicated or misaligned financial source row");
      const raw = rows[0].values[selected.column], value = tableNumber(raw);
      if (value === null && !nullable(node)) throw new GroundingError("A required financial value is missing; it was not replaced with zero");
      const converted = value !== null && type === "string" ? raw : value;
      evidence.push({ path: path.join("."), period: selected.label, row: rows[0].label, column: selected.column, raw, value: converted });
      return converted;
    };
    return { extract: walk(schema, []), grounding: { method: "deterministic-quarterly-table", status: "row-column-verified", periods: table.periods.slice(0, 2).map(p => p.label), tableIndex: table.index, fields: evidence, inputTruncated: false } satisfies ExtractionGrounding };
  });
  if (!outcomes[0].grounding.fields.some(f => f.row !== "header")) throw new GroundingError("No requested financial value could be grounded");
  if (outcomes.some(o => JSON.stringify(o.extract) !== JSON.stringify(outcomes[0].extract))) throw new GroundingError("Multiple financial tables disagree; select one explicitly");
  return outcomes[0];
}

/** A presence check is deliberately not advertised as semantic validation. */
export function rejectUnsupportedNumbers(value: unknown, source: string) {
  const values = new Set<number>();
  for (const match of source.matchAll(/(?:\(\s*)?[+-]?\d[\d,]*(?:\.\d+)?(?:\s*\))?/g)) {
    try { const n = tableNumber(match[0]); if (n !== null) values.add(n); } catch { /* non-financial syntax */ }
  }
  let checked = 0;
  const walk = (v: unknown, depth = 0) => {
    if (depth > 20 || ++checked > 20000) throw new GroundingError("Extracted JSON exceeds grounding limits");
    if (typeof v === "number" && !values.has(v)) throw new GroundingError("An extracted number is absent from the retained source; numerical JSON was rejected");
    if (typeof v === "string" && /^\(?[+-]?\d[\d,]*(?:\.\d+)?\)?$/.test(v.trim())) { const n = tableNumber(v); if (n !== null && !values.has(n)) throw new GroundingError("An extracted numeric string is absent from the retained source"); }
    if (Array.isArray(v)) v.forEach(x => walk(x, depth + 1));
    else if (v && typeof v === "object") Object.values(v).forEach(x => walk(x, depth + 1));
  };
  walk(value);
}
