# Brawlyzer

Asistente de draft para Brawl Stars. Eliges el mapa, vas baneando y pickeando
brawlers (los tuyos y los del rival) y la app recomienda bans y picks, y con el
draft cerrado calcula una probabilidad de victoria para cada equipo.

> Proyecto no oficial, sin relación con Supercell. Brawl Stars y sus imágenes son
> propiedad de Supercell.

## Qué hace

- **Mapa:** al elegirlo (el catálogo incluye 18 mapas de 6 modos: Gem Grab, Brawl
  Ball, Knockout, Bounty, Heist y Hot Zone) se calculan los bans recomendados.
- **Bans:** 3 por equipo.
- **Picks:** 3 por equipo con el orden 1-2-2-1-1-2; se puede elegir qué equipo
  empieza. En cada turno se muestran los mejores picks con el motivo de cada uno.
- **Resultado:** con el draft completo, probabilidad de victoria de cada equipo y
  una nota con los puntos flojos de la composición.
- **Historial:** guardar, cargar y borrar drafts.
- **Perfil por tag (opcional):** con una clave de la API de Supercell, carga tu
  perfil y permite limitar las recomendaciones a tus brawlers con poder 11 o más.

## Cómo funciona la IA

Está en `project/backend/services/ia_propia.py` y combina un modelo con reglas.

**Modelo.** Un `RandomForestClassifier` de scikit-learn con 250 árboles y 269
variables de entrada: brawlers de cada equipo (105 por lado), mapa (34), terreno
(5), modo del mapa (6) y número de brawlers de cada rol en cada equipo (7 por
lado). Devuelve la probabilidad de victoria. El entrenamiento no forma parte de
este repositorio: solo está el modelo ya entrenado.

**Reglas.** Hechas a mano en el mismo archivo:
- 7 roles (Tank, Anti-Tank, Sniper, Thrower, Control, Support, Sp./A) y el rol de
  cada brawler.
- Qué roles counterean a cuáles y qué roles hacen sinergia entre sí.
- Atributos de cada mapa (terreno) y bonus por modo, por ejemplo daño a caja en
  Atraco.

**Puntuación de un candidato.**
1. El modelo da tres probabilidades: del brawler solo, en ese mapa y en la
   situación real del draft (mapa + aliados + enemigos).
2. Las reglas generan un multiplicador, que se amortigua cuanto más seguro está el
   modelo (`max(0.4, 1 - |prob - 50| / 40)`).
3. La puntuación final es la probabilidad de la situación real por esos
   multiplicadores, con +3 % por cada rival al que counterea y -10 % por cada
   rival que lo counterea.

**Fases del draft.** Con 0 brawlers conocidos (apertura) pesa más el brawler fuerte
en ese mapa. En el desarrollo se equilibran counters y sinergia, y con 5 o más
conocidos (cierre) los counters pesan 1,5 y la sinergia 0,5. Los bans usan el mismo
motor, evaluando qué le conviene al equipo rival.

### Modelo incluido en el repositorio

`project/backend/ml_model/ia_brawl_stars.pkl` (~40 MB) es una versión comprimida
(LZMA) y solo de inferencia del modelo original, que pesa ~975 MB. Según
`ml_model/LEEME.txt` da las mismas predicciones, pero no sirve para reentrenar ni
para ver la importancia de variables.

## Stack

| Parte | Tecnología |
|---|---|
| Frontend | React 19, Tailwind CSS 3, shadcn/ui, CRACO |
| Backend | FastAPI 0.110, Uvicorn |
| IA | scikit-learn 1.9, pandas, numpy, joblib |

## Estructura

```
README.md
project/
├── iniciar_proyecto.bat      # arranque con doble clic (Windows)
├── backend/
│   ├── server.py             # rutas de la API
│   ├── services/
│   │   ├── ia_propia.py      # motor de IA (modelo + reglas): el que se usa
│   │   ├── coach.py          # motor heurístico anterior (no se usa ahora)
│   │   └── brawl_api.py      # cliente de la API oficial de Supercell
│   ├── data/                 # catálogo de brawlers, mapas y tier list
│   ├── ml_model/             # modelo (.pkl) y columnas de entrenamiento
│   └── scripts/              # descarga de imágenes, fuentes y modelo
└── frontend/
    └── src/
        ├── pages/DraftCoach.jsx
        └── components/
```

