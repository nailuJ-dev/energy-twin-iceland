/** Small pure formatting/validation helpers used by the P0.4 report UI. */
export function money(value, currency='ISK') {
 if (typeof value!=='number' || !Number.isFinite(value)) return 'Not available';
 return `${value.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})} ${currency}`;
}
export function finiteMetric(value, unit='MWhth') {
 return typeof value==='number' && Number.isFinite(value) ? `${value.toFixed(2)} ${unit}` : 'Not available';
}
export function trustworthySavings(result) {
 if (!result || result.status!=='optimal' || result.reference?.comparable!==true) return null;
 const saving=result.reference.cost_saving;
 return typeof saving==='number' && Number.isFinite(saving) ? saving : null;
}
export function outputHours(result) {
 if (!result) return [];
 return result.status==='optimal' ? result.hours||[] : result.diagnostic?.hours||[];
}
export function isDiagnosticsOnly(result) { return result?.status==='infeasible'; }
