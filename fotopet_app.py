"""
FotoPet IA — App Web PWA
PetsMark © 2026

Deploy: Railway (grátis)
Para rodar localmente: python fotopet_app.py
"""

import os, io, base64, uuid, json
from flask import Flask, request, jsonify, render_template_string, send_file
from PIL import Image
from fotopet_engine import enhance_pet_photo

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

UPLOAD_FOLDER = "/tmp/fotopet_uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ── MANIFEST PWA ────────────────────────────────────────────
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

# ── SERVICE WORKER ──────────────────────────────────────────
SW_JS = """
const CACHE = 'fotopet-v1';
const ASSETS = ['/'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)));
});

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(
    fetch(e.request).catch(() => caches.match(e.request))
  );
});
"""

# ── HTML PRINCIPAL ──────────────────────────────────────────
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
<meta name="description" content="Aprimoramento inteligente de fotos de pets — by PetsMark">
<link rel="manifest" href="/manifest.json">
<link rel="apple-touch-icon" href="/icon-192.png">
<title>FotoPet IA — PetsMark</title>
<style>
  :root {
    --green: #00A878;
    --green2: #00C896;
    --dark: #0D1117;
    --card: #161B22;
    --border: rgba(255,255,255,0.08);
    --text: #E6EDF3;
    --muted: #8B949E;
    --radius: 16px;
    --safe-top: env(safe-area-inset-top, 0px);
    --safe-bottom: env(safe-area-inset-bottom, 0px);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  html, body { height: 100%; background: var(--dark); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
  body { display: flex; flex-direction: column; min-height: 100vh;
    padding-top: var(--safe-top); padding-bottom: var(--safe-bottom); }

  /* HEADER */
  header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 14px 20px;
    border-bottom: 1px solid var(--border);
    background: rgba(13,17,23,0.97);
    position: sticky; top: 0; z-index: 99;
    backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
  }
  .logo { display: flex; align-items: center; gap: 10px; }
  .logo-icon { width: 36px; height: 36px; background: linear-gradient(135deg,var(--green),var(--green2));
    border-radius: 10px; display:flex; align-items:center; justify-content:center; font-size:20px; }
  .logo-name { font-size: 17px; font-weight: 700; letter-spacing: -0.3px; }
  .logo-by { font-size: 10px; color: var(--muted); letter-spacing: 0.5px; text-transform: uppercase; }
  .badge { background: rgba(0,168,120,0.15); color: var(--green2); font-size: 11px; font-weight: 600;
    padding: 4px 10px; border-radius: 20px; border: 1px solid rgba(0,200,150,0.2); }

  /* MAIN */
  main { flex: 1; max-width: 520px; width: 100%; margin: 0 auto; padding: 28px 16px 32px; }

  /* HERO */
  .hero { text-align: center; margin-bottom: 28px; }
  .hero h1 { font-size: 30px; font-weight: 800; letter-spacing: -0.8px; line-height: 1.2; margin-bottom: 8px; }
  .hero h1 span { background: linear-gradient(90deg,var(--green),var(--green2));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .hero p { color: var(--muted); font-size: 15px; line-height: 1.6; }

  /* INSTALL BANNER */
  .install-banner {
    display: none;
    background: rgba(0,168,120,0.1);
    border: 1px solid rgba(0,168,120,0.25);
    border-radius: var(--radius);
    padding: 14px 16px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .install-banner.hidden { display: none !important; }
  .install-banner p { font-size: 13px; color: var(--text); flex: 1; line-height: 1.5; }
  .install-banner p strong { color: var(--green2); }
  .btn-install { background: linear-gradient(135deg,var(--green),var(--green2)); color:#fff;
    border:none; border-radius:10px; padding:9px 16px; font-size:13px; font-weight:600;
    cursor:pointer; white-space: nowrap; }

  /* DROP ZONE */
  .drop-card {
    background: var(--card);
    border: 2px dashed rgba(0,168,120,0.3);
    border-radius: var(--radius);
    padding: 48px 24px;
    text-align: center;
    cursor: pointer;
    transition: border-color 0.2s, background 0.2s;
    position: relative;
  }
  .drop-card:active { background: rgba(0,168,120,0.06); }
  .drop-card.drag-over { border-color: var(--green); background: rgba(0,168,120,0.06); }
  .drop-icon { font-size: 52px; margin-bottom: 14px; }
  .drop-card h2 { font-size: 19px; font-weight: 700; margin-bottom: 8px; }
  .drop-card p { color: var(--muted); font-size: 14px; line-height: 1.5; }
  .tap-hint { font-size: 12px; color: var(--green2); margin-top: 12px; }
  #file-input { position: absolute; inset:0; opacity:0; cursor:pointer; width:100%; height:100%; }

  /* PILLS */
  .pills { display: flex; flex-wrap: wrap; gap: 7px; justify-content: center; margin-top: 18px; }
  .pill { background: rgba(255,255,255,0.05); border: 1px solid var(--border);
    padding: 5px 12px; border-radius: 20px; font-size: 12px; color: var(--muted); }
  .pill em { color: var(--green2); font-style: normal; margin-right: 4px; }

  /* PROCESSING */
  .processing { display:none; text-align:center; padding:40px 20px;
    background:var(--card); border-radius:var(--radius); border:1px solid var(--border); }
  .spinner { width:52px; height:52px; margin:0 auto 18px;
    border:3px solid rgba(0,168,120,0.2); border-top-color:var(--green);
    border-radius:50%; animation:spin 0.8s linear infinite; }
  @keyframes spin { to { transform:rotate(360deg); } }
  .processing h3 { font-size:18px; margin-bottom:6px; }
  .processing p { color:var(--muted); font-size:14px; }
  .progress-bar-wrap { background:rgba(255,255,255,0.07); border-radius:6px; height:4px; margin-top:18px; overflow:hidden; }
  .progress-bar { height:100%; background:linear-gradient(90deg,var(--green),var(--green2));
    border-radius:6px; width:0; transition:width 0.5s ease; }

  /* RESULTADO */
  .result { display:none; }
  .result-top { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; }
  .result-top h2 { font-size:20px; font-weight:700; }
  .tag-ok { background:rgba(0,168,120,0.15); color:var(--green2); font-size:11px; font-weight:600;
    padding:4px 12px; border-radius:20px; border:1px solid rgba(0,200,150,0.2); }

  /* SLIDER ANTES/DEPOIS */
  .compare-wrap { position:relative; border-radius:var(--radius); overflow:hidden; user-select:none;
    cursor:col-resize; touch-action:none; margin-bottom:20px; }
  .compare-wrap img { width:100%; display:block; max-height:480px; object-fit:cover; }
  .img-after-clip { position:absolute; top:0; left:50%; right:0; bottom:0; overflow:hidden; }
  .img-after-clip img { position:absolute; top:0; left:0; width:100%; height:100%; object-fit:cover; }
  .divider { position:absolute; top:0; bottom:0; left:50%; width:2px;
    background:rgba(255,255,255,0.9); transform:translateX(-50%); pointer-events:none; }
  .divider-btn { position:absolute; top:50%; left:50%; transform:translate(-50%,-50%);
    width:38px; height:38px; border-radius:50%; background:#fff; display:flex; align-items:center;
    justify-content:center; font-size:16px; box-shadow:0 2px 10px rgba(0,0,0,0.4);
    pointer-events:none; }
  .compare-hint { text-align:center; font-size:12px; color:var(--muted); margin:-12px 0 16px; }

  /* MÉTRICAS */
  .metrics { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin-bottom:18px; }
  .metric { background:rgba(0,168,120,0.08); border:1px solid rgba(0,168,120,0.15);
    border-radius:10px; padding:12px 8px; text-align:center; }
  .metric-val { font-size:19px; font-weight:800; color:var(--green2); }
  .metric-lbl { font-size:10px; color:var(--muted); margin-top:2px; }

  /* BOTÕES */
  .actions { display:flex; gap:10px; }
  .btn { flex:1; padding:15px 12px; border-radius:12px; border:none; font-size:15px;
    font-weight:600; cursor:pointer; transition:opacity 0.15s, transform 0.1s; text-align:center; }
  .btn:active { transform:scale(0.97); }
  .btn-primary { background:linear-gradient(135deg,var(--green),var(--green2)); color:#fff; }
  .btn-secondary { background:rgba(255,255,255,0.07); color:var(--text);
    border:1px solid var(--border); }

  /* RODAPÉ */
  footer { text-align:center; color:var(--muted); font-size:12px; padding:20px 16px 10px;
    border-top:1px solid var(--border); }
  footer strong { color:var(--green2); }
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

  <!-- BANNER INSTALAR APP -->
  <div class="install-banner hidden" id="install-banner">
    <span style="font-size:24px">📲</span>
    <p>Adicione o <strong>FotoPet IA</strong> à sua tela inicial para usar como app!</p>
    <button class="btn-install" id="btn-install">Instalar</button>
  </div>

  <div class="hero">
    <h1>Fotos de pets<br><span>incríveis</span> em segundos</h1>
    <p>Envie a foto e a IA aplica os melhores efeitos automaticamente.</p>
  </div>

  <!-- DROP / TOQUE -->
  <div class="drop-card" id="drop-zone">
    <input type="file" id="file-input" accept="image/jpeg,image/png,image/webp" capture="environment">
    <div class="drop-icon">📸</div>
    <h2>Toque para enviar foto</h2>
    <p>Ou arraste uma imagem aqui<br>JPG · PNG · WEBP · até 20MB</p>
    <div class="tap-hint">✦ Câmera ou galeria</div>
  </div>

  <div class="pills">
    <div class="pill"><em>✦</em>Nitidez do pelo</div>
    <div class="pill"><em>✦</em>Cores vibrantes</div>
    <div class="pill"><em>✦</em>Fundo suavizado</div>
    <div class="pill"><em>✦</em>Realce de olhos</div>
    <div class="pill"><em>✦</em>Vinheta profissional</div>
  </div>

  <!-- PROCESSANDO -->
  <div class="processing" id="processing">
    <div class="spinner"></div>
    <h3>Aprimorando a foto...</h3>
    <p id="step-text">Analisando a imagem</p>
    <div class="progress-bar-wrap"><div class="progress-bar" id="pbar"></div></div>
  </div>

  <!-- RESULTADO -->
  <div class="result" id="result">
    <div class="result-top">
      <h2>Resultado</h2>
      <span class="tag-ok">✓ Pronto</span>
    </div>

    <!-- SLIDER ANTES/DEPOIS -->
    <div class="compare-wrap" id="compare-wrap">
      <img id="img-before" src="" alt="Antes">
      <div class="img-after-clip" id="after-clip">
        <img id="img-after" src="" alt="Depois">
      </div>
      <div class="divider" id="divider">
        <div class="divider-btn">⇔</div>
      </div>
    </div>
    <p class="compare-hint">← Arraste para comparar antes / depois →</p>

    <div class="metrics">
      <div class="metric"><div class="metric-val">+180%</div><div class="metric-lbl">Nitidez</div></div>
      <div class="metric"><div class="metric-val">+35%</div><div class="metric-lbl">Saturação</div></div>
      <div class="metric"><div class="metric-val">+25%</div><div class="metric-lbl">Contraste</div></div>
      <div class="metric"><div class="metric-val">+12%</div><div class="metric-lbl">Brilho</div></div>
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
// ── SERVICE WORKER ──────────────────────────────────────
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js').catch(() => {});
}

// ── PWA INSTALL ─────────────────────────────────────────
let deferredPrompt;
window.addEventListener('beforeinstallprompt', e => {
  e.preventDefault();
  deferredPrompt = e;
  document.getElementById('install-banner').classList.remove('hidden');
});
document.getElementById('btn-install').addEventListener('click', () => {
  if (!deferredPrompt) return;
  deferredPrompt.prompt();
  deferredPrompt.userChoice.then(() => {
    deferredPrompt = null;
    document.getElementById('install-banner').classList.add('hidden');
  });
});
window.addEventListener('appinstalled', () => {
  document.getElementById('install-banner').classList.add('hidden');
});

// ── ELEMENTOS ───────────────────────────────────────────
const drop = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const procDiv = document.getElementById('processing');
const resultDiv = document.getElementById('result');
const imgBefore = document.getElementById('img-before');
const imgAfter = document.getElementById('img-after');
const pbar = document.getElementById('pbar');
const btnDownload = document.getElementById('btn-download');
const btnNew = document.getElementById('btn-new');
let downloadHref = '';

const STEPS = ['Analisando a imagem...','Aplicando nitidez ao pelo...','Ajustando cores e contraste...','Suavizando o fundo...','Finalizando com vinheta...'];

function setProgress(pct) { pbar.style.width = pct + '%'; }

function processFile(file) {
  if (!file || !file.type.startsWith('image/')) return;

  const reader = new FileReader();
  reader.onload = e => { imgBefore.src = e.target.result; };
  reader.readAsDataURL(file);

  drop.style.display = 'none';
  procDiv.style.display = 'block';
  resultDiv.style.display = 'none';
  document.querySelector('.pills').style.display = 'none';
  document.querySelector('.hero').style.display = 'none';

  let step = 0;
  setProgress(10);
  document.getElementById('step-text').textContent = STEPS[0];
  const interval = setInterval(() => {
    step++;
    if (step < STEPS.length) {
      document.getElementById('step-text').textContent = STEPS[step];
      setProgress(10 + step * 18);
    }
  }, 700);

  const fd = new FormData();
  fd.append('photo', file);

  fetch('/enhance', { method:'POST', body:fd })
    .then(r => r.json())
    .then(data => {
      clearInterval(interval);
      setProgress(100);
      if (data.error) { alert('Erro: ' + data.error); resetUI(); return; }
      setTimeout(() => {
        imgAfter.src = 'data:image/jpeg;base64,' + data.result_b64;
        downloadHref = imgAfter.src;
        procDiv.style.display = 'none';
        resultDiv.style.display = 'block';
        initSlider();
      }, 400);
    })
    .catch(err => { clearInterval(interval); alert('Erro: ' + err); resetUI(); });
}

function resetUI() {
  drop.style.display = 'block';
  procDiv.style.display = 'none';
  resultDiv.style.display = 'none';
  document.querySelector('.pills').style.display = 'flex';
  document.querySelector('.hero').style.display = 'block';
  fileInput.value = '';
  setProgress(0);
}

// ── SLIDER ANTES/DEPOIS ─────────────────────────────────
function initSlider() {
  const wrap = document.getElementById('compare-wrap');
  const clip = document.getElementById('after-clip');
  const div  = document.getElementById('divider');

  function setPos(x) {
    const rect = wrap.getBoundingClientRect();
    let pct = Math.max(0, Math.min(1, (x - rect.left) / rect.width));
    const px = pct * 100;
    clip.style.left = px + '%';
    div.style.left  = px + '%';
    // fix after image offset so it always fills correctly
    clip.querySelector('img').style.marginLeft = '-' + px + '%';
    clip.querySelector('img').style.width = (1/pct * 100).toFixed(1) + '%';
  }

  // reset
  clip.style.left = '50%';
  div.style.left  = '50%';
  clip.querySelector('img').style.marginLeft = '-50%';
  clip.querySelector('img').style.width = '200%';

  wrap.addEventListener('mousemove', e => { if (e.buttons === 1) setPos(e.clientX); });
  wrap.addEventListener('touchmove', e => { e.preventDefault(); setPos(e.touches[0].clientX); }, {passive:false});
  wrap.addEventListener('mousedown', e => setPos(e.clientX));
}

// ── EVENTOS ─────────────────────────────────────────────
drop.addEventListener('dragover', e => { e.preventDefault(); drop.classList.add('drag-over'); });
drop.addEventListener('dragleave', () => drop.classList.remove('drag-over'));
drop.addEventListener('drop', e => { e.preventDefault(); drop.classList.remove('drag-over'); processFile(e.dataTransfer.files[0]); });
fileInput.addEventListener('change', () => processFile(fileInput.files[0]));
btnNew.addEventListener('click', resetUI);
btnDownload.addEventListener('click', () => {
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
    return app.response_class(
        response=json.dumps(MANIFEST),
        status=200,
        mimetype="application/json"
    )

@app.route("/sw.js")
def service_worker():
    return app.response_class(
        response=SW_JS,
        status=200,
        mimetype="application/javascript"
    )

@app.route("/icon-192.png")
@app.route("/icon-512.png")
def icon():
    """Gera ícone dinamicamente com PIL."""
    size = 512 if "512" in request.path else 192
    img = Image.new("RGB", (size, size), (0, 168, 120))
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    # Pata simples
    cx, cy = size//2, size//2
    s = size // 8
    # Pad principal
    d.ellipse([cx-s*2, cy-s//2, cx+s*2, cy+s*3], fill=(255,255,255))
    # Dedinhos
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
    if not f.filename:
        return jsonify({"error": "Arquivo vazio"}), 400

    uid = str(uuid.uuid4())[:8]
    ext = os.path.splitext(f.filename)[-1].lower() or ".jpg"
    tmp_in  = os.path.join(UPLOAD_FOLDER, f"{uid}_in{ext}")
    tmp_out = os.path.join(UPLOAD_FOLDER, f"{uid}_out.jpg")

    try:
        f.save(tmp_in)
        enhance_pet_photo(tmp_in, tmp_out)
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