## Instalación

**Requisitos:** Python (probado con 3.14), Node.js y conexión a internet la primera
vez (dependencias, imágenes y fuentes).

**Windows:** doble clic en `project\iniciar_proyecto.bat`. La primera vez crea el
entorno de Python, instala dependencias de Python y npm, descarga imágenes y
fuentes y arranca backend y frontend. Se abre en http://localhost:3000. El `.bat`
busca un Python que funcione (`py -3`, luego `python`, luego la carpeta de usuario).

**Manual (cualquier sistema):**

```bash
# Backend
cd project/backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn server:app --reload --port 8000

# Frontend (otra terminal)
cd project/frontend
npm install --legacy-peer-deps
cp .env.example .env
npm start
```

## Configuración

Backend (`project/backend/.env`):

| Variable | Para qué sirve |
|---|---|
| `CORS_ORIGINS` | Orígenes permitidos (tu frontend). |
| `BRAWL_API_KEY` | Clave de https://developer.brawlstars.com, ligada a tu IP. Opcional: solo para el perfil por tag. |
| `ASSETS_BASE_URL` | Desde dónde carga el frontend las imágenes. |
| `IA_MODEL_DIR` | Carpeta alternativa con los `.pkl`. |
| `IA_MODEL_URL` / `IA_MODEL_SHA256` | Descargar el modelo desde un enlace y verificarlo. |

Frontend (`project/frontend/.env`): `REACT_APP_BACKEND_URL` (por defecto
`http://localhost:8000`). Los banners de publicidad solo se muestran si se
configura AdSense (ver `components/AdBanner.jsx`).

## API

Todas las rutas cuelgan de `/api`. La documentación interactiva de FastAPI está en
http://localhost:8000/docs.

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/` | Comprobar que el backend responde |
| GET | `/api/brawlers` | Catálogo de brawlers |
| GET | `/api/maps` | Mapas y modos |
| POST | `/api/draft/recommend` | Mejores picks y bans para el estado actual |
| POST | `/api/draft/evaluate` | Probabilidad de victoria con el draft cerrado |
| GET | `/api/player/{tag}` | Perfil del jugador (requiere `BRAWL_API_KEY`) |
| GET | `/api/player/{tag}/battlelog` | Últimas partidas (requiere `BRAWL_API_KEY`) |
| POST | `/api/drafts/save` | Guardar un draft |
| GET | `/api/drafts` | Listar drafts guardados |
| DELETE | `/api/drafts/{id}` | Borrar un draft |

## Qué hay en el repositorio

`venv`, `node_modules`, las imágenes (`backend/static`) y las fuentes descargadas no
se suben: se generan la primera vez. El modelo ligero sí está incluido, así que
tras clonar funciona sin copiar nada. Las dependencias de Python están fijadas a las
versiones con las que se probó, porque el modelo depende de la versión de
scikit-learn. GitHub rechaza archivos de más de 100 MB.

## Limitaciones conocidas

- Los drafts guardados viven en memoria (`_DRAFTS_STORE` en `server.py`): se
  pierden al reiniciar el backend.
- El catálogo tiene 107 brawlers, pero el modelo no conoce a Nori ni a Wendy, y
  Cosmo tiene rol asignado pero no entra en el modelo. Esos brawlers se ignoran en
  el cálculo y no se recomiendan.
- Los roles, counters y sinergias están escritos a mano en `ia_propia.py` y hay que
  actualizarlos a mano cuando cambia el meta o salen brawlers nuevos.
- `services/coach.py` y `data/meta.py` son del motor anterior; se conservan por si
  se quiere volver a él cambiando un import en `server.py`.

## Problemas frecuentes

**"El sistema no puede encontrar el archivo ...WindowsApps\python.exe"**
`python` apunta a un atajo de la Microsoft Store que no funciona. El `.bat` ya lo
esquiva. Si no encuentra ningún Python, instálalo desde python.org o apaga los
alias `python.exe` y `python3.exe` en Configuración > Aplicaciones > Configuración
avanzada de aplicaciones > Alias de ejecución de aplicaciones.

**Las recomendaciones no funcionan**
La consola del backend debe decir "IA propia cargada correctamente". Si no,
comprueba que `project/backend/ml_model/` tiene los dos `.pkl` (ver `LEEME.txt`).
