// Portable CI contract check: uses the actual captured table and production helper.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {extractGroundedQuarterly, rejectUnsupportedNumbers} from '../apps/api/src/lib/grounded-quarterly.ts';
const markdown=readFileSync(new URL('../apps/api/src/lib/__fixtures__/screener-quarterly-captured.md',import.meta.url),'utf8');
const properties={latestQuarter:{type:'string'},latestSales:{type:'number'},latestNetProfit:{type:'number'},previousQuarter:{type:'string'},previousSales:{type:'number'},previousNetProfit:{type:'number'}};
const schema={type:'object',properties,required:Object.keys(properties),additionalProperties:false};
const result=extractGroundedQuarterly(markdown,'Latest two consolidated quarters sales and net profit',schema);
assert.deepEqual(result.extract,{latestQuarter:'Sep 2026',latestSales:21794,latestNetProfit:411,previousQuarter:'Jun 2026',previousSales:15548,previousNetProfit:718});
assert.equal(result.grounding.fields.length,6);
assert.throws(()=>extractGroundedQuarterly('No financial table','Latest two quarters sales',schema));
assert.throws(()=>rejectUnsupportedNumbers({value:99999},'Value 42'));
console.log('Captured financial table: six exact facts grounded; missing and unsupported values rejected');
