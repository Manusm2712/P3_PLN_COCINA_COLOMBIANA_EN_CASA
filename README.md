# Práctica 3 — RAG agéntico: Alimentación y cocina colombiana en casa

## Estructura

```
practica3-equipo-5/
├── practica3.ipynb            ← cuaderno único (secciones 0 a 3 completas; 4, 5, 6 y Parte B con títulos)
├── requirements.txt           ← dependencias con versión fija
├── .env.example               ← plantilla de claves (copiar como .env)
├── scripts/descargar_corpus.py← descarga el corpus y crea el inventario
├── corpus/
│   ├── fuentes.csv            ← lista de las 56 fuentes (id, formato, título, origen, URL)
│   ├── inventario.csv         ← id, título, origen, fecha/versión y archivo de cada documento
│   ├── pdf/  html/  txt/      ← los 56 documentos
├── datos/foodkeeper_es.json   ← registro de conservación de alimentos (FoodKeeper, USDA)
├── evaluacion/                ← Parte B (preguntas, resultados)
└── indices/                   ← índices FAISS ya construidos (se suben a GitHub para no reconstruirlos)
```

## Paso a paso

Requisitos: Python 3.11, 3.12 o 3.13; VS Code con las extensiones **Python** y **Jupyter**; Git.

### 1. Abrir el proyecto y crear el entorno

En una terminal de VS Code, dentro de la carpeta `practica3-equipo-5`:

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

- Descarga 56 documentos (14 PDF, 22 HTML, 20 TXT) y crea `corpus/inventario.csv`. Espera 3 s entre artículos de Wikipedia y, si Wikipedia responde 429 (demasiadas solicitudes), espera y reintenta.
- Si el corpus ya está en el repositorio, **no hace falta ejecutar este paso**.
- Si un documento falla, el script lo dice al final (`Fallaron: D0xx`). Mientras queden **50 o más**, se puede seguir.
- Si quedan menos de 50: abra `corpus/fuentes.csv`, cambie la fila que falló por otra fuente del mismo formato (para Wikipedia basta el título exacto del artículo en la columna `url_o_pagina`) y vuelva a ejecutar el script; solo descarga lo que falta.
- Si falla FoodKeeper: entre a https://catalog.data.gov/dataset/fsis-foodkeeper-data, descargue **"FoodKeeper Data - Spanish (JSON)"** y guárdelo como `datos/foodkeeper_es.json`.

### 4. Ejecutar el cuaderno

1. Abra `practica3.ipynb` en VS Code.
2. Arriba a la derecha, en **Select Kernel**, elija el entorno `.venv`.
3. Ejecute las celdas en orden (**Run All**). Puede saltar la celda 0.1 si ya instaló las dependencias.

La primera ejecución descarga los modelos (unos 600 MB). Si la carpeta `indices/` ya existe (viene en el repositorio), los dos índices se cargan en segundos y todo corre en unos 5 minutos. Si no existe, se construyen: unos 4 minutos el índice 1 y unos 17 minutos el índice 2 (SemanticChunker) en CPU. Para reconstruirlos, ponga `RECONSTRUIR_INDICES = True` en la celda 0.2.

Notas de la ejecución real: 3 páginas de PDF superan el límite de seguridad de `pypdf` y se omiten (D005 p. 12, D007 p. 1 y D011 p. 20); la infografía D007 queda sin texto, así que 55 documentos tienen contenido indexado.

### 5. Subir al repositorio

```bash
git add .
git commit -m "Puntos 1 a 3: corpus, índices, recuperación avanzada y agentes"
git push
```

Se suben el corpus, `datos/foodkeeper_es.json` y la carpeta `indices/`, para que todo el equipo use los mismos documentos y los mismos fragmentos (los `chunk_id` deben coincidir en la evaluación). No se suben `.env` ni `.venv/` (están en `.gitignore`).

## Para los compañeros (secciones 4, 5, 6 y Parte B)

Funciones ya disponibles en el cuaderno:

| Función | Para qué |
|---|---|
| `preguntar(consulta, indice="semantico" \| "tamano", estrategia="rerank" \| "hibrida" \| "densa")` | Ejecuta el sistema completo y devuelve el estado (ruta, herramientas, evidencia, respuesta, citas, latencia, llamadas al LLM) |
| `recuperar(consulta, indice, estrategia, k, texto_hyde=None)` | Solo recuperación, para la comparación controlada de la Parte B |
| `generar_hyde(consulta)` | Pasaje hipotético de HyDE |
| `estado["evidencia_final"]` | Lista de fragmentos (≤ k) que recibió el agente de respuesta, con `chunk_id`, `cita`, `puntaje` |
| `estado["citas_usadas"]`, `estado["citas_invalidas"]` | Verificación básica de citas (sección 5) |
| `estado["resultados_herramientas"]` | Cada llamada: herramienta, argumentos, resultado con puntajes y, si el código la ajustó a la ruta, `argumentos_llm` |

**LangSmith:** cada integrante usa su propia clave en su `.env`; las trazas quedan en su cuenta, en el proyecto `practica3-cocina-colombiana`. Para el informe, abra la traza en smith.langchain.com y use **Share** para obtener un enlace público que se pueda ver sin iniciar sesión.