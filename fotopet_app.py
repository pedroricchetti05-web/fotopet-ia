"""
FotoPet IA — App Web PWA com Presets
PetsMark © 2026
"""
 
import os, io, base64, uuid, json
from flask import Flask, request, jsonify, render_template_string, send_file
from PIL import Image, ImageDraw
from fotopet_engine import enhance_pet_photo, PRESETS
 
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
 
UPLOAD_FOLDER = "/tmp/fotopet_uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
 
MANIFEST = {
    "name": "FotoPet IA",
    "short_name": "FotoPet",
    "description": "Aprimoramento inteligente de fotos de pets — by PetsMark",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#0D1117",
    "theme_color": "#00A878",
    "orientation": "portrait",
    "icons": [
        {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}
    ]
}
 
SW_JS = """
const CACHE = 'fotopet-v2';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(['/'])));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
"""
 
HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="FotoPet IA">
<meta name="theme-color" content="#00A878">
<link rel="manifest" href="/manifest.json">
<link rel="apple-touch-icon" href="/icon-192.png">
<title>FotoPet IA — PetsMark</title>
<style>
:root {
  --green:#00A878; --green2:#00C896; --dark:#0D1117; --card:#161B22;
  --border:rgba(255,255,255,0.08); --text:#E6EDF3; --muted:#8B949E; --radius:16px;
  --safe-top:env(safe-area-inset-top,0px); --safe-bottom:env(safe-area-inset-bottom,0px);
}
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent;}
html,body{height:100%;background:var(--dark);color:var(--text);
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;}
body{display:flex;flex-direction:column;min-height:100vh;
  padding-top:var(--safe-top);padding-bottom:var(--safe-bottom);}
 
/* HEADER */
header{display:flex;align-items:center;justify-content:space-between;
  padding:14px 20px;border-bottom:1px solid var(--border);
  background:rgba(13,17,23,0.97);position:sticky;top:0;z-index:99;
  backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);}
.logo{display:flex;align-items:center;gap:10px;}
.logo-icon{width:36px;height:36px;background:linear-gradient(135deg,var(--green),var(--green2));
  border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:20px;}
.logo-name{font-size:17px;font-weight:700;letter-spacing:-0.3px;}
.logo-by{font-size:10px;color:var(--muted);letter-spacing:0.5px;text-transform:uppercase;}
.badge{background:rgba(0,168,120,0.15);color:var(--green2);font-size:11px;font-weight:600;
  padding:4px 10px;border-radius:20px;border:1px solid rgba(0,200,150,0.2);}
 
main{flex:1;max-width:520px;width:100%;margin:0 auto;padding:24px 16px 32px;}
 
/* HERO */
.hero{text-align:center;margin-bottom:24px;}
.hero h1{font-size:28px;font-weight:800;letter-spacing:-0.8px;line-height:1.2;margin-bottom:8px;}
.hero h1 span{background:linear-gradient(90deg,var(--green),var(--green2));
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.hero p{color:var(--muted);font-size:15px;line-height:1.6;}
 
/* SELETOR DE PRESETS */
.preset-section{margin-bottom:20px;}
.preset-label{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;
  font-weight:600;margin-bottom:10px;}
.presets{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;}
.preset-btn{
  background:var(--card);border:1.5px solid var(--border);border-radius:12px;
  padding:12px 6px;text-align:center;cursor:pointer;transition:all 0.15s;
  display:flex;flex-direction:column;align-items:center;gap:5px;
}
.preset-btn:active{transform:scale(0.96);}
.preset-btn.active{border-color:var(--green);background:rgba(0,168,120,0.1);}
.preset-icon{font-size:22px;line-height:1;}
.preset-name{font-size:12px;font-weight:600;color:var(--text);}
.preset-desc{font-size:10px;color:var(--muted);line-height:1.3;}
 
/* DROP */
.drop-card{background:var(--card);border:2px dashed rgba(0,168,120,0.3);
  border-radius:var(--radius);padding:44px 20px;text-align:center;cursor:pointer;
  transition:border-color 0.2s,background 0.2s;position:relative;}
.drop-card:active,.drop-card.drag-over{border-color:var(--green);background:rgba(0,168,120,0.06);}
.drop-icon{font-size:48px;margin-bottom:12px;}
.drop-card h2{font-size:18px;font-weight:700;margin-bottom:6px;}
.drop-card p{color:var(--muted);font-size:14px;line-height:1.5;}
.tap-hint{font-size:12px;color:var(--green2);margin-top:10px;}
#file-input{position:absolute;inset:0;opacity:0;cursor:pointer;width:100%;height:100%;}
 
/* PROCESSING */
.processing{display:none;text-align:center;padding:40px 20px;
  background:var(--card);border-radius:var(--radius);border:1px solid var(--border);}
.spinner{width:52px;height:52px;margin:0 auto 18px;
  border:3px solid rgba(0,168,120,0.2);border-top-color:var(--green);
  border-radius:50%;animation:spin 0.8s linear infinite;}
@keyframes spin{to{transform:rotate(360deg);}}
.processing h3{font-size:18px;margin-bottom:6px;}
.processing p{color:var(--muted);font-size:14px;}
.progress-bar-wrap{background:rgba(255,255,255,0.07);border-radius:6px;height:4px;margin-top:18px;overflow:hidden;}
.progress-bar{height:100%;background:linear-gradient(90deg,var(--green),var(--green2));
  border-radius:6px;width:0;transition:width 0.5s ease;}
.preset-badge{display:inline-block;margin-top:10px;background:rgba(0,168,120,0.15);
  color:var(--green2);font-size:12px;font-weight:600;padding:4px 14px;
  border-radius:20px;border:1px solid rgba(0,200,150,0.2);}
 
/* RESULTADO */
.result{display:none;}
.result-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;}
.result-top h2{font-size:20px;font-weight:700;}
.tag-ok{background:rgba(0,168,120,0.15);color:var(--green2);font-size:11px;font-weight:600;
  padding:4px 12px;border-radius:20px;border:1px solid rgba(0,200,150,0.2);}
 
