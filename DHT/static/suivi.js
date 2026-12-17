const $ = id => document.getElementById(id);
const chart = echarts.init($('graphe'), null, {width: 900, height: 325});
const dateFR = t => new Date(t).toLocaleString('fr-FR', {timeZone:'Africa/Casablanca'});
const nombre = n => n.toLocaleString('fr-FR', {maximumFractionDigits:2});
let mesures = [], visibles = [], cle = '', heures = 0, plage = null;
let unite, nom, couleur;

async function lire(url) {
    const r = await fetch(url, {cache:'no-store'});
    if (r.redirected || r.status === 403) location.reload();
    if (!r.ok) throw Error();
    return r;
}

async function charger() {
    const r = await lire('/list/');
    const json = await r.json();
    mesures = json.data.map(m => ({...m, temps:Date.parse(m.date)}));
}

function statistiques() {
    const {startValue, endValue} = chart.getOption().dataZoom[0];
    visibles = mesures.filter(m => m.temps >= startValue && m.temps <= endValue);
    const valeurs = visibles.map(m => m[cle]).filter(v => v !== null);
    $('csv').disabled = $('png').disabled = !visibles.length;
    if (!visibles.length) {
        $('stats').textContent = 'Aucun relevé sur cette période.';
        return;
    }
    const infos = [dateFR(visibles[0].temps) + ' → ' + dateFR(visibles.at(-1).temps),
        visibles.length + ' relevé(s)'];
    if (valeurs.length) {
        const moyenne = valeurs.reduce((s,v) => s+v,0) / valeurs.length;
        infos.push('Min. ' + nombre(valeurs.reduce((a,b)=>Math.min(a,b))) + unite,
            'Moy. ' + nombre(moyenne) + unite, 'Max. ' + nombre(valeurs.reduce((a,b)=>Math.max(a,b))) + unite);
    } else infos.push('Mesure indisponible');
    $('stats').textContent = infos.join('   ·   ');
}

function tracer() {
    if (!cle) return;
    const temp = cle === 'temperature';
    unite = temp ? ' °C' : ' %';
    nom = temp ? 'Température' : 'Humidité relative';
    couleur = temp ? '#2484de' : '#0ba99a';
    $('titre').textContent = nom + ' (' + unite.trim() + ')';
    const style = getComputedStyle($('panel'));
    const gris = style.getPropertyValue('--muted');
    const axe = {axisLabel:{color:gris},splitLine:{lineStyle:{color:style.getPropertyValue('--line')}}};
    const zoom = plage ? {startValue:plage[0],endValue:plage[1]} : {start:0,end:100};
    chart.resize({width:'auto', height:325});
    chart.setOption({
        animation:false, useUTC:true, color:[couleur],
        grid:{left:48,right:24,top:25,bottom:82},
        tooltip:{trigger:'axis',confine:true,formatter:items=>{
            const [t,v] = items[0].data;
            return dateFR(t) + '<br>' + nom + ' : ' + (v === null ? 'Indisponible' : nombre(v)+unite);
        }},
        toolbox:{show:true,top:-100,feature:{dataZoom:{yAxisIndex:'none'}}},
        xAxis:{...axe,type:'time',axisLabel:{color:gris,hideOverlap:true,
            formatter:t=>dateFR(t).slice(0,5)+'\n'+dateFR(t).slice(-8)}},
        yAxis:{...axe,type:'value',scale:true,
            min:r=>temp ? Math.min(1,Math.floor(r.min)-1) : Math.floor(r.min)-1,
            max:r=>temp ? Math.max(9,Math.ceil(r.max)+1) : Math.ceil(r.max)+1},
        dataZoom:[{type:'slider',...zoom,bottom:8,height:28,textStyle:{color:gris},
            labelFormatter:dateFR,showDetail:false},{type:'inside',xAxisIndex:0,...zoom}],
        series:[{name:nom,type:'line',data:mesures.map(m=>[m.temps,m[cle]]),
            symbol:'circle',symbolSize:6,showSymbol:mesures.length<100,lineStyle:{width:2.5},
            areaStyle:{opacity:0.08},markArea:temp ? {silent:true,itemStyle:{color:'#16b98120'},
                data:[[{yAxis:2},{yAxis:8}]]} : undefined,
            markLine:temp ? {silent:true,symbol:'none',lineStyle:{color:'#18a57c'},
                label:{position:'insideEndTop',formatter:'{c} °C'},data:[{yAxis:2},{yAxis:8}]} : undefined}]
    },true);
    selection(false);
    statistiques();
}

