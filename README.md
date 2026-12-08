# Práctica 3 — RAG agéntico: Alimentación y cocina colombiana en casa

## Estructura

```
practica3-equipo-YY/
├── practica3.ipynb            ← cuaderno único (secciones 0 a 3 completas; 4, 5, 6 y Parte B con títulos)
├── requirements.txt           ← dependencias con versión fija
├── .env.example               ← plantilla de claves (copiar como .env)
├── scripts/descargar_corpus.py← descarga el corpus y crea el inventario
├── corpus/
│   ├── fuentes.csv            ← lista de las 56 fuentes (id, formato, título, origen, URL)
│   ├── inventario.csv         ← se genera al descargar (id, título, origen, fecha/versión, archivo)
│   ├── pdf/  html/  txt/      ← se llenan al descargar
├── datos/foodkeeper_es.json   ← registro de conservación de alimentos (se descarga)
├── evaluacion/                ← Parte B (preguntas, resultados)
└── indices/                   ← índices FAISS (se generan; no se suben a GitHub)
```

## Paso a paso

Requisitos: Python 3.11, 3.12 o 3.13; VS Code con las extensiones **Python** y **Jupyter**; Git.

### 1. Abrir el proyecto y crear el entorno

En una terminal de VS Code, dentro de la carpeta `practica3-equipo-YY`:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

La instalación tarda unos 5 minutos (descarga PyTorch para CPU).

### 2. Claves

1. Copie `.env.example` y renómbrelo `.env` (en la misma carpeta).
2. Escriba `GOOGLE_API_KEY=` con su clave de https://aistudio.google.com/apikey.
3. Escriba `LANGSMITH_API_KEY=` con su clave de https://smith.langchain.com → Settings → API Keys.

### 3. Descargar el corpus (una sola vez)

```bash
python scripts/descargar_corpus.py
```

- Descarga 56 documentos (14 PDF, 22 HTML, 20 TXT) y crea `corpus/inventario.csv`.
- Si un documento falla, el script lo dice al final (`Fallaron: D0xx`). Mientras queden **50 o más**, se puede seguir.
- Si quedan menos de 50: abra `corpus/fuentes.csv`, cambie la fila que falló por otra fuente del mismo formato (para Wikipedia basta el título exacto del artículo en la columna `url_o_pagina`) y vuelva a ejecutar el script; solo descarga lo que falta.
- Si falla FoodKeeper: entre a https://catalog.data.gov/dataset/fsis-foodkeeper-data, descargue **"FoodKeeper Data - Spanish (JSON)"** y guárdelo como `datos/foodkeeper_es.json`.

### 4. Ejecutar el cuaderno

1. Abra `practica3.ipynb` en VS Code.
2. Arriba a la derecha, en **Select Kernel**, elija el entorno `.venv`.
3. Ejecute las celdas en orden (**Run All**). Puede saltar la celda 0.1 si ya instaló las dependencias.

La primera ejecución descarga los modelos (unos 600 MB) y construye los dos índices (de 5 a 15 minutos en CPU, según el equipo). Quedan guardados en `indices/`; las siguientes ejecuciones los cargan en segundos. Para reconstruirlos, ponga `RECONSTRUIR_INDICES = True` en la celda 0.2.

### 5. Subir al repositorio

```bash
git add .
git commit -m "Puntos 1 a 3: corpus, índices, recuperación avanzada y agentes"
git push
```

El `.env` y la carpeta `indices/` no se suben (están en `.gitignore`). El corpus sí se sube, para que todo el equipo use los mismos documentos.

## Para los compañeros (secciones 4, 5, 6 y Parte B)

Funciones ya disponibles en el cuaderno:

| Función | Para qué |
|---|---|
| `preguntar(consulta, indice="semantico" \| "tamano", estrategia="rerank" \| "hibrida" \| "densa")` | Ejecuta el sistema completo y devuelve el estado (ruta, herramientas, evidencia, respuesta, citas, latencia, llamadas al LLM) |
| `recuperar(consulta, indice, estrategia, k, texto_hyde=None)` | Solo recuperación, para la comparación controlada de la Parte B |
| `generar_hyde(consulta)` | Pasaje hipotético de HyDE |
| `estado["evidencia_final"]` | Lista de fragmentos (≤ k) que recibió el agente de respuesta, con `chunk_id`, `cita`, `puntaje` |
| `estado["citas_usadas"]`, `estado["citas_invalidas"]` | Verificación básica de citas (sección 5) |
