# Frontend de SIAT-Pamplona (React + Vite + Tailwind)

Las consultas (mapa, ficha, modelos, simulador) son públicas. Solo entrenar, activar
modelos y cargar datos piden iniciar sesión como analista.

## Cómo correr todo en local

Terminal 1, la API con el modelo real (desde la raíz del repositorio):

```powershell
conda activate siat-pamplona
$env:SIAT_MODO_DEMO = "0"; uvicorn app.backend.main:app --reload
```

Terminal 2, la página:

```powershell
cd app/frontend
npm install      # solo la primera vez
npm run dev
```

Abre http://localhost:5173. Vite reenvía `/api` a la API en http://localhost:8000
(`vite.config.ts`).
