# Cómo trabajamos en el repositorio

## Ramas

| Rama | Para qué |
|---|---|
| `main` | Versión estable que se entrega. Nadie sube directo aquí. |
| `develop` | Donde se integra el trabajo de las tres áreas. |
| `datos/<tema>` | Trabajo del Área 1, por ejemplo `datos/unidades-dem` |
| `modelo/<tema>` | Trabajo del Área 2, por ejemplo `modelo/random-forest` |
| `backend/<tema>` | Trabajo del Área 3A, por ejemplo `backend/endpoint-predecir` |
| `frontend/<tema>` | Trabajo del Área 3B, por ejemplo `frontend/mapa-leaflet` |

## Flujo de cada tarea

1. Actualiza tu copia: `git checkout develop && git pull`
2. Crea tu rama: `git checkout -b datos/lluvia-ideam`
3. Trabaja y haz commits pequeños: `git add . && git commit -m "datos: agrega precipitación diaria 2010-2025"`
4. Sube la rama: `git push -u origin datos/lluvia-ideam`
5. Abre un pull request hacia `develop` y pide revisión a **otro** compañero.
6. Cuando se aprueba, se fusiona. Antes de cada entrega al profesor, `develop` se fusiona a `main`.

## Mensajes de commit

Empieza con el área: `datos:`, `modelo:`, `backend:`, `frontend:`, `docs:` o `tests:`. Escríbelos en español y en presente, por ejemplo `modelo: agrega validación GroupKFold`.

## Reglas

- Cada quien trabaja dentro de sus carpetas. Si necesitas tocar las de otro, avísale.
- No subas archivos de más de 50 MB (DEM grandes, PPTX). Ponlos en Drive y deja el enlace en `data/raw/FUENTES.md`.
- No subas contraseñas ni claves. Usa un archivo `.env`, que ya está en `.gitignore`.
- Los notebooks se nombran con el número del área: `01_exploracion_morfometria.ipynb`, `02_comparacion_modelos.ipynb`.
- Las tareas se manejan como *issues* en GitHub con la etiqueta de su área.
