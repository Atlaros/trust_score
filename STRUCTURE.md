# Estructura del Proyecto Trust Score

```
trust_score/
├── .env                    # Variables de entorno (API keys, etc.)
├── .gitignore
├── main.py                 # Punto de entrada principal
├── Prompt.md               # Especificación del agente de riesgo
├── README.md
├── requirements.txt        # Dependencias Python
├── STRUCTURE.md            # Este archivo
│
├── data/                   # Datos del proyecto
│   ├── raw/                # Datos crudos sin procesar
│   ├── processed/          # Datos procesados
│   └── models/             # Modelos entrenados guardados
│
├── notebooks/              # Jupyter notebooks de análisis
│   ├── 01_eda.ipynb        # Exploratory Data Analysis
│   └── 02_proto_graph.ipynb # Prototipo del grafo
│
├── src/                    # Código fuente principal
│   ├── __init__.py
│   ├── config.py           # Configuración
│   │
│   ├── agents/             # Agentes LangGraph
│   │   ├── __init__.py
│   │   ├── graph.py        # Definición del grafo
│   │   ├── state.py        # Estado del agente
│   │   ├── nodes.py        # Nodos del grafo
│   │   └── prompts/        # Prompts en Markdown
│   │       └── risk_validator.md
│   │
│   ├── ml/                 # Machine Learning
│   │   ├── __init__.py
│   │   ├── trainer.py      # Entrenamiento de modelos
│   │   └── predictor.py    # Predicción
│   │
│   └── tools/              # Herramientas auxiliares
│       ├── __init__.py
│       ├── pdf_parser.py   # Parser de PDFs
│       └── web_search.py   # Búsqueda web
│
└── tests/                  # Tests unitarios
    └── test_agent.py
```

## Descripción de Carpetas

| Carpeta | Propósito |
|---------|-----------|
| `data/raw` | Datos originales sin transformar |
| `data/processed` | Datos limpios y listos para entrenar |
| `data/models` | Modelos ML serializados |
| `notebooks` | Experimentación y análisis exploratorio |
| `src/agents` | Lógica del agente de riesgo (LangGraph) |
| `src/ml` | Pipeline de entrenamiento y predicción |
| `src/tools` | Utilidades (PDF, búsqueda web) |
| `tests` | Pruebas automatizadas |