/* SLIDER ANTES/DEPOIS */
.compare-wrap{position:relative;border-radius:var(--radius);overflow:hidden;
  user-select:none;cursor:col-resize;touch-action:none;margin-bottom:8px;}
.compare-wrap img{width:100%;display:block;max-height:460px;object-fit:cover;}
.after-clip{position:absolute;top:0;left:50%;right:0;bottom:0;overflow:hidden;}
.after-clip img{position:absolute;top:0;right:0;width:100%;height:100%;object-fit:cover;object-position:right;}
.divider-line{position:absolute;top:0;bottom:0;left:50%;width:2px;
  background:rgba(255,255,255,0.9);transform:translateX(-50%);pointer-events:none;}
.divider-btn{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);
  width:38px;height:38px;border-radius:50%;background:#fff;display:flex;
  align-items:center;justify-content:center;font-size:15px;
  box-shadow:0 2px 10px rgba(0,0,0,0.4);pointer-events:none;}
.label-before,.label-after{position:absolute;bottom:12px;font-size:11px;font-weight:700;
  padding:4px 10px;border-radius:20px;backdrop-filter:blur(6px);}
.label-before{left:12px;background:rgba(0,0,0,0.55);color:#fff;}
.label-after{right:12px;background:rgba(0,168,120,0.85);color:#fff;}
.compare-hint{text-align:center;font-size:12px;color:var(--muted);margin-bottom:16px;}
 
/* NOVO: botões de preset no resultado */
.retry-presets{margin-bottom:16px;}
.retry-label{font-size:11px;color:var(--muted);text-transform:uppercase;
  letter-spacing:0.8px;font-weight:600;margin-bottom:8px;}
.retry-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;}
.retry-btn{background:var(--card);border:1px solid var(--border);border-radius:10px;
  padding:8px 4px;text-align:center;cursor:pointer;font-size:11px;color:var(--muted);
  transition:all 0.15s;}
.retry-btn:active{transform:scale(0.96);}
.retry-btn.active{border-color:var(--green);color:var(--green2);background:rgba(0,168,120,0.08);}
.retry-btn span{display:block;font-size:18px;margin-bottom:3px;}
 
/* MÉTRICAS */
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:16px;}
.metric{background:rgba(0,168,120,0.08);border:1px solid rgba(0,168,120,0.15);
  border-radius:10px;padding:12px 6px;text-align:center;}
.metric-val{font-size:17px;font-weight:800;color:var(--green2);}
.metric-lbl{font-size:10px;color:var(--muted);margin-top:2px;}
 
/* BOTÕES */
.actions{display:flex;gap:10px;}
.btn{flex:1;padding:15px 12px;border-radius:12px;border:none;font-size:15px;
  font-weight:600;cursor:pointer;transition:opacity 0.15s,transform 0.1s;text-align:center;}
