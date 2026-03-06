async function init(){
  const data = await fetch('/api/analytics').then(r=>r.json());
  new Chart(document.getElementById('makeChart'), {
    type:'bar',
    data:{labels:data.make_breakdown.map(x=>x.make),datasets:[{label:'Vehicles by make',data:data.make_breakdown.map(x=>x.count),backgroundColor:'#22d3ee'}]},
    options:{plugins:{legend:{display:false}}}
  });
  new Chart(document.getElementById('summaryChart'), {
    type:'doughnut',
    data:{labels:['Worth Saving','Roadworthy','Donor','Beyond Repair'],datasets:[{data:[data.dashboard.worth_saving,data.dashboard.roadworthy,data.dashboard.donor,data.dashboard.beyond],backgroundColor:['#34d399','#60a5fa','#f59e0b','#fb7185']}]}
  });
  document.getElementById('activity').innerHTML = '<h3 class="font-semibold mb-3">Recent Activity</h3>' + data.activity.map(a=>`<div class="py-2 border-b border-slate-800">${a.created_at} · ${a.action} · ${a.details||''}</div>`).join('');
}
init();
