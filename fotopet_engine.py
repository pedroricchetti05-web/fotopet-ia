"""
FotoPet IA — Engine com Presets
PetsMark © 2026
 
Presets disponíveis:
  nitida    — máxima nitidez, sem blur, foto crispada
  animada   — cores vibrantes, quente, alegre
  dramatica — alto contraste, vinheta forte, cinematográfico
  natural   — melhoria sutil, equilibrada, realista
"""
 
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw
import numpy as np
import os, sys
 
# ── PRESETS ──────────────────────────────────────────────────────────────────
PRESETS = {
    "nitida": {
        "label": "Nítida",
        "sharpness_passes": [
            {"radius": 1.0, "percent": 220, "threshold": 1},
            {"radius": 0.4, "percent": 100, "threshold": 0},
            {"radius": 2.0, "percent": 60,  "threshold": 3},
        ],
        "contrast":    1.18,
        "color":       1.15,
        "brightness":  1.05,
        "warmth":      (1.01, 1.0, 0.99),
        "bg_blur":     False,
        "eye_boost":   True,
        "vignette":    0.25,
    },
    "animada": {
        "label": "Animada",
        "sharpness_passes": [
            {"radius": 1.2, "percent": 160, "threshold": 2},
            {"radius": 0.5, "percent": 70,  "threshold": 1},
        ],
        "contrast":    1.22,
        "color":       1.50,
        "brightness":  1.10,
        "warmth":      (1.06, 1.02, 0.92),
        "bg_blur":     False,
        "eye_boost":   True,
        "vignette":    0.30,
    },
    "dramatica": {
        "label": "Dramática",
        "sharpness_passes": [
            {"radius": 1.5, "percent": 200, "threshold": 2},
            {"radius": 0.6, "percent": 80,  "threshold": 1},
        ],
        "contrast":    1.40,
        "color":       1.25,
        "brightness":  0.98,
        "warmth":      (1.02, 0.99, 0.95),
        "bg_blur":     False,
        "eye_boost":   True,
        "vignette":    0.65,
    },
    "natural": {
        "label": "Natural",
        "sharpness_passes": [
            {"radius": 0.8, "percent": 120, "threshold": 2},
        ],
        "contrast":    1.10,
        "color":       1.12,
        "brightness":  1.04,
        "warmth":      (1.02, 1.0, 0.98),
        "bg_blur":     False,
        "eye_boost":   False,
        "vignette":    0.15,
    },
}
 
 
def enhance_pet_photo(input_path: str, output_path: str = None, preset: str = "animada") -> str:
    """
    Aprimora uma foto de pet com o preset escolhido.
    preset: "nitida" | "animada" | "dramatica" | "natural"
    """
    if output_path is None:
        base, ext = os.path.splitext(input_path)
        output_path = f"{base}_fotopet_{preset}{ext}"
 
    cfg = PRESETS.get(preset, PRESETS["animada"])
 
    img = Image.open(input_path).convert("RGB")
    W, H = img.size
 
    # ── 1. NITIDEZ ──────────────────────────────────────
    for p in cfg["sharpness_passes"]:
        img = img.filter(ImageFilter.UnsharpMask(
            radius=p["radius"], percent=p["percent"], threshold=p["threshold"]
        ))
 
    # ── 2. CONTRASTE ────────────────────────────────────
    img = ImageEnhance.Contrast(img).enhance(cfg["contrast"])
 
    # ── 3. SATURAÇÃO ────────────────────────────────────
    img = ImageEnhance.Color(img).enhance(cfg["color"])
 
    # ── 4. BRILHO ───────────────────────────────────────
    img = ImageEnhance.Brightness(img).enhance(cfg["brightness"])
 
    # ── 5. AQUECIMENTO ──────────────────────────────────
    wr, wg, wb = cfg["warmth"]
    if wr != 1.0 or wg != 1.0 or wb != 1.0:
        r, g, b = img.split()
        r = r.point(lambda x: min(255, int(x * wr)))
        g = g.point(lambda x: min(255, int(x * wg)))
        b = b.point(lambda x: min(255, int(x * wb)))
        img = Image.merge("RGB", (r, g, b))
 
    # ── 6. BLUR DE FUNDO (desativado por padrão) ────────
    # Mantido como opção futura mas desligado para evitar borrão
    if cfg.get("bg_blur", False):
        blur_r = int(min(W, H) * 0.20)
        blurred = img.filter(ImageFilter.GaussianBlur(radius=blur_r))
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        pad_x, pad_y = int(W * 0.22), int(H * 0.20)
        md.ellipse([(pad_x, pad_y), (W - pad_x, H - pad_y)], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(radius=int(min(W, H) * 0.10)))
        img = Image.composite(img, blurred, mask)
 
    # ── 7. REALCE DE OLHOS ──────────────────────────────
    if cfg.get("eye_boost", False):
        eye_h = int(H * 0.45)
        x0, x1 = int(W * 0.15), int(W * 0.85)
        y0 = int(H * 0.05)
        region = img.crop((x0, y0, x1, eye_h))
        region = ImageEnhance.Brightness(region).enhance(1.10)
        region = ImageEnhance.Contrast(region).enhance(1.12)
        region = region.filter(ImageFilter.UnsharpMask(radius=0.6, percent=50, threshold=1))
        img.paste(region, (x0, y0))
 
    # ── 8. VINHETA ──────────────────────────────────────
    v = cfg.get("vignette", 0.0)
    if v > 0:
        cx, cy = W // 2, H // 2
        max_d = (cx**2 + cy**2) ** 0.5
        Y_a, X_a = np.ogrid[:H, :W]
        dist = np.sqrt((X_a - cx)**2 + (Y_a - cy)**2)
        norm = dist / max_d
        strength = (norm ** 1.8) * 255 * v
        vig_arr = np.clip(strength, 0, 255).astype(np.uint8)
        vig_mask = Image.fromarray(vig_arr)
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, vig_mask)
 
    img.save(output_path, quality=97, optimize=True)
    return output_path
 
 
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python fotopet_engine.py foto.jpg [preset]")
        print("Presets: nitida | animada | dramatica | natural")
        sys.exit(1)
    preset = sys.argv[2] if len(sys.argv) > 2 else "animada"
    result = enhance_pet_photo(sys.argv[1], preset=preset)
    print(f"✓ Salvo em: {result}")
