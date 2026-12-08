export const MAX_CSV_BYTES = 1_600_000;
export const CSV_HEADERS = 'timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth';
export const metrics = {
  demand_avg_mwth: {label:'Average demand',unit:'MWth'},
  production_avg_mwth: {label:'Average production',unit:'MWth'},
  temperature_avg_c: {label:'Average ambient temperature',unit:'°C'},
  price_avg_per_mwhth: {label:'Average price',unit:'/MWhth'}
};
export function validateCsvFile(file) {
  if (!file) throw new Error('Choose a CSV file');
  if (!file.name.toLowerCase().endsWith('.csv')) throw new Error('Only CSV files are supported');
  if (!file.size || file.size > MAX_CSV_BYTES) throw new Error('CSV must be 1–1,600,000 bytes');
}
export function safePositiveInteger(value,{min,max}={min:0,max:Number.MAX_SAFE_INTEGER}) {
  if (!/^\d+$/.test(String(value)) || !Number.isSafeInteger(Number(value)) || Number(value)<min || Number(value)>max)
    throw new Error(`Expected an integer from ${min} to ${max}`);
  return Number(value);
}
export function summarizeDataset(dataset) {
  if (!dataset) return 'No dataset selected';
  return `${dataset.sample_count} observed hourly rows; ${dataset.gap_hours} missing hours; ${dataset.outlier_count} flagged rows`;
}
export function chartPoints(days,key, width=800,height=240) {
  if (!days?.length) return '';
  const values=days.map(d=>Number(d[key])).filter(Number.isFinite);
  if (values.length!==days.length) return '';
  const min=Math.min(...values), max=Math.max(...values);
  const range=Math.max(max-min,1e-9);
  return values.map((value,i)=>`${(i/(Math.max(values.length-1,1))*width).toFixed(2)},${((1-(value-min)/range)*height).toFixed(2)}`).join(' ');
}
