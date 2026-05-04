const PILLARS = [
  { key: 'leadership', label: 'Pillar 1: Government leadership & coordination' },
  { key: 'financing', label: 'Pillar 2: Financing' },
  { key: 'integration', label: 'Pillar 3: Integration' },
  { key: 'guidelines', label: 'Pillar 4: Guidelines & tools' },
  { key: 'capacity', label: 'Pillar 5: Capacity-building' },
  { key: 'delivery', label: 'Pillar 6: Service delivery' },
  { key: 'mel', label: 'Pillar 7: Monitoring, evaluation & learning' },
  { key: 'care', label: 'Pillar 8: Care for peer providers' },
];

const STAGES = [
  { v: 1, t: 'Stage 1 – Early / ad hoc' },
  { v: 2, t: 'Stage 2 – Emerging / defined' },
  { v: 3, t: 'Stage 3 – Established / consistent' },
  { v: 4, t: 'Stage 4 – Optimised / scaled' },
];

function stageSelect(id, value=2){
  const sel = document.createElement('select');
  sel.id = id;
  STAGES.forEach(s => {
    const o = document.createElement('option');
    o.value = s.v;
    o.textContent = s.t;
    if (String(s.v) === String(value)) o.selected = true;
    sel.appendChild(o);
  });
  return sel;
}

function pillarCard(p){
  const wrap = document.createElement('div');
  wrap.className = 'pillar';

  const title = document.createElement('div');
  title.className = 'title';
  title.textContent = p.label;

  const row = document.createElement('div');
  row.className = 'row';

  const curLabel = document.createElement('label');
  curLabel.textContent = 'Current stage';
  curLabel.appendChild(stageSelect(`cur_${p.key}`, 2));

  const tgtLabel = document.createElement('label');
  tgtLabel.textContent = 'Target stage';
  tgtLabel.appendChild(stageSelect(`tgt_${p.key}`, 3));

  row.appendChild(curLabel);
  row.appendChild(tgtLabel);

  const actions = document.createElement('label');
  actions.className = 'small';
  actions.textContent = 'Actions required';
  const ta = document.createElement('textarea');
  ta.id = `act_${p.key}`;
  ta.placeholder = 'Define actions to reach the target stage…';
  actions.appendChild(ta);

  const row2 = document.createElement('div');
  row2.className = 'row';

  const owner = document.createElement('label');
  owner.textContent = 'Owner';
  const oi = document.createElement('input');
  oi.id = `own_${p.key}`;
  oi.placeholder = 'e.g., MoH, NAC, IP';
  owner.appendChild(oi);

  const due = document.createElement('label');
  due.textContent = 'Due date';
  const di = document.createElement('input');
  di.id = `due_${p.key}`;
  di.placeholder = 'YYYY-MM-DD';
  due.appendChild(di);

  row2.appendChild(owner);
  row2.appendChild(due);

  wrap.appendChild(title);
  wrap.appendChild(row);
  wrap.appendChild(actions);
  wrap.appendChild(row2);
  return wrap;
}

function collect(){
  const pillars = {};
  for (const p of PILLARS) {
    pillars[p.key] = {
      current: Number(document.getElementById(`cur_${p.key}`).value),
      target: Number(document.getElementById(`tgt_${p.key}`).value),
      actions: document.getElementById(`act_${p.key}`).value,
      owner: document.getElementById(`own_${p.key}`).value,
      due: document.getElementById(`due_${p.key}`).value,
    };
  }
  return {
    country: document.getElementById('country').value,
    period: document.getElementById('period').value,
    crossCuttingRisks: document.getElementById('risks').value,
    notes: document.getElementById('notes').value,
    pillars,
  };
}

function downloadJSON(data){
  const blob = new Blob([JSON.stringify(data, null, 2)], {type:'application/json'});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `thrive95_staging_${(data.country||'country').replace(/\s+/g,'_')}.json`;
  a.click();
  URL.revokeObjectURL(url);
}

async function analyze(){
  const out = document.getElementById('output');
  out.textContent = 'Generating analysis…';
  const payload = collect();
  try {
    const res = await fetch('/api/analyze', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    out.textContent = data.analysis || '(No analysis returned)';
  } catch (e) {
    out.textContent = `Error calling /api/analyze.

${e}`;
  }
}

// Render pillar cards
const container = document.getElementById('pillars');
PILLARS.forEach(p => container.appendChild(pillarCard(p)));

// Bind actions
document.getElementById('analyze').addEventListener('click', analyze);
document.getElementById('export').addEventListener('click', () => downloadJSON(collect()));
