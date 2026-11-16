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

const converted=extractGroundedQuarterly(markdown,'Latest two consolidated quarters sales and net profit. Convert crore into rupees.',schema);
assert.deepEqual(converted.extract,{latestQuarter:'Sep 2026',latestSales:217940000000,latestNetProfit:4110000000,previousQuarter:'Jun 2026',previousSales:155480000000,previousNetProfit:7180000000});
assert.equal(converted.grounding.status,'row-column-and-unit-verified');
for(const field of converted.grounding.fields.filter(field=>typeof field.value==='number')){
 assert.equal(field.sourceUnit,'INR_crore');assert.equal(field.outputUnit,'INR_rupee');
 assert.deepEqual(field.conversion,{operation:'multiply',factor:10000000,exact:true});
 assert.equal(BigInt(field.sourceValue)*10000000n,BigInt(field.value));
}
assert.throws(()=>extractGroundedQuarterly(markdown,'Latest two consolidated quarters sales and net profit. Multiply all amounts by 3.',schema));
assert.throws(()=>extractGroundedQuarterly(markdown.replace('21,794','900,719,926'),'Latest two consolidated quarters sales and net profit. Convert crore into rupees.',schema));
console.log('Financial unit contract: source cells and exact crore-to-rupee transformations verified; unsupported arithmetic/unsafe range rejected');

assert.throws(()=>extractGroundedQuarterly(markdown.replace(/Rs\./g,"PKR Rs."),"Latest two consolidated quarters sales and net profit. Convert crore into rupees.",schema));
assert.throws(()=>extractGroundedQuarterly(markdown,"Latest two consolidated quarters sales and net profit in PKR rupees.",schema));
