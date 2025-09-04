# Simple local test to run the counter function over bundled images
from server import count_seeds

# Optional tuning for area (in pixels after internal resize); set to None to use defaults
MIN_AREA = None
MAX_AREA = None

for path in [
    r"assets\Imagen de WhatsApp 2025-08-27 a las 07.44.30_6d599541.jpg",
    r"assets\Imagen de WhatsApp 2025-08-27 a las 07.44.31_2cb40607.jpg",
    r"assets\Imagen de WhatsApp 2025-08-27 a las 07.44.31_fcb2faa9.jpg",
]:
    with open(path, 'rb') as f:
        data = f.read()
    print(path, count_seeds(data, min_area=MIN_AREA, max_area=MAX_AREA, use_blue_marks=True))
