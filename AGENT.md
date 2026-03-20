# 🤖 AGENT.md — TrustScore
> Este archivo define el comportamiento, contexto y reglas para cualquier agente de IA
> (Antigravity, Cursor, Claude Code) que trabaje en este proyecto.
> El agente DEBE leer este archivo antes de realizar cualquier tarea.

---

## ¿Qué es TrustScore?

Sistema de evaluación de riesgo crediticio para una fintech boliviana.
Evalúa solicitudes de crédito cruzando datos de un formulario web con documentos PDF
(boletas de pago), usando un pipeline LLM + XGBoost orquestado con LangGraph.

**El agente NO toma decisiones de diseño solo.** Propone, el humano aprueba.

---

## Stack Tecnológico

| Componente | Tecnología | Versión |
|---|---|---|
| Lenguaje | Python | 3.11 |
| Orquestación | LangGraph | >=0.2.0 |
| LLM Primario | Gemini 1.5 Flash | via langchain-google-genai |
| LLM Fallback | Groq / Llama 3.3 70B | via langchain-groq |
| ML | XGBoost | >=2.0.0 |
| PDF | pypdf | >=4.0.0 |
| API | FastAPI | (Fase 4) |
| DB | SQLite → PostgreSQL | (Fase 3+) |
| Observabilidad | LangSmith | (Fase 5) |

---

## Estructura del Proyecto

```
trust_score/
├── AGENT.md               ← ESTE ARCHIVO
├── .env                   ← API keys (NEVER commit)
├── main.py                ← CLI entry point
├── requirements.txt
│
├── data/
│   ├── raw/               ← PDFs y datos crudos de prueba
│   ├── processed/         ← Features para XGBoost
│   └── models/            ← Modelos .joblib serializados
│
└── src/
    ├── config.py          ← LLM setup con fallback Gemini→Groq
    │
    ├── agents/            ← LangGraph pipeline
    │   ├── state.py       ← TrustScoreState (TypedDict)
    │   ├── nodes.py       ← Funciones de nodo
    │   ├── graph.py       ← Definición del grafo compilado
    │   └── prompts/
    │       └── risk_validator.md
    │
    ├── domain/            ← Lógica específica boliviana
    │   ├── payslip.py     ← Normalización y extracción de boletas
    │   └── rules.py       ← Reglas de negocio (márgenes, umbrales)
    │
    ├── ml/                ← Pipeline XGBoost
    │   ├── trainer.py
    │   └── predictor.py
    │
    ├── persistence/       ← Base de datos
    │   └── repository.py
    │
    ├── api/               ← FastAPI (Fase 4)
    │   └── main.py
    │
    └── tools/
        ├── pdf_parser.py
        └── web_search.py
```

---

## Estado Actual del Proyecto

```
Fase 0 — Hacer que arranque          ██████████  [x] COMPLETADA ✔
Fase 1 — Núcleo boliviano confiable  ██████████  [x] COMPLETADA ✔
Fase 2 — XGBoost al grafo            ██████████  [x] COMPLETADA ✔ (AUC-ROC: 0.8671)
Fase 3 — Persistencia y auditoría    ██████████  [x] COMPLETADA ✔ (SQLite integrado en pipeline)
Fase 4 — API REST                    ██████████  [x] COMPLETADA ✔ (FastAPI + uvicorn)
Fase 5 — Observabilidad              ██████████  [x] COMPLETADA ✔ (structlog JSON DEV/PROD)
```

### Archivos completados ✅
- `src/config.py` — LLM con fallback Gemini→Groq
- `src/agents/state.py` — TrustScoreState TypedDict
- `src/agents/nodes.py` — node_validate_consistency
- `src/agents/prompts/risk_validator.md` — System prompt del validador
- `src/agents/graph.py` — Grafo LangGraph compilado con conditional edges
- `src/tools/pdf_parser.py` — parse_pdf() con pypdf
- `src/domain/payslip.py` — PayslipNormalizer (normalize_name, extract_salary_mentions, is_document_readable)
- `src/domain/rules.py` — Reglas bolivianas (umbrales, salary_discrepancy_level, risk_score_to_status)
- `src/ml/predictor.py` — load_model, predict_risk, build_features
- `src/ml/trainer.py` — generate_synthetic_data, train_model (XGBoost, AUC-ROC: 0.8671)
- `data/models/risk_model.joblib` — Modelo entrenado (2000 muestras sintéticas bolivianas)
- `src/persistence/repository.py` — init_db, save_result, get_result (SQLite)
- `main.py` — CLI entry point (--pdf, --salary, --loan, --name, --employer)
- `tests/test_agent.py` — 30 tests (100% pass)
- `conftest.py` — PYTHONPATH para pytest

### Archivos pendientes ❌
- `src/api/main.py` (Fase 4)
- Conectar `repository.py` al pipeline completo (Fase 3B)

---

## Reglas de Arquitectura

### 1. Un nodo = una responsabilidad
Cada función en `nodes.py` hace exactamente una cosa.
`node_validate_consistency` valida. `node_predict_risk` predice.
No mezcles lógica de validación con lógica de persistencia.

