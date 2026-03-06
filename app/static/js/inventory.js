const grid = document.getElementById('inventoryGrid');
const search = document.getElementById('search');
const bestUse = document.getElementById('bestUse');

async function load() {
  const params = new URLSearchParams({q: search.value, best_use: bestUse.value});
  const rows = await fetch(`/api/vehicles?${params}`).then(r => r.json());
  grid.innerHTML = rows.map(v => `
    <article class="glass rounded-2xl p-4 card-animate">
      <a href="/vehicles/${v.id}" class="text-lg font-semibold">${v.internal_id} · ${v.make} ${v.model}</a>
      <div class="mt-2 text-sm text-slate-300">${v.year || ''} · ${v.yard_zone || ''} · ${v.indoors_outdoors || ''}</div>
      <div class="mt-3 flex gap-2 text-xs">
        <span class="chip">${v.best_use}</span>
        <span class="chip">priority ${v.priority}</span>
        <span class="chip">rust ${v.rust_severity || '-'}</span>
      </div>
    </article>`).join('');
}
search.addEventListener('input', load);
bestUse.addEventListener('change', load);
load();
