export function simulationPoints(hours,key,maximum){
 if(!Array.isArray(hours)||!hours.length||!(maximum>0))return '';
 return hours.map((r,i)=>{const v=Number(r[key]);if(!Number.isFinite(v)||v<0)throw new Error('Invalid simulation output');return `${(36+(hours.length===1?0:i*780/(hours.length-1))).toFixed(1)},${(210-v/maximum*195).toFixed(1)}`}).join(' ')
}
export function formatEnergy(t){return `${t.generation_mwhth.toFixed(2)} MWhth generated · ${t.unserved_mwhth.toFixed(2)} MWhth unserved · ${t.curtailed_mwhth.toFixed(2)} MWhth curtailed`}