### 2. El estado es la única fuente de verdad
Todos los datos fluyen a través de `TrustScoreState`.
Los nodos reciben estado, retornan un dict con los campos a actualizar.
Nunca uses variables globales para pasar datos entre nodos.

### 3. Los errores van al estado, no a excepciones
```python
# ✅ CORRECTO
return {"error": str(e), "validation_status": "MANUAL_REVIEW"}

# ❌ INCORRECTO
raise ValueError("El PDF está vacío")
```
Las excepciones dentro de un nodo crashean el grafo.
Los errores en el estado permiten que el grafo tome decisiones (conditional edges).

### 4. Paths siempre con pathlib
```python
# ✅ CORRECTO
from pathlib import Path
prompt_path = Path(__file__).parent / "prompts" / "risk_validator.md"

# ❌ INCORRECTO
import os
prompt_path = os.path.join(os.path.dirname(__file__), "prompts", "risk_validator.md")
```

### 5. API keys solo desde .env
```python
# ✅ CORRECTO
import os
from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

# ❌ NUNCA
api_key = "AIzaSy..."
```

### 6. Type hints en todas las funciones
```python
# ✅ CORRECTO
def parse_pdf(file_path: Path) -> str:

# ❌ INCORRECTO
def parse_pdf(file_path):
```

---

## Patrones de Referencia

### Cómo está implementado un nodo (seguir este patrón)
Ver: `src/agents/nodes.py` → función `node_validate_consistency`

Estructura siempre:
```python
def node_nombre(state: TrustScoreState) -> dict[str, Any]:
    try:
        # lógica
        return {"campo": valor, "error": None}
    except EspecificError as e:
        return {"validation_status": "MANUAL_REVIEW", "error": str(e)}
    except Exception as e:
        return {"validation_status": "MANUAL_REVIEW", "error": str(e)}
```

### Cómo está configurado el LLM (no reimplementar)
Ver: `src/config.py` → función `get_llm()`
Siempre llama `get_llm()` en lugar de instanciar el LLM directamente.

### Cómo se carga un prompt
Ver: `src/agents/nodes.py` → función `load_prompt()`
Todos los prompts viven en `src/agents/prompts/` como archivos `.md`.

---

## Dominio: Boletas Bolivianas

Los PDFs de este sistema son boletas de pago bolivianas.
El agente debe conocer estos campos para no confundir montos:

| Campo | Descripción | Usar para comparar |
|---|---|---|
| `Haber Básico` | Salario base sin bonos | No (es parcial) |
| `Bono de Antigüedad` | % por años de servicio | No (es adicional) |
| `Total Ganado` | Suma bruta antes de descuentos | Referencia |
| `AFP` | Descuento previsional (~12.71%) | No (es descuento) |
| `RC-IVA` | Impuesto al salario | No (es descuento) |
| `Líquido Pagable` | **Lo que realmente cobra el trabajador** | ✅ SÍ usar este |

**Regla crítica:** Comparar `declared_salary` del formulario contra `Líquido Pagable` del PDF.
El margen de tolerancia es ±5%. Discrepancia >10% = REJECTED.

---

## Variables de Entorno Requeridas

```bash
# .env
GOOGLE_API_KEY=tu_key_de_google_ai_studio
GROQ_API_KEY=tu_key_de_groq
```

El agente NUNCA debe mostrar ni logear el valor de estas variables.

---

## Comandos Útiles

```bash
# Instalar dependencias
pip install -r requirements.txt

# Ejecutar validación (cuando main.py esté implementado)
python main.py --pdf data/raw/boleta_ejemplo.pdf --salary 5000 --name "Juan Pérez"

# Correr tests
pytest tests/ -v

# Verificar que el LLM conecta
python -c "from src.config import get_llm; llm = get_llm(); print('LLM OK:', type(llm).__name__)"
```

---

## Qué NO hacer

| ❌ Prohibido | ✅ Alternativa |
|---|---|
| Modificar `config.py` sin pedirlo | Preguntar antes de tocar archivos marcados como estables |
| Hardcodear salarios o nombres de prueba | Usar `data/raw/` para archivos de prueba |
| Instalar librerías nuevas sin avisar | Notificar y pedir aprobación antes de `pip install` |
| Escribir SQL con f-strings | Usar parámetros `?` en sqlite3 |
| Mezclar español e inglés en el mismo módulo | Docstrings en español, código (variables/funciones) en inglés |
| Crear archivos fuera de la estructura definida | Consultar antes de crear nuevas carpetas |

---

## Glosario

| Término | Significado en este proyecto |
|---|---|
| **TrustScore** | Nombre del producto/sistema completo |
| **LangGraph** | Framework de orquestación (grafo de decisiones) |
| **Nodo** | Función Python que procesa y transforma el estado |
| **Estado** | `TrustScoreState` — el dict que fluye entre nodos |
| **Validador** | El nodo LLM que cruza formulario vs PDF |
| **Risk Score** | El float 0.0-1.0 que produce XGBoost |
| **Boleta** | Payslip / comprobante de sueldo boliviano |
| **MANUAL_REVIEW** | Estado de fallback cuando el sistema no puede decidir |