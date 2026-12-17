// The two classroom clients agree on their first focus without changing which radios are measured.
export function initialProject(ids, classroom) {
  if (classroom && ids.includes('A03')) return 'A03';
  return ids.includes('T01')?'T01':ids[0]??'';
}

export function briefingSettings(settings) {
  if (!settings.survey_confirmed || !settings.classroom_layout)
    throw new Error('請先載入並確認教室 V4 座標。');
  if (/\[coop:/i.test(settings.model_note))
    throw new Error('請先在座標設定確認單機模式，避免改動共同輪次。');
  return {...settings, sampling_mode:'fixed', duration_s:6, settle_s:1, skip_end_s:0, min_valid_seconds:4};
}

export function stationProgress(state, target) {
  const chosen = new Map();
  for (const visit of state.visits) {
    if (visit.status==='complete') chosen.set(visit.point_id, visit);
  }
  const valid=new Set(),short=new Set();
  for(const [id,visit] of chosen) {
    const seconds=visit.valid_seconds_by_device?.[target]??0;
    (seconds>=state.settings.min_valid_seconds?valid:short).add(id);
  }
  const first=state.visits[0],last=state.visits.at(-1);
  const end=state.sampling||chosen.size<12?state.timestamp:last?.end_utc??state.timestamp;
  const elapsed=first?Math.max(0,Math.floor(end-first.start_utc)):0;
  const next=state.settings.points.find(p=>!chosen.has(p.id))?.id??[...short][0]??null;
  return {valid,short,next,elapsed};
}
