
# Práctica 3 — RAG agéntico: Alimentación y cocina colombiana en casa

**Universidad Nacional de Colombia — Sede Medellín**  
**Procesamiento del Lenguaje Natural — 3011176**  
**Equipo 05**

## Descripción del proyecto

Sistema de generación aumentada por recuperación (RAG) agéntico orientado a responder preguntas sobre alimentación y cocina colombiana en casa.

El sistema permite consultar información sobre recetas, ingredientes, recomendaciones alimentarias, inocuidad y conservación de alimentos, utilizando documentos y fuentes estructuradas del dominio. Las respuestas incluyen citas que permiten identificar la procedencia de la información.

## Estructura

```text
practica3-equipo-05/
├── practica3.ipynb              ← cuaderno principal del sistema RAG
├── requirements.txt             ← dependencias con versión fija
├── .env.example                 ← plantilla de credenciales
├── scripts/
│   └── descargar_corpus.py      ← descarga del corpus e inventario
├── corpus/
│   ├── fuentes.csv              ← listado de las 56 fuentes
│   ├── inventario.csv           ← inventario de documentos
│   ├── pdf/
│   ├── html/
│   └── txt/
├── datos/
│   └── foodkeeper_es.json       ← registro de conservación de alimentos
├── evaluacion/
│   ├── comparacion_depuracion.csv ← resultados de la depuración
│   └── trazas/                   ← registros JSON y capturas de LangSmith
└── indices/
    ├── semantico/                ← índice FAISS semántico
    ├── tamano/                   ← índice FAISS por tamaño
    ├── fragmentos_semantico.jsonl
    └── fragmentos_tamano.jsonl
```

## Requisitos

- Python 3.11, 3.12 o 3.13.
- Visual Studio Code con las extensiones Python y Jupyter.
- Git.
- Credenciales de Google Gemini y LangSmith.

## Instalación y ejecución

### 1. Crear el entorno virtual

Desde una terminal ubicada en la carpeta raíz del proyecto:

```bash
python -m venv .venv
```

Activar el entorno virtual según el sistema operativo.

**Windows (CMD):**

```cmd
.venv\Scripts\activate.bat
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS o Linux:**

```bash
source .venv/bin/activate
```

Instalar las dependencias:

```bash
python -m pip install -r requirements.txt
```

La instalación puede tardar varios minutos debido a las dependencias de PyTorch y Sentence Transformers.

### 2. Configurar las credenciales

1. Crear una copia de `.env.example` con el nombre `.env`.
2. Configurar `GOOGLE_API_KEY` con una clave obtenida en [Google AI Studio](https://aistudio.google.com/apikey).
3. Configurar `LANGSMITH_API_KEY` con una clave obtenida en [LangSmith](https://smith.langchain.com), en Settings → API Keys.

El archivo debe conservar la siguiente estructura:

```ini
GOOGLE_API_KEY=
LLM_PROVIDER=google_genai
LLM_MODEL=gemini-flash-lite-latest

