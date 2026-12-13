'use strict';
const val=id=>{const x=Number(document.getElementById(id).value);return Number.isFinite(x)?x:0;};
const money=n=>n.toLocaleString('fr-FR',{style:'currency',currency:'EUR',maximumFractionDigits:2});
const percentage=n=>n.toLocaleString('fr-FR',{maximumFractionDigits:1})+' %';
function update(){const bfr=val('stocks')+val('creances')-val('dettes');const frng=val('capitaux')-val('immo');document.getElementById('bfrOut').textContent=money(bfr);document.getElementById('frngOut').textContent=money(frng);document.getElementById('tnOut').textContent=money(frng-bfr);const burn=val('runBurn');document.getElementById('runwayOut').textContent=burn>0?(val('runCash')/burn).toLocaleString('fr-FR',{maximumFractionDigits:1})+' mois':'Pas de consommation nette positive';const ca=val('ca');document.getElementById('grossOut').textContent=money(ca-val('cogs'));document.getElementById('grossRateOut').textContent=ca>0?percentage((ca-val('cogs'))/ca*100):'Non calculable';document.getElementById('opRateOut').textContent=ca>0?percentage(val('operating')/ca*100):'Non calculable';}
document.querySelectorAll('.calculator-layout input').forEach(x=>x.addEventListener('input',update));update();
