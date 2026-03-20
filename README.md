# 🛡️ TrustScore

**Evaluación Automatizada de Riesgo Crediticio con LLMs + XGBoost**

TrustScore es un sistema híbrido diseñado específicamente para el contexto financiero boliviano. Combina el poder de razonamiento de Grandes Modelos de Lenguaje (LLMs) con la precisión estadística de Machine Learning para emitir evaluaciones de riesgo crediticio rápidas, auditables y precisas basadas en la boleta de pago del solicitante.

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-Enabled-ff69b4.svg)](https://python.langchain.com/docs/langgraph)
[![XGBoost](https://img.shields.io/badge/XGBoost-2.0+-orange.svg)](https://xgboost.readthedocs.io/)

---

## 🎯 Arquitectura del Pipeline

El sistema opera como un **Grafo de Estado Direccional** (mediante *LangGraph*), procesando cada solicitud a través de dos nodos de decisión principales:

1. **Agente Validador (LLM):** Extrae texto de la boleta de pago en PDF y utiliza Gemini/Groq para validar matemáticamente y lógicamente que el documento coincida con lo declarado por el usuario, detectando discrepancias o intentos de fraude.
2. **Predictor Analítico (XGBoost):** Si el documento es validado exitosamente, un modelo XGBoost preentrenado con datos sintéticos bolivianos (Haber Básico, AFP, RC-IVA) evalúa características financieras (como el ratio Deuda/Ingreso) para calcular una probabilidad estadística de impago (0.0 a 1.0).

El sistema reconcilia ambas visiones: si el LLM aprueba pero el modelo detecta alto riesgo, la solicitud escala automáticamente a **Revisión Manual**.

## ✨ Características Principales

*   **Dominio Boliviano Nativo:** Configurado con reglas contables de Bolivia (Retenciones AFP 12.71%, tablas RC-IVA).
*   **Fallback Automático de Modelos:** Prioriza Google Gemini 2.0 Flash, con caída automática a Groq (Llama 3.3) si falla la cuota.
*   **Doble Interfaz:** Utiliza el sistema como un CLI tool o como una API RESTful asíncrona.
*   **Persistencia Trazable:** Todas las evaluaciones se guardan en SQLite para auditoría.
*   **Logging Estructurado (JSON):** Configurado con `structlog` para integración limpia con Datadog/ELK en entornos de producción.
*   **Generador de Casos de Prueba:** Incluye un generador de boletas sintéticas en PDF (`scripts/generate_boleta.py`) con diseño realista boliviano para probar el comportamiento del sistema.

## 🚀 Instalación y Configuración

El proyecto emplea `uv` para la máxima velocidad en gestión de dependencias y entornos virtuales.

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/trust_score.git
cd trust_score

# 2. Crear entorno virtual e instalar (requiere uv)
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt

# 3. Configurar variables de entorno
cp .env.example .env
# Editar .env añadiendo tus API Keys de Google Gemini y Groq
```

## 💻 Uso

El repositorio incluye un dataset minificado y el modelo entrenado, por lo que está listo para usarse.

### 1. Vía CLI (Línea de Comandos)

Genera una boleta de prueba y envíala al sistema:

```bash
# Generar un PDF sintético boliviano
python scripts/generate_boleta.py --name "María Flores" --salary 6000 --produccion 500

# Evaluar utilizando el CLI
python main.py --pdf data/raw/boleta_test.pdf --salary 6000 --loan 25000 --name "María Flores"
```
*Salida esperada:* JSON estructurado con el `validation_status` (APPROVED, REJECTED o MANUAL_REVIEW) y el `risk_score`.

### 2. Vía API REST (FastAPI)

Inicia el servidor backend:

```bash
uvicorn src.api.main:app --reload --port 8000
```
* Visita la UI interactiva (Swagger) en: `http://localhost:8000/docs`.
* Usa el endpoint `POST /applications/evaluate` para realizar evaluaciones.
* Verifica el historial con `GET /applications/{id}`.

### 3. Vía Interfaz Web (Streamlit)

La interfaz gráfica requiere que la variable `PYTHONPATH` apunte a la raíz del proyecto para resolver correctamente los módulos internos (como `src`).

```bash
# Iniciar ambos servicios (backend + frontend)
PYTHONPATH=$(pwd) .venv/bin/python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 &
PYTHONPATH=$(pwd) streamlit run src/ui/app.py
```
* Tras ejecutar el comando, la aplicación se abrirá en tu navegador en `http://localhost:8501`.

> **📌 Nota sobre la página "🔌 API Docs" (Feature #10):**
> Esta página embedded un `<iframe>` con el Swagger UI de FastAPI (`/docs`), permitiendo explorar y probar los endpoints directamente desde la UI de Streamlit sin salir del navegador. Dado que **ambos servicios corren en `localhost`**, no existe exposición externa ni riesgo de seguridad. En un despliegue en producción, se recomienda deshabilitar la página `10_API_Docs.py` o restringir el acceso a `/docs` en el servidor FastAPI.

## 🧪 Testing

El proyecto cuenta con una cobertura de pruebas completa para lógica de negocio, reglas de dominio y consistencia del pipeline.

```bash
pytest tests/ -v
```

## 🛠️ Stack Tecnológico

*   **Orquestación AI:** LangChain, LangGraph
*   **Machine Learning:** XGBoost, Scikit-Learn, Pandas
*   **Base de Datos / Backend:** SQLite, FastAPI, Uvicorn, Pydantic V2
*   **Tooling / Observabilidad:** Pytest, Structlog, FPDF2, PyPDF

---
*Desarrollado para el portafolio de Ingeniería de IA & Datos de [Diego Silvestre Borges Salces].*
