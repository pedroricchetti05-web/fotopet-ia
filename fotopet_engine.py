"""
FotoPet IA — Engine de aprimoramento de fotos para pets
PetsMark © 2026
"""

from PIL import Image, ImageEnhance, ImageFilter, ImageDraw
import numpy as np
import os, sys

SHARPNESS    = 2.2
CONTRAST     = 1.25
COLOR        = 1.35
BRIGHTNESS   = 1.08
WARMTH_R     = 1.04
WARMTH_G     = 1.01
WARMTH_B     = 0.96
VIGNETTE_STR = 0.55
BG_BLUR_R    = 0.30
EYE_REGION_Y = 0.45


def enhance_pet_photo(input_path: str, output_path: str = None) -> str:
    if output_path is None:
        base, ext = os.path.splitext(input_path)
        output_path = f"{base}_fotopet{ext}"

    img = Image.open(input_path).convert("RGB")
    W, H = img.size

    # 1. Nitidez do pelo
    img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=180, threshold=2))
    img = img.filter(ImageFilter.UnsharpMask(radius=0.5, percent=80, threshold=1))

    # 2. Contraste
    img = ImageEnhance.Contrast(img).enhance(CONTRAST)

    # 3. Saturação
    img = ImageEnhance.Color(img).enhance(COLOR)

    # 4. Exposição
    img = ImageEnhance.Brightness(img).enhance(BRIGHTNESS)

    # 5. Aquecimento de tons
    r, g, b = img.split()
    r = r.point(lambda x: min(255, int(x * WARMTH_R)))
    g = g.point(lambda x: min(255, int(x * WARMTH_G)))
    b = b.point(lambda x: min(255, int(x * WARMTH_B)))
    img = Image.merge("RGB", (r, g, b))

    # 6. Blur suave de fundo
    blur_radius = int(min(W, H) * BG_BLUR_R)
    img_blurred = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    pad_x = int(W * 0.20)
    pad_y = int(H * 0.18)
    md.ellipse([(pad_x, pad_y), (W - pad_x, H - pad_y)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=int(min(W, H) * 0.12)))
    img = Image.composite(img, img_blurred, mask)

    # 7. Realce de olhos
    eye_h = int(H * EYE_REGION_Y)
    eye_region = img.crop((int(W * 0.15), int(H * 0.05), int(W * 0.85), eye_h))
    eye_region = ImageEnhance.Brightness(eye_region).enhance(1.12)
    eye_region = ImageEnhance.Contrast(eye_region).enhance(1.15)
    eye_region = eye_region.filter(ImageFilter.UnsharpMask(radius=0.8, percent=60, threshold=1))
    img.paste(eye_region, (int(W * 0.15), int(H * 0.05)))

    # 8. Vinheta
    cx, cy = W // 2, H // 2
    max_d = ((cx**2 + cy**2) ** 0.5)
    Y_arr, X_arr = np.ogrid[:H, :W]
    dist = np.sqrt((X_arr - cx) ** 2 + (Y_arr - cy) ** 2)
    norm = dist / max_d
    strength = (norm ** 1.6) * 255 * VIGNETTE_STR
    vig_arr = np.clip(strength, 0, 255).astype(np.uint8)
    vig_mask = Image.fromarray(vig_arr)
    vignette = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.composite(vignette, img, vig_mask)

    img.save(output_path, quality=97, optimize=True)
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python fotopet_engine.py caminho/da/foto.jpg")
        sys.exit(1)
    result = enhance_pet_photo(sys.argv[1])
    print(f"✓ Salvo em: {result}")
