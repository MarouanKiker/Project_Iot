const mesures = JSON.parse(document.querySelector('#mesures').textContent);
const canvas = document.querySelector('canvas');
const metric = document.querySelector('#metric');
const etat = document.querySelector('#etat');
const dernier = mesures.at(-1);

function tracer() {
    const temp = metric.value === 'temperature';
    const valeurs = mesures.map(m => m[metric.value]);
    const points = valeurs.filter(v => v !== null);
    const texte = document.querySelector('#legende');
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = w * ratio;
    canvas.height = h * ratio;
    const ctx = canvas.getContext('2d');
    ctx.scale(ratio, ratio);
    if (!points.length) {
        texte.textContent = 'Aucune donnée disponible';
        return;
    }
    const bas = Math.floor(Math.min(...points, temp ? 2 : 100)) - 1;
    const haut = Math.ceil(Math.max(...points, temp ? 8 : 0)) + 1;
    const x = i => 40 + i * (w - 55) / Math.max(1, valeurs.length - 1);
    const y = v => 12 + (haut - v) * (h - 42) / (haut - bas);
    const style = getComputedStyle(canvas);
    if (temp) {
        ctx.fillStyle = '#11b98120';
        ctx.fillRect(40, y(8), w - 55, y(2) - y(8));
    }
    ctx.fillStyle = style.getPropertyValue('--muted');
    ctx.font = '12px Arial';
    for (let i = 0; i <= 4; i++) {
        const v = bas + i * (haut - bas) / 4;
        ctx.fillText(+v.toFixed(1), 2, y(v) + 4);
        ctx.strokeStyle = style.getPropertyValue('--line');
        ctx.beginPath(); ctx.moveTo(40, y(v)); ctx.lineTo(w - 15, y(v)); ctx.stroke();
    }
    const heure = m => new Date(m.date).toLocaleTimeString('fr-FR', {timeZone:'Africa/Casablanca'});
    ctx.fillText(heure(mesures[0]), 40, h - 4);
    ctx.fillText(heure(dernier), w - 62, h - 4);
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = style.getPropertyValue('--chart');
    valeurs.forEach((v,i) => {
        if (v === null) return;
        if (i && valeurs[i-1] !== null) {
            ctx.beginPath(); ctx.moveTo(x(i-1), y(valeurs[i-1])); ctx.lineTo(x(i), y(v)); ctx.stroke();
        }
        ctx.fillStyle = temp && (v < 2 || v > 8) ? '#ed5867' : ctx.strokeStyle;
        ctx.beginPath(); ctx.arc(x(i),y(v),3.5,0,2*Math.PI); ctx.fill();
    });
    texte.textContent = valeurs.length + ' relevé(s) · ' + (temp ? 'Zone verte entre 2 et 8 °C' : 'Humidité relative (%)');
}
metric.onchange = () => {sessionStorage.metric = metric.value; tracer()};
if (location.pathname === '/' && sessionStorage.metric) metric.value = sessionStorage.metric;
new ResizeObserver(tracer).observe(canvas);
new MutationObserver(tracer).observe(document.documentElement, {attributes:true});

// Seule la dernière mesure est interrogée entre deux mises à jour.
async function actualiser() {
    try {
        const r = await fetch('/latest/', {cache:'no-store'});
        if (r.redirected) return location.reload();
        if (r.status === 404) { if (dernier) location.reload(); return; }
        if (!r.ok) throw Error();
        const m = await r.json();
        if (m.id !== dernier?.id) return location.reload();
        const minutes = Math.floor((Date.now() - Date.parse(m.timestamp)) / 60000);
        etat.textContent = minutes < 1 ? 'Relevé à l’instant' : 'Dernier relevé il y a ' + minutes + ' min';
    } catch {
        etat.textContent = 'Connexion interrompue · données non actualisées';
    }
}
actualiser();
setInterval(actualiser, 20000);