LANGSMITH_API_KEY=
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=practica3-cocina-colombiana
```

Las credenciales son personales. El archivo `.env` y el entorno virtual `.venv/` están excluidos del repositorio mediante `.gitignore`.

### 3. Corpus documental

El corpus está compuesto por 56 documentos:

- 14 documentos PDF.
- 22 documentos HTML.
- 20 documentos TXT.

Los documentos y su inventario se encuentran incluidos en el repositorio, por lo que no es necesario descargarlos nuevamente.

Si se requiere recuperar los archivos faltantes, ejecutar:

```bash
python scripts/descargar_corpus.py
```

El script descarga los documentos pendientes y genera el archivo `corpus/inventario.csv`.

El registro de conservación de alimentos proviene de FoodKeeper (USDA) y se encuentra en `datos/foodkeeper_es.json`.

Fuente: [FSIS FoodKeeper Data](https://catalog.data.gov/dataset/fsis-foodkeeper-data).

### 4. Cargar los índices y ejecutar el cuaderno

1. Abrir `practica3.ipynb` en Visual Studio Code.
2. Seleccionar el entorno `.venv` mediante Select Kernel.
3. Ejecutar las celdas en orden. La sección 0.1 puede omitirse si las dependencias ya fueron instaladas.
4. Mantener el parámetro de configuración:

```python
RECONSTRUIR_INDICES = False
```

Los índices FAISS se encuentran incluidos en el repositorio, lo que permite reutilizar los embeddings existentes y conservar los identificadores de los fragmentos.

Durante la primera ejecución pueden descargarse los modelos de embeddings y reranking. Esta descarga no implica reconstruir los índices del corpus.

En caso de necesitar reconstruir los índices, establecer explícitamente `RECONSTRUIR_INDICES = True`. La construcción puede tardar varios minutos.

**Nota sobre el corpus:** durante la carga original, tres páginas PDF superaron el límite de seguridad de `pypdf`: D005 p. 12, D007 p. 1 y D011 p. 20. La infografía D007 quedó sin texto, por lo que 55 documentos cuentan con contenido indexado.

## Funcionalidades del sistema

| Componente | Implementación |
|---|---|
| Corpus documental | Documentos PDF, HTML y TXT |
| Indexación | Segmentación por tamaño y segmentación semántica |
| Almacenamiento vectorial | FAISS |
| Modelo de embeddings | intfloat/multilingual-e5-small |
| Recuperación avanzada | Búsqueda híbrida y reranking |
| Coordinación de agentes | LangGraph |
| Recuperación agéntica | Patrón ReAct y Tool Calling |
| Transformación de consultas | Búsqueda directa, HyDE y descomposición |
| Generación de respuestas | Respuestas fundamentadas con citas |
| Validación | Comprobación automática de la procedencia de las citas |
| Trazabilidad | LangSmith y registros JSON locales |

## Arquitectura agéntica

El sistema cuenta con tres agentes principales:

- **Agente de enrutamiento:** analiza la consulta y selecciona la ruta de recuperación adecuada.
- **Agente de recuperación:** utiliza el patrón ReAct para seleccionar herramientas, observar sus resultados y adaptar las búsquedas según la evidencia encontrada.
- **Agente de respuesta:** genera respuestas fundamentadas en la evidencia recuperada e identifica las condiciones que no cuentan con respaldo suficiente.

### Herramientas del dominio

| Herramienta | Funcionalidad |
|---|---|
| `buscar_fragmentos` | Recuperación de fragmentos del corpus documental. |
| `consultar_conservacion` | Consulta de información de conservación mediante FoodKeeper. |
| `convertir_medida` | Conversión de medidas y temperaturas utilizadas en cocina. |

## Transformación de consultas

El agente de enrutamiento selecciona una de las siguientes rutas:

- **Directa:** utiliza la consulta original para recuperar evidencia.
- **HyDE:** genera un documento hipotético que se utiliza para orientar la búsqueda.
- **Descomposición:** divide una consulta compleja en subconsultas y consolida los resultados, eliminando fragmentos duplicados.
- **Aclaración:** solicita información adicional cuando falta un dato imprescindible.

## Consultar el sistema

La función `preguntar()` permite ejecutar el flujo completo y seleccionar el índice y la estrategia de recuperación.

```python
resultado = preguntar(
    "¿Qué ingredientes lleva el ajiaco?",
    indice="semantico",
    estrategia="rerank"
)
```

### Funciones y resultados principales

| Función o atributo | Descripción |
|---|---|
| `preguntar()` | Ejecuta el flujo completo del RAG agéntico. |
| `recuperar()` | Ejecuta únicamente la recuperación de fragmentos, permitiendo comparaciones controladas. |
| `generar_hyde()` | Genera el documento hipotético utilizado en la ruta HyDE. |
| `verificar_citas()` | Comprueba que las citas pertenezcan a la evidencia entregada al agente de respuesta. |
| `estado["evidencia_final"]` | Fragmentos documentales transferidos al agente de respuesta. |
| `estado["datos_dominio"]` | Evidencia obtenida mediante herramientas del dominio. |
| `estado["ids_enviados"]` | Identificadores de los fragmentos enviados al modelo. |
| `estado["mapa_citas"]` | Relación entre citas y fragmentos. |
| `estado["citas_usadas"]` | Citas empleadas en la respuesta final. |
| `estado["citas_invalidas"]` | Citas finales que no corresponden a la evidencia. |
| `estado["verificacion_citas"]` | Resultado de la validación de la respuesta original. |
| `estado["resultados_herramientas"]` | Registro de las herramientas utilizadas y sus resultados. |
| `estado["traza_id"]` | Identificador de la ejecución. |

## Respuestas fundamentadas y validación de citas

Las respuestas incluyen citas junto a las afirmaciones, identificando el documento y su localizador.

El sistema registra los identificadores de la evidencia enviada al modelo y comprueba que las citas generadas correspondan a dicho conjunto.

Cuando se detectan citas inválidas, el sistema conserva la respuesta original para fines de auditoría y evita entregar afirmaciones con referencias no verificables.

La validación automática comprueba la procedencia de las citas. La fidelidad semántica de las afirmaciones se analiza mediante el protocolo de evaluación.

## Trazabilidad con LangSmith

Las ejecuciones se registran en el proyecto:

`practica3-cocina-colombiana`

Cada ejecución registra información sobre:

- Consulta original y ruta seleccionada.
- Decisiones de los agentes.
- Consultas transformadas.
- Herramientas invocadas y sus argumentos.
- Fragmentos recuperados, posiciones y puntajes.
- Evidencia transferida al agente de respuesta.
- Respuesta final y citas.
- Latencia y llamadas al modelo de lenguaje.
- Motivo de terminación.

Además, se generan registros locales en formato JSON dentro de `evaluacion/trazas/`, permitiendo consultar las evidencias sin iniciar sesión en LangSmith.

## Evidencias y casos de prueba

La carpeta `evaluacion/trazas/` contiene capturas y registros correspondientes a:

- Búsqueda directa.
- Transformación mediante HyDE.
- Descomposición de consultas.
- Caso sin evidencia suficiente.
- Adaptación del agente mediante ReAct.
- Depuración del agente de respuesta.

### Depuración antes y después

Se identificó mediante LangSmith un problema en el formato de las citas de FoodKeeper: el modelo utilizaba el identificador interno del fragmento como cita en lugar del localizador de la fuente.

Se reforzaron las instrucciones del agente de respuesta y se ejecutó nuevamente la misma consulta. En el caso analizado, el número de citas inválidas originales pasó de una a cero.

Los resultados de la comparación se encuentran en:

`evaluacion/comparacion_depuracion.csv`

Las capturas de las instrucciones y las respuestas antes y después se encuentran en `evaluacion/trazas/`.

## Evaluación del sistema

El protocolo de evaluación se desarrolla en la Parte B del cuaderno `practica3.ipynb`. Los conjuntos de preguntas, resultados y métricas de recuperación y generación se organizan en la carpeta `evaluacion/`.
