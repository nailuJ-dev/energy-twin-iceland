/** P0.6 same-origin, read-only snapshot report links. */
export function reportUrls(studyId, runId) {
 if (typeof studyId !== 'string' || !studyId || typeof runId !== 'string' || !runId) throw new Error('Run and study identifiers required');
 const prefix = `/api/v1/studies/${encodeURIComponent(studyId)}/scenarios/${encodeURIComponent(runId)}`;
 return {html: `${prefix}/report.html`, pdf: `${prefix}/report.pdf`, csv: `${prefix}/report.csv`,
  manifest: `${prefix}/report-manifest.json`, raw: `${prefix}/export`};
}