.btn:active{transform:scale(0.97);}
.btn-primary{background:linear-gradient(135deg,var(--green),var(--green2));color:#fff;}
.btn-secondary{background:rgba(255,255,255,0.07);color:var(--text);border:1px solid var(--border);}
 
footer{text-align:center;color:var(--muted);font-size:12px;padding:20px 16px 10px;
  border-top:1px solid var(--border);}
footer strong{color:var(--green2);}
</style>
</head>
<body>
 
<header>
  <div class="logo">
    <div class="logo-icon">🐾</div>
    <div>
      <div class="logo-name">FotoPet IA</div>
      <div class="logo-by">by PetsMark</div>
    </div>
  </div>
  <span class="badge">✦ IA Ativa</span>
</header>
 
<main>
  <div class="hero">
    <h1>Fotos de pets<br><span>incríveis</span> em segundos</h1>
    <p>Escolha o estilo e envie a foto.</p>
  </div>
 
  <!-- SELETOR DE PRESET -->
  <div class="preset-section">
    <div class="preset-label">Escolha o estilo</div>
    <div class="presets">
      <div class="preset-btn active" data-preset="animada" onclick="selectPreset('animada',this)">
        <div class="preset-icon">🎨</div>
        <div class="preset-name">Animada</div>
        <div class="preset-desc">Cores vivas e quente</div>
      </div>
      <div class="preset-btn" data-preset="nitida" onclick="selectPreset('nitida',this)">
        <div class="preset-icon">🔬</div>
        <div class="preset-name">Nítida</div>
        <div class="preset-desc">Máxima definição</div>
      </div>
      <div class="preset-btn" data-preset="dramatica" onclick="selectPreset('dramatica',this)">
        <div class="preset-icon">🎬</div>
        <div class="preset-name">Dramática</div>
        <div class="preset-desc">Contraste cinema</div>
      </div>
      <div class="preset-btn" data-preset="natural" onclick="selectPreset('natural',this)">
        <div class="preset-icon">🌿</div>
        <div class="preset-name">Natural</div>
        <div class="preset-desc">Sutil e real</div>
      </div>
    </div>
  </div>
 
  <!-- DROP ZONE -->
  <div class="drop-card" id="drop-zone">
    <input type="file" id="file-input" accept="image/jpeg,image/png,image/webp" capture="environment">
    <div class="drop-icon">📸</div>
    <h2>Toque para enviar foto</h2>
    <p>Ou arraste aqui · JPG · PNG · WEBP</p>
    <div class="tap-hint">✦ Câmera ou galeria</div>
  </div>
 
  <!-- PROCESSANDO -->
  <div class="processing" id="processing">
    <div class="spinner"></div>
    <h3>Aprimorando a foto...</h3>
    <p id="step-text">Analisando a imagem</p>
    <div class="progress-bar-wrap"><div class="progress-bar" id="pbar"></div></div>
    <div><span class="preset-badge" id="proc-preset-badge">Animada</span></div>
  </div>
 
  <!-- RESULTADO -->
  <div class="result" id="result">
    <div class="result-top">
      <h2>Resultado</h2>
      <span class="tag-ok" id="result-badge">✓ Animada</span>
    </div>
 
    <!-- SLIDER -->
    <div class="compare-wrap" id="compare-wrap">
      <img id="img-before" src="" alt="Antes">
      <div class="after-clip" id="after-clip">
        <img id="img-after" src="" alt="Depois">
      </div>
      <div class="divider-line" id="divider">
        <div class="divider-btn">⇔</div>
      </div>
      <span class="label-before">Antes</span>
      <span class="label-after" id="label-after">✦ Animada</span>
    </div>
    <p class="compare-hint">← Arraste para comparar →</p>
 
    <!-- TENTAR OUTRO ESTILO -->
    <div class="retry-presets">
      <div class="retry-label">Tentar outro estilo</div>
      <div class="retry-grid">
        <div class="retry-btn active" id="rb-animada" onclick="retryPreset('animada')">
          <span>🎨</span>Animada
        </div>
        <div class="retry-btn" id="rb-nitida" onclick="retryPreset('nitida')">
          <span>🔬</span>Nítida
        </div>
        <div class="retry-btn" id="rb-dramatica" onclick="retryPreset('dramatica')">
          <span>🎬</span>Dramática
        </div>
        <div class="retry-btn" id="rb-natural" onclick="retryPreset('natural')">
          <span>🌿</span>Natural
        </div>
      </div>
    </div>
 
    <div class="metrics" id="metrics-grid">
      <div class="metric"><div class="metric-val" id="m1">+160%</div><div class="metric-lbl">Nitidez</div></div>
      <div class="metric"><div class="metric-val" id="m2">+50%</div><div class="metric-lbl">Saturação</div></div>
      <div class="metric"><div class="metric-val" id="m3">+22%</div><div class="metric-lbl">Contraste</div></div>
      <div class="metric"><div class="metric-val" id="m4">+10%</div><div class="metric-lbl">Brilho</div></div>
    </div>
 
    <div class="actions">
      <button class="btn btn-primary" id="btn-download">⬇ Baixar foto</button>
      <button class="btn btn-secondary" id="btn-new">Nova foto</button>
    </div>
  </div>
</main>
 
<footer>
  <strong>FotoPet IA</strong> · by PetsMark · Todos os direitos reservados
</footer>
 
<script>
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(()=>{});
 
// ── ESTADO ──────────────────────────────────────────────
let currentPreset = 'animada';
let currentFile = null;
let downloadHref = '';
 
const PRESET_META = {
  animada:   { label:'Animada',  m:['160%','50%','22%','10%'] },
  nitida:    { label:'Nítida',   m:['220%','15%','18%', '5%'] },
  dramatica: { label:'Dramática',m:['200%','25%','40%', '-2%'] },
  natural:   { label:'Natural',  m:['120%','12%','10%',  '4%'] },
};
 
// ── PRESET ──────────────────────────────────────────────
function selectPreset(id, el) {
  currentPreset = id;
  document.querySelectorAll('.preset-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
}
 
// ── PROCESS ─────────────────────────────────────────────
const STEPS = [
  'Analisando a imagem...',
  'Aplicando nitidez ao pelo...',
  'Ajustando cores...',
  'Reforçando contraste...',
  'Finalizando...'
];
 
function processFile(file, preset) {
  if (!file || !file.type.startsWith('image/')) return;
  currentFile = file;
 
  const reader = new FileReader();
  reader.onload = e => { document.getElementById('img-before').src = e.target.result; };
  reader.readAsDataURL(file);
 
  document.getElementById('drop-zone').style.display = 'none';
  document.querySelector('.preset-section').style.display = 'none';
  document.querySelector('.hero').style.display = 'none';
  document.getElementById('processing').style.display = 'block';
  document.getElementById('result').style.display = 'none';
  document.getElementById('proc-preset-badge').textContent = PRESET_META[preset].label;
 
  let step = 0;
  document.getElementById('step-text').textContent = STEPS[0];
  document.getElementById('pbar').style.width = '10%';
  const iv = setInterval(() => {
    step++;
    if (step < STEPS.length) {
      document.getElementById('step-text').textContent = STEPS[step];
      document.getElementById('pbar').style.width = (10 + step * 18) + '%';
    }
  }, 700);
 
  const fd = new FormData();
  fd.append('photo', file);
  fd.append('preset', preset);
 
  fetch('/enhance', { method:'POST', body:fd })
    .then(r => r.json())
    .then(data => {
      clearInterval(iv);
      document.getElementById('pbar').style.width = '100%';
      if (data.error) { alert('Erro: ' + data.error); resetUI(); return; }
      setTimeout(() => {
        const src = 'data:image/jpeg;base64,' + data.result_b64;
        document.getElementById('img-after').src = src;
        downloadHref = src;
        updateResultUI(preset);
        document.getElementById('processing').style.display = 'none';
        document.getElementById('result').style.display = 'block';
        initSlider();
      }, 300);
    })
    .catch(err => { clearInterval(iv); alert('Erro: ' + err); resetUI(); });
}
 
function updateResultUI(preset) {
  const meta = PRESET_META[preset];
  document.getElementById('result-badge').textContent = '✓ ' + meta.label;
  document.getElementById('label-after').textContent = '✦ ' + meta.label;
  document.getElementById('m1').textContent = '+' + meta.m[0];
  document.getElementById('m2').textContent = '+' + meta.m[1];
  document.getElementById('m3').textContent = '+' + meta.m[2];
  document.getElementById('m4').textContent = (meta.m[3].startsWith('-') ? '' : '+') + meta.m[3];
  // retry buttons
  document.querySelectorAll('.retry-btn').forEach(b => b.classList.remove('active'));
  const rb = document.getElementById('rb-' + preset);
  if (rb) rb.classList.add('active');
}
 
function retryPreset(preset) {
  if (!currentFile) return;
  currentPreset = preset;
  document.getElementById('processing').style.display = 'block';
  document.getElementById('result').style.display = 'none';
  document.getElementById('pbar').style.width = '0';
  processFile(currentFile, preset);
}
 
function resetUI() {
  document.getElementById('drop-zone').style.display = 'block';
  document.querySelector('.preset-section').style.display = 'block';
  document.querySelector('.hero').style.display = 'block';
  document.getElementById('processing').style.display = 'none';
  document.getElementById('result').style.display = 'none';
  document.getElementById('file-input').value = '';
  document.getElementById('pbar').style.width = '0';
  currentFile = null;
}
 
// ── SLIDER ──────────────────────────────────────────────
function initSlider() {
  const wrap = document.getElementById('compare-wrap');
  const clip = document.getElementById('after-clip');
  const div  = document.getElementById('divider');
 
  function setPos(clientX) {
    const rect = wrap.getBoundingClientRect();
    let pct = Math.max(0.02, Math.min(0.98, (clientX - rect.left) / rect.width));
    clip.style.left = (pct * 100) + '%';
    div.style.left  = (pct * 100) + '%';
  }
 
  clip.style.left = '50%';
  div.style.left  = '50%';
 
  wrap.addEventListener('mousemove',  e => { if (e.buttons === 1) setPos(e.clientX); });
  wrap.addEventListener('mousedown',  e => setPos(e.clientX));
  wrap.addEventListener('touchmove',  e => { e.preventDefault(); setPos(e.touches[0].clientX); }, {passive:false});
  wrap.addEventListener('touchstart', e => setPos(e.touches[0].clientX), {passive:true});
}
 
// ── EVENTOS ─────────────────────────────────────────────
const drop = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
 
drop.addEventListener('dragover', e => { e.preventDefault(); drop.classList.add('drag-over'); });
drop.addEventListener('dragleave', () => drop.classList.remove('drag-over'));
drop.addEventListener('drop', e => {
  e.preventDefault(); drop.classList.remove('drag-over');
  processFile(e.dataTransfer.files[0], currentPreset);
});
fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) processFile(fileInput.files[0], currentPreset);
});
document.getElementById('btn-new').addEventListener('click', resetUI);
document.getElementById('btn-download').addEventListener('click', () => {
  const a = document.createElement('a');
  a.href = downloadHref;
  a.download = 'fotopet_ia.jpg';
  a.click();
});
</script>
</body>
</html>"""
 
 
@app.route("/")
def index():
    return render_template_string(HTML)
 
@app.route("/manifest.json")
def manifest():
    return app.response_class(response=json.dumps(MANIFEST), status=200, mimetype="application/json")
 
@app.route("/sw.js")
def service_worker():
    return app.response_class(response=SW_JS, status=200, mimetype="application/javascript")
 
@app.route("/icon-192.png")
@app.route("/icon-512.png")
def icon():
    size = 512 if "512" in request.path else 192
    img = Image.new("RGB", (size, size), (0, 168, 120))
    d = ImageDraw.Draw(img)
    s = size // 8
    cx, cy = size // 2, size // 2
    d.ellipse([cx-s*2, cy-s//2, cx+s*2, cy+s*3], fill=(255,255,255))
    for ox, oy in [(-int(s*1.5),-s*2), (-s//2,-int(s*2.3)), (s//2,-int(s*2.3)), (int(s*1.5),-s*2)]:
        d.ellipse([cx+ox-s, cy+oy-s, cx+ox+s, cy+oy+s], fill=(255,255,255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")
 
@app.route("/enhance", methods=["POST"])
def enhance():
    if "photo" not in request.files:
        return jsonify({"error": "Nenhuma foto enviada"}), 400
    f = request.files["photo"]
    preset = request.form.get("preset", "animada")
    if preset not in PRESETS:
        preset = "animada"
 
    uid = str(uuid.uuid4())[:8]
    ext = os.path.splitext(f.filename)[-1].lower() or ".jpg"
    tmp_in  = os.path.join(UPLOAD_FOLDER, f"{uid}_in{ext}")
    tmp_out = os.path.join(UPLOAD_FOLDER, f"{uid}_out.jpg")
 
    try:
        f.save(tmp_in)
        enhance_pet_photo(tmp_in, tmp_out, preset=preset)
        with open(tmp_out, "rb") as fh:
            result_b64 = base64.b64encode(fh.read()).decode()
        return jsonify({"result_b64": result_b64})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        for p in [tmp_in, tmp_out]:
            try: os.remove(p)
            except: pass
 
 
if __name__ == "__main__":
    print()
    print("  ╔══════════════════════════════════════╗")
    print("  ║   🐾  FotoPet IA — PetsMark          ║")
    print("  ║   Rodando em http://localhost:5050    ║")
    print("  ╚══════════════════════════════════════╝")
    print()
    app.run(host="0.0.0.0", port=5050, debug=False)
