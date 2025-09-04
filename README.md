Seed Counter API

Overview:
- Simple CherryPy server that exposes an HTTP endpoint to count seeds (beans) in an image.

How to run:
1) Create a virtual environment (optional)
   python -m venv .venv
   .venv\Scripts\activate

2) Install dependencies
   pip install -r requirements.txt

3) Start the server
   python server.py

4) Use the API
   POST an image file to http://localhost:8080/count using multipart/form-data with field name image.
   Optional fields: min_area, max_area (integers, in pixels after internal resize) for tuning size filter; use_blue_marks (true/false) to leverage blue annotations if present.

   Example using PowerShell (Windows):
   Invoke-WebRequest -Uri http://localhost:8080/count -Method Post -ContentType "multipart/form-data" -Form @{ image = Get-Item "assets\Imagen de WhatsApp 2025-08-27 a las 07.44.31_fcb2faa9.jpg"; min_area = 120; max_area = 25000 }

Response:
{ "count": 72 }

Notes:
- Improved algorithm: CLAHE illumination correction, adaptive threshold, morphology, area filtering, and watershed with marker peaks to split touching seeds.
- You can tweak sensitivity via min_area/max_area or adjust defaults inside count_seeds().