import cherrypy
from PIL import Image
import io
import numpy as np
import cv2


def count_seeds(image_bytes: bytes, min_area: int = 120, max_area: int = 20000, use_blue_marks: bool = False) -> int:
    # 1) Decodificar bytes -> imagen
    np_arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("No se pudo decodificar la imagen desde bytes.")

    if use_blue_marks:
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        # Rango para el color azul (ajustado para ser más inclusivo)
        lower_blue = np.array([90, 100, 100])
        upper_blue = np.array([130, 255, 255])
        blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)

        # Limpieza morfológica de la máscara azul
        kernel = np.ones((5, 5), np.uint8)
        blue_mask = cv2.morphologyEx(blue_mask, cv2.MORPH_CLOSE, kernel)
        blue_mask = cv2.morphologyEx(blue_mask, cv2.MORPH_OPEN, kernel)

        contours, _ = cv2.findContours(blue_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return len(contours)

    # Algoritmo mejorado para conteo general
    # 2) Corrección de iluminación (CLAHE)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    limg = cv2.merge((cl, a, b))
    corrected_img = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    gray = cv2.cvtColor(corrected_img, cv2.COLOR_BGR2GRAY)

    # 3) Binarización adaptativa
    th = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 151, 8)

    # 4) Limpieza morfológica
    kernel = np.ones((3, 3), np.uint8)
    opening = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel, iterations=2)

    # 5) Separación con Watershed
    sure_bg = cv2.dilate(opening, kernel, iterations=3)
    dist_transform = cv2.distanceTransform(opening, cv2.DIST_L2, 5)
    _, sure_fg = cv2.threshold(dist_transform, 0.3 * dist_transform.max(), 255, 0)
    sure_fg = np.uint8(sure_fg)

    unknown = cv2.subtract(sure_bg, sure_fg)

    _, markers = cv2.connectedComponents(sure_fg)
    markers = markers + 1
    markers[unknown == 255] = 0

    markers = cv2.watershed(corrected_img, markers)

    # 6) Conteo y filtrado por área
    count = 0
    for i in np.unique(markers):
        if i <= 1:  # Ignorar fondo y bordes
            continue

        segment_area = np.sum(markers == i)
        if min_area < segment_area < max_area:
            count += 1

    return count


class SeedCounterAPI(object):
    @cherrypy.expose
    def index(self):
        return ("Seed Counter API is running. POST an image to /count via multipart/form-data with field name 'image'.\n"
                "Optional parameters: min_area (int), max_area (int), use_blue_marks (bool).\n"
                "Example: /count?min_area=100&max_area=15000&use_blue_marks=true\n"
                "Response: { 'count': <int> }")

    @cherrypy.expose
    @cherrypy.tools.json_out()
    def count(self, image=None, min_area=120, max_area=20000, use_blue_marks='false'):
        if image is None:
            cherrypy.response.status = 400
            return {"error": "No image provided. Send as multipart/form-data with field name 'image'."}
        try:
            # image is an instance of cherrypy._cpreqbody.Part
            image_bytes = image.file.read()

            # Convertir parámetros de string a tipos correctos
            p_min_area = int(min_area)
            p_max_area = int(max_area)
            p_use_blue_marks = use_blue_marks.lower() in ('true', '1', 't')

            result = count_seeds(image_bytes,
                                 min_area=p_min_area,
                                 max_area=p_max_area,
                                 use_blue_marks=p_use_blue_marks)
            return {"count": int(result)}
        except ValueError as e:
            cherrypy.response.status = 400
            return {"error": str(e)}
        except Exception as e:
            cherrypy.response.status = 500
            return {"error": str(e)}


def run_server(host='0.0.0.0', port=8080):
    conf = {
        '/': {
            'request.dispatch': cherrypy.dispatch.MethodDispatcher(),
            'tools.response_headers.on': True,
            'tools.response_headers.headers': [('Content-Type', 'text/plain; charset=utf-8')]
        }
    }
    cherrypy.config.update({
        'server.socket_host': host,
        'server.socket_port': port,
        'engine.autoreload.on': False
    })
    cherrypy.quickstart(SeedCounterAPI())


if __name__ == '__main__':
    run_server()
