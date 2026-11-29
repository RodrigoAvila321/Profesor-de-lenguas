# Profesor de Lenguas 🇬🇧

App en Python para aprender **inglés** que trabaja las cuatro habilidades —**Reading, Listening, Speaking y Writing**— a partir de una **prueba de nivelación**. Está hecha con [Flet](https://flet.dev) (Python + Flutter), así que el mismo código se compila para **Windows** e **iOS**.

Todo aparece **primero en inglés**, con un botón **"Ver traducción"** para mostrar el español cuando no entiendes algo.

| Escritorio | Celular |
|---|---|
| ![Inicio](docs/screenshots/desktop-home.png) | ![Inicio en celular](docs/screenshots/phone-home.png) |
| ![Corrección de Writing](docs/screenshots/desktop-writing.png) | ![Reading con noticias](docs/screenshots/phone-reading.png) |
| ![Listening con explicación](docs/screenshots/desktop-listening.png) | |

*(Las capturas usan datos de ejemplo.)*

---

## Qué hace cada módulo

| Módulo | Qué hace |
|---|---|
| **1. Prueba de nivelación** | Test adaptativo de 42 preguntas (A1–C2) de gramática, vocabulario, lectura y audio: sube o baja de nivel según tus respuestas (entre 8 y 24 preguntas). Luego escribes un texto corto que evalúa la IA. Resultado: tu nivel CEFR **por habilidad** y un **plan de estudio semanal** personalizado. |
| **2. Reading** | Noticias reales vía RSS de **BBC, NPR, The Guardian, UN News, NASA y GOV.UK**. Estima el nivel de cada artículo, permite **adaptarlo a tu nivel** con IA, traducirlo párrafo por párrafo, generar glosario y preguntas, y al final eliges **Easy / Just right / Hard**. Incluye además una biblioteca de textos por nivel que funciona sin internet. |
| **3. Listening** | Elige un titular y la IA escribe un **reportaje de radio a tu nivel**, leído con voz neural (normal o lenta). También hay audios de la biblioteca y la **radio real** (NPR News Now) para niveles avanzados. Respondes **"¿Entendiste?"** y, si fue difícil, la IA te explica qué quiso decir: resumen simple, frases clave y traducción oración por oración. |
| **4. Speaking** | **Read aloud:** escuchas el modelo, grabas tu voz y la app marca en rojo las palabras que no se entendieron, con consejos de pronunciación. **Conversation:** respondes una pregunta en voz alta y la IA corrige tu gramática y vocabulario, te muestra cómo lo diría un nativo y te hace una pregunta de seguimiento. |
| **5. Writing** | Consignas por nivel (correo, ensayo, reseña…) o escritura libre. Recibes nota, nivel estimado, **texto corregido**, lista de errores con explicación y **sugerencias para ampliar tu vocabulario** (sinónimos, *collocations*, *phrasal verbs*). |
| **Extras** | Progreso por habilidad, racha de días, historial, **libreta de vocabulario** con repaso por tarjetas (sistema Leitner) y tema claro/oscuro. |

El nivel se ajusta solo: cada actividad suma o resta puntos y al llegar a 100 subes de nivel (o bajas si te cuesta demasiado).

---

## Claves de API (qué necesitas)

La app funciona sin claves en modo básico: prueba de nivel, biblioteca de textos, audios, quizzes y vocabulario. Para las funciones de IA:

| Servicio | Para qué | ¿Obligatorio? |
|---|---|---|
| **Anthropic (Claude)** | Correcciones, explicaciones, adaptar noticias, plan de estudio | Sí, para las funciones de IA. Créala en <https://console.anthropic.com/settings/keys> |
| **OpenAI** | Transcribir tu voz en Speaking (y voces "premium" opcionales) | Solo para Speaking. Alternativa gratis en Windows: Whisper local (ver abajo) |
| Voces Microsoft Edge | Audios de Listening y pronunciación | No requiere clave (gratis) |

Las claves se pegan en **Settings** dentro de la app y se guardan **solo en tu dispositivo**.

**Costo aproximado:** con Claude Opus 5.5 (el modelo por defecto), cada corrección o explicación cuesta del orden de 1 a 5 centavos de dólar. En Settings puedes elegir **Sonnet 5.5** o **Haiku 5.5** si quieres algo más barato.

---

## Ejecutar en tu computador (desarrollo)

Requisitos: Python 3.10 o superior.

```bash
git clone https://github.com/rodrigoavila321/profesor-de-lenguas.git
```

```bash
cd profesor-de-lenguas
```

```bash
python -m venv .venv
```

En Windows activa el entorno con `.venv\Scripts\activate`; en macOS/Linux, con `source .venv/bin/activate`.

```bash
pip install -e . flet-cli==1.1.4 flet-desktop==1.1.4 pytest
```

```bash
flet run src/main.py
```

Correr las pruebas:

```bash
pytest -q
```

### Reconocimiento de voz gratis en Windows (opcional)

```bash
pip install faster-whisper
```

Luego, en **Settings → Speech recognition**, elige *Whisper local*. La primera vez descarga el modelo (~150 MB). Para incluirlo en el instalador de Windows, descomenta la sección `[tool.flet.windows]` en `pyproject.toml`.

---

## Descargar / compilar para Windows

**Opción A, sin instalar nada (GitHub Actions):**
1. Ve a la pestaña **Actions** del repositorio → **Build apps** → **Run workflow**.
2. Cuando termine, descarga `ProfesorDeLenguas-Windows.zip` en *Artifacts*.
3. Descomprime y ejecuta `Profesor de Lenguas.exe`.

Si creas un tag (`git tag v1.0.0` y luego `git push --tags`), el workflow además publica un **Release** con los instaladores.

**Opción B, en tu PC con Windows** (necesitas Visual Studio 2022 con "Desarrollo para el escritorio con C++"):

```bash
flet build windows
```

El resultado queda en `build/windows/`.

---

## Instalar en iPhone (iOS)

Apple exige que toda app esté **firmada** para instalarse en un iPhone. Tienes tres caminos:

| Camino | Qué necesitas | Duración |
|---|---|---|
| **Mac + Apple ID gratis** | Una Mac con Xcode y tu iPhone por cable | La app caduca a los **7 días** (se reinstala) |
| **Mac + Apple Developer Program** | USD 99 al año | Sin caducidad; permite **TestFlight** y App Store |
| **GitHub Actions** (incluido) | Nada | Genera un `.xcarchive` **sin firmar**, que después firmas en una Mac con Xcode (*Window → Organizer*) |

Para compilar en una Mac:

```bash
flet build ipa --ios-team-id TU_TEAM_ID
```

Para probar en el simulador:

```bash
flet build ios-simulator
```

El permiso del micrófono ya está configurado en `pyproject.toml` (`NSMicrophoneUsageDescription`).

> **Si la compilación de iOS falla** por un paquete sin versión para iOS (por ejemplo `aiohttp`, que usa `edge-tts`), cambia en Settings el motor de voz a **OpenAI TTS** y agrega al `pyproject.toml` la línea `edge-tts>=7.4; sys_platform != "ios"` en lugar de `edge-tts>=7.4`.

---

## Estructura del proyecto

```
src/
  main.py                    # punto de entrada (flet run / flet build)
  assets/icon.png            # ícono de la app
  profesor/
    config.py                # rutas y ajustes (claves, proveedores, voces)
    db.py                    # SQLite: niveles, historial, vocabulario
    levels.py                # niveles CEFR, test adaptativo, reglas de progreso
    content/                 # preguntas de nivelación, biblioteca, consignas
    services/
      ai.py                  # tutor de IA (Claude, salidas estructuradas JSON)
      schemas.py             # esquemas de respuesta (inglés + traducción *_es)
      speech.py              # voz -> texto (OpenAI / Whisper local) y texto -> voz
      news.py                # noticias reales vía RSS + extracción del artículo
    ui/
      app.py                 # navegación (menú lateral / barra inferior)
      widgets.py             # "Ver traducción", quiz, tarjetas, reproductor
      views/                 # home, placement, reading, listening, speaking, writing, vocabulary, settings
tests/                       # pruebas (pytest)
.github/workflows/build.yml  # pruebas + compilación Windows / iOS
```

**Cambiar de proveedor de IA más adelante:** toda la app habla con la clase `Tutor` (`services/ai.py`). Para usar otro modelo basta con implementar `LLMProvider.generate_json(...)`; las pantallas no cambian.

**Distribuir la app a otras personas:** hoy cada usuario pone su propia clave. Para publicarla en las tiendas conviene mover las llamadas de `services/ai.py` y `services/speech.py` a un pequeño servidor propio, para no exponer las claves en la app.

---

## Privacidad y contenido

- Tu progreso y tus claves se guardan localmente (en Windows, en `%USERPROFILE%\.profesor-de-lenguas`; en iOS, en el almacenamiento privado de la app).
- Los textos que escribes y tus grabaciones se envían a Anthropic / OpenAI solo cuando pides una corrección.
- Las noticias se descargan desde los feeds RSS públicos de cada medio y se muestran para **estudio personal**, siempre con enlace a la fuente original. Antes de distribuir la app, revisa los términos de uso de cada medio.

## Limitaciones conocidas

- La corrección de pronunciación se basa en lo que entiende el reconocimiento de voz (palabras mal reconocidas), no en un análisis fonético sonido por sonido.
- La grabación de voz funciona en las apps de Windows e iOS, pero no en la vista web.
- VOA Learning English no se incluyó porque la continuidad de sus feeds es incierta desde 2025.