function selection(active) {
    $('zone').setAttribute('aria-pressed',active);
    chart.dispatchAction({type:'takeGlobalCursor',key:'dataZoomSelect',dataZoomSelectActive:active});
}
$('zone').onclick = () => selection($('zone').getAttribute('aria-pressed') !== 'true');
chart.on('datazoom', () => {
    const z = chart.getOption().dataZoom[0];
    plage = z.start === 0 && z.end === 100 ? null : [z.startValue,z.endValue];
    heures = 0;
    marquerPeriode();
    statistiques();
    if ($('zone').getAttribute('aria-pressed') === 'true') selection(false);
});

function marquerPeriode() {
    document.querySelectorAll('[data-hours]').forEach(b =>
        b.setAttribute('aria-pressed', +b.dataset.hours === heures && (heures > 0 || !plage)));
}
function periode(h) {
    heures = h;
    const fin = mesures.at(-1)?.temps;
    plage = h && fin ? [fin - h*3600000,fin] : null;
    marquerPeriode();
    tracer();
}
$('periodes').onclick = e => {if (e.target.dataset.hours) periode(+e.target.dataset.hours)};
$('reset').onclick = () => periode(0);

function activer() {
    document.querySelectorAll('.metric').forEach(b=>b.setAttribute('aria-expanded',b.dataset.key===cle));
    $('panel').hidden = !cle;
}
async function ouvrir(key) {
    cle = key === cle ? '' : key;
    activer();
    if (!cle) return;
    try {
        if (!mesures.length) await charger();
        marquerPeriode();
        tracer();
    } catch { $('stats').textContent = 'Chargement impossible. Réessayez.' }
}
document.addEventListener('click', e=>{
    const carte = e.target.closest('.metric');
    if (carte) ouvrir(carte.dataset.key);
});
$('fermer').onclick = () => ouvrir(cle);
new ResizeObserver(()=>{if(cle) chart.resize()}).observe($('graphe'));
new MutationObserver(tracer).observe(document.documentElement,{attributes:true});
if (location.pathname === '/graph_temp/') ouvrir('temperature');
if (location.pathname === '/graph_hum/') ouvrir('humidity');

function telecharger(url,ext) {
    const a = document.createElement('a');
    a.download = 'ColdChain-'+cle+'.'+ext;
    a.href = url;
    a.click();
}
$('csv').onclick = () => {
    const lignes = visibles.map(m=>dateFR(m.temps)+';'+(m[cle]===null?'':String(m[cle]).replace('.',',')));
    lignes.unshift('Date (Casablanca);'+nom+' ('+unite.trim()+')');
    const url = URL.createObjectURL(new Blob(['\uFEFF'+lignes.join('\r\n')],{type:'text/csv;charset=utf-8'}));
    telecharger(url,'csv');
    setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$('png').onclick = () => telecharger(chart.getDataURL({pixelRatio:2,excludeComponents:['dataZoom','toolbox'],
    backgroundColor:getComputedStyle($('panel')).backgroundColor}),'png');

async function actualiser() {
    if (document.hidden) return;
    try {
        if (!$('cards').dataset.id) {
            const r = await fetch('/latest/');
            if (r.status===404) return; if (!r.ok) throw Error();
            return location.reload();
        }
        const m = await (await lire('/latest/')).json();
        if (String(m.id) !== $('cards').dataset.id) {
            const html = await (await lire('/')).text();
            const page = new DOMParser().parseFromString(html,'text/html');
            if (cle) await charger(); else mesures = [];
            for (const id of ['cards','historique']) $(id).replaceWith(page.getElementById(id));
            activer();
            if (cle) heures ? periode(heures) : tracer();
        }
        const minutes = Math.floor((Date.now()-Date.parse(m.timestamp))/60000);
        $('etat').textContent = minutes < 1 ? 'Relevé à l’instant' : 'Dernier relevé il y a '+minutes+' min';
    } catch { $('etat').textContent = 'Connexion interrompue · données non actualisées' }
}
actualiser();
setInterval(actualiser,20000);
