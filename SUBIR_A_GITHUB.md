# Cómo subir este repositorio a GitHub, paso a paso (Windows)

## 0. Instalar Git (solo la primera vez)
1. Descarga Git desde https://git-scm.com/download/win e instálalo dejando todas las opciones por defecto.
2. Abre **Git Bash** (búscalo en el menú Inicio) y escribe, con tus datos:
```bash
git config --global user.name "Tu Nombre"
git config --global user.email "el-correo-de-tu-cuenta-github@ejemplo.com"
```

## 1. Crear el repositorio vacío en GitHub
1. Entra a https://github.com/new con tu cuenta.
2. En "Repository name" escribe `siat-pamplona`.
3. Déjalo en **Public** o **Private** (si es privado, el profesor también debe ser invitado).
4. **No** marques "Add a README", ni .gitignore, ni licencia.
5. Clic en **Create repository**. Deja esa página abierta.

## 2. Abrir la carpeta en Git Bash
1. En el Explorador de archivos entra a `Desarrollo proyecto\siat-pamplona`.
2. Clic derecho en un espacio vacío → **Open Git Bash here** (en Windows 11: "Mostrar más opciones" → "Open Git Bash here").

## 3. Subir los archivos
Copia y pega estos comandos uno por uno (cambia `TU_USUARIO` por tu usuario de GitHub):
```bash
mkdir -p .github && mv docs/plantilla_pull_request.md .github/pull_request_template.md
git init -b main
git add .
git commit -m "Estructura inicial del repositorio"
git remote add origin https://github.com/TU_USUARIO/siat-pamplona.git
git push -u origin main
```
La primera vez se abre una ventana para iniciar sesión en GitHub: dale **Sign in with your browser** y autoriza.

Luego crea la rama de trabajo compartida:
```bash
git checkout -b develop
git push -u origin develop
```
Recarga la página de GitHub: ya deben aparecer todas las carpetas.

## 4. Invitar a tus compañeros
GitHub → tu repositorio → **Settings** → **Collaborators** → **Add people** → escribe su usuario o correo. Ellos aceptan la invitación desde su correo.

## 5. Proteger la rama main
**Settings** → **Branches** → **Add branch ruleset** (o "Add rule") → nombre de rama `main` → marca **Require a pull request before merging** → guarda.

## 6. Etiquetas y tareas
1. **Issues** → **Labels** → crea `datos`, `modelo`, `backend`, `frontend` y `docs`.
2. **Issues** → **New issue**: crea un issue por cada tarea de `docs/TAREAS.md`, con su etiqueta, y asígnalo a quien le toca.

## 7. Poner los nombres
Edita la tabla de `README.md` con los nombres de tus compañeros (3A y 3B) y súbelo:
```bash
git checkout develop
git add README.md
git commit -m "docs: agrega responsables"
git push
```

## Para tus compañeros
Cada uno, después de aceptar la invitación, hace:
```bash
git clone https://github.com/TU_USUARIO/siat-pamplona.git
cd siat-pamplona
git checkout develop
```
y sigue `CONTRIBUTING.md` (crear su rama `backend/...` o `frontend/...`, subir y abrir pull request).
