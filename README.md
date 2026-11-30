# Profesor de Lenguas · Business English for Managers

Plataforma en Python para que **profesionales de nivel gerencial** desarrollen su inglés de negocios en las cuatro habilidades: **Reading, Listening, Speaking y Writing**. Parte de una **evaluación de nivel en contextos laborales** y continúa con práctica basada en situaciones reales de gestión: reuniones y presentaciones, correos y negociación, KPIs y reportes, y operaciones e industria.

Está construida con [Flet](https://flet.dev) (Python + Flutter), de modo que el mismo código se compila para **Windows** e **iOS**. Toda la interfaz se presenta **primero en inglés**, con un botón **"Ver traducción"** para consultar el español cuando sea necesario.

| Escritorio | Celular |
|---|---|
| ![Panel ejecutivo](docs/screenshots/desktop-dashboard.png) | ![Panel en celular](docs/screenshots/phone-dashboard.png) |
| ![Simulación de reunión](docs/screenshots/desktop-meeting.png) | ![Simulación de reunión en celular](docs/screenshots/phone-meeting.png) |
| ![Revisión de un correo a proveedor](docs/screenshots/desktop-writing.png) | |
| ![Noticia de negocios con herramientas de estudio](docs/screenshots/desktop-reading.png) | |

*(Las capturas usan datos de ejemplo.)*

---

## Propuesta

- **Diseño corporativo:** paleta azul marino, gris pizarra y blanco; panel ejecutivo con indicadores (nivel global, racha, sesiones de la semana y vocabulario pendiente); sin elementos lúdicos.
- **Perfil profesional:** cargo, sector y temas prioritarios. El coach de IA usa este perfil para adaptar noticias, simulaciones de reunión, *role-plays*, consignas y retroalimentación.
- **Coach ejecutivo de IA:** además de la gramática y el vocabulario, evalúa el **registro y el tono profesional** (formalidad, lenguaje diplomático y claridad para una audiencia directiva).

## Módulos

| Módulo | Descripción |
|---|---|
| **1. Evaluación de nivel** | Test adaptativo de 42 preguntas (A1–C2) en contextos laborales: correos, reuniones, informes y avisos de planta. Ajusta la dificultad según las respuestas (entre 8 y 24 preguntas) y cierra con una breve presentación profesional escrita, evaluada por la IA. Resultado: nivel CEFR **por habilidad** y un **plan de desarrollo semanal**. |
| **2. Reading** (gratuito) | Noticias reales vía RSS de **BBC Business, The Guardian Business, NPR Business, MINING.COM, BBC Technology, BBC World, UN News y GOV.UK**, con su **nivel estimado**. Herramientas **gratuitas, sin tokens**: traducción párrafo por párrafo (MyMemory), **vocabulario clave** detectado automáticamente según tu nivel con definiciones (Free Dictionary API), búsqueda de cualquier palabra y un **ejercicio de vocabulario en contexto**. Además: biblioteca de textos de negocios (A1–C1) sin conexión. **Opcional con IA** (solo si tú lo eliges y consume tokens): adaptar el artículo a tu nivel, resumen ejecutivo, vocabulario y preguntas avanzadas. |
| **3. Listening** | **Simulaciones de reunión:** diálogos realistas entre dos participantes (por ejemplo, un gerente de planta y una controller financiera), generados para tu cargo y nivel y leídos con **dos voces** distintas. También incluye reportajes de negocios a tu nivel, la biblioteca y la radio real (NPR News Now). Después de cada audio indicas cuánto entendiste y recibes la explicación, el lenguaje clave y la transcripción por participante. |
| **4. Speaking** | **Pronunciation:** frases que un gerente dice en el trabajo; grabas tu voz y la app marca las palabras que no se reconocieron, con indicaciones de pronunciación. **Role-plays:** abrir una reunión, presentar KPIs, negociar con un proveedor o explicar un incidente al directorio. Recibes corrección, una versión más profesional y una evaluación del impacto de tu respuesta. |
| **5. Writing** | Consignas de gestión por nivel: correos formales, actas de reunión, resúmenes ejecutivos, informes de incidente, casos de negocio y correos de negociación. **Ejemplo profesional (gratis):** debajo de cada tarea, una carta modelo del mismo tipo con su estructura marcada y las **expresiones clave explicadas** (qué significan y por qué se usan); el botón **New example** muestra otra. **Opcional con IA:** nota, nivel estimado, evaluación del tono profesional, texto corregido, errores explicados y vocabulario más preciso. |
| **Complementos** | Panel con indicadores, progreso por habilidad, historial, libreta de vocabulario con repaso espaciado (sistema Leitner) y tema claro u oscuro. |

El nivel se ajusta automáticamente: cada actividad suma o resta puntos y, al llegar a 100, se avanza al nivel siguiente (o se ajusta hacia abajo si el desempeño lo indica).

---

## Claves de API (qué necesitas)

La app funciona sin claves: evaluación de nivel, **Reading completo** (noticias, traducción, vocabulario y ejercicios), biblioteca, audios, cuestionarios y vocabulario. Las funciones de IA son **opcionales**: solo se ejecutan cuando presionas sus botones y consumen tokens de tu propia cuenta.

| Servicio | Para qué | ¿Obligatorio? |
|---|---|---|
| **Anthropic (Claude)** | Coach de IA: correcciones, explicaciones, noticias adaptadas, simulaciones de reunión y plan de desarrollo | Sí, para las funciones de IA. Créala en <https://console.anthropic.com/settings/keys> |
| **OpenAI** | Transcribir tu voz en Speaking (y voces "premium" opcionales) | Solo para Speaking. Alternativa gratis en Windows: Whisper local (ver abajo) |
| Voces Microsoft Edge | Audios de Listening y pronunciación | No requiere clave (gratis) |
| MyMemory | Traducción en Reading | Gratis, sin cuenta (~5.000 caracteres/día; ~50.000 si registras un correo en Settings) |
| Free Dictionary API | Definiciones en Reading | Gratis, sin cuenta |

Las claves y el perfil profesional se configuran en **Settings** dentro de la app y se guardan **solo en tu dispositivo**.

**Costo aproximado de la IA opcional** (se cobra a tu cuenta de API de Anthropic, aparte de cualquier plan de Claude.ai): con Claude Opus 5.5, entre USD 0,03 y 0,10 por acción, según su tamaño. En Settings puedes elegir **Sonnet 5.5** (aprox. la mitad) o **Haiku 5.5** (menos de un centavo). Sin clave, la app no usa tu cuenta.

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

## Usar en Mac (la forma más simple)

1. Instala Python 3.12 o superior desde <https://www.python.org/downloads/macos/> (solo la primera vez).
2. Descarga el proyecto (con `git clone` o desde **Code → Download ZIP**) y abre la carpeta.
3. Haz **doble clic en `abrir-mac.command`**.
   - Si macOS indica que no puede verificar el desarrollador: **clic derecho → Abrir → Abrir**.
   - La primera vez instala los componentes (2-5 minutos) y descarga la ventana de la app; las siguientes veces abre en segundos.
4. Si la app no abre, el lanzador muestra el error y guarda un registro en `~/.profesor-de-lenguas/launcher.log`.

Alternativa desde Terminal, dentro de la carpeta del proyecto:

```bash
bash abrir-mac.command
```

## Descargar la app (Mac y Windows)

Enlaces directos a la **última versión publicada**:

- **Mac:** <https://github.com/RodrigoAvila321/Profesor-de-lenguas/releases/latest/download/ProfesorDeLenguas-macOS.zip>
  Descomprime y arrastra la app a **Aplicaciones**. Como no está firmada con una cuenta de Apple Developer, la primera vez macOS la bloquea: abre **Ajustes del Sistema → Privacidad y seguridad** y presiona **Abrir igualmente**. Si macOS indica que la app "está dañada", ejecuta en la Terminal `xattr -dr com.apple.quarantine "/Applications/Profesor de Lenguas.app"`.
- **Windows:** <https://github.com/RodrigoAvila321/Profesor-de-lenguas/releases/latest/download/ProfesorDeLenguas-Windows.zip>
  Descomprime la carpeta completa y ejecuta el `.exe`. Si Windows SmartScreen la detiene, elige **Más información → Ejecutar de todas formas**.

Todas las versiones y sus novedades: <https://github.com/RodrigoAvila321/Profesor-de-lenguas/releases>

## Actualizaciones desde la app

La app se actualiza **solo cuando presionas el botón** *Check for updates* (menú lateral, barra superior en celular o **Settings → App updates**):

- **Actualización rápida:** si la nueva versión solo cambia el código de la app, se descarga en segundos, se verifica (SHA-256) y queda activa al cerrar y volver a abrir la app. Tu progreso, vocabulario y ajustes se conservan.
- **Instalador completo:** si la versión requiere componentes nuevos (por ejemplo, otra versión de Flet), la app lo indica y ofrece descargar el instalador de Mac o Windows.
- **Protección:** si una actualización no logra iniciar, la app vuelve automáticamente a la versión incluida en el instalador y lo informa.

### Publicar una versión nueva (mantenimiento)

1. Sube la versión en `src/profesor/__init__.py` (`__version__`) y en `pyproject.toml`.
2. Agrega las novedades en `release-notes.json` (inglés y español).
3. Si cambiaste dependencias, `src/main.py`, permisos o íconos, sube `RUNTIME_VERSION` en `src/main.py` y `REQUIRES_RUNTIME` en `src/profesor/__init__.py` (así la app pedirá el instalador completo).
4. En GitHub: **Actions → Build apps → Run workflow**, marca **release** y confirma. GitHub Actions compila Mac y Windows, genera el paquete de actualización, crea la etiqueta `v<versión>` y publica el *Release*. (Subir una etiqueta `v1.3.0` con git produce el mismo resultado.)

## Biblioteca de cartas profesionales

Las cartas de ejemplo de Writing están en [`src/profesor/content/letters.json`](src/profesor/content/letters.json). La app descarga ese archivo desde GitHub (rama principal), lo guarda en el equipo y lo usa sin conexión; si no hay internet, usa la copia incluida en la app. Para agregar cartas basta con sumarlas a ese archivo y subirlo: las apps las verán en su próxima sincronización, sin publicar una versión nueva.

Cada carta indica su tipo (`category`), nivel, contexto (inglés y español), asunto, saludo, párrafos con su función (`role`), cierre, firma y las frases clave con su significado y el motivo de su uso, en inglés y español. Las pruebas verifican que cada frase explicada aparezca literalmente en su carta.

## Compilar para Windows

**Opción A, sin instalar nada:** descarga la versión publicada (ver "Descargar la app") o ejecuta **Actions → Build apps → Run workflow**.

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
    config.py                # rutas y ajustes (perfil profesional, claves, proveedores, voces)
    db.py                    # SQLite: niveles, historial, vocabulario
    levels.py                # niveles CEFR, test adaptativo, reglas de progreso
    content/                 # evaluación de nivel, biblioteca y consignas de negocios
    services/
      ai.py                  # coach ejecutivo de IA (Claude, salidas estructuradas JSON)
      schemas.py             # esquemas de respuesta (inglés + traducción *_es)
      speech.py              # voz -> texto (OpenAI / Whisper local), texto -> voz y diálogos a dos voces
      news.py                # noticias reales vía RSS + extracción del artículo
    ui/
      app.py                 # navegación (menú lateral / barra inferior)
      theme.py               # identidad visual corporativa (azul marino, pizarra, blanco)
      widgets.py             # "Ver traducción", quiz, tarjetas, reproductor
      views/                 # home, placement, reading, listening, speaking, writing, vocabulary, settings
tests/                       # pruebas (pytest)
.github/workflows/build.yml  # pruebas + compilación Windows / iOS
```

**Cambiar de proveedor de IA más adelante:** toda la app habla con la clase `Tutor` (`services/ai.py`). Para usar otro modelo basta con implementar `LLMProvider.generate_json(...)`; las pantallas no cambian.

**Distribuir la app a otras personas:** hoy cada usuario pone su propia clave. Para publicarla en las tiendas conviene mover las llamadas de `services/ai.py` y `services/speech.py` a un pequeño servidor propio, para no exponer las claves en la app.

---

## Privacidad y contenido

- Tu progreso, tus claves y el caché de traducciones se guardan localmente (en Mac, en `~/.profesor-de-lenguas`; en Windows, en `%USERPROFILE%\.profesor-de-lenguas`; en iOS, en el almacenamiento privado de la app).
- Para traducir y definir palabras en Reading, el texto se envía a MyMemory y la palabra a Free Dictionary API.
- Los textos que escribes y tus grabaciones se envían a Anthropic / OpenAI solo cuando pides una corrección.
- Las noticias se descargan desde los feeds RSS públicos de cada medio y se muestran para **estudio personal**, siempre con enlace a la fuente original. Antes de distribuir la app, revisa los términos de uso de cada medio.

## Créditos de datos

- Lista de frecuencia de palabras: [wordfreq](https://github.com/rspeer/wordfreq) de Robyn Speer, datos bajo licencia CC BY-SA 4.0 (`src/profesor/content/word_frequency.txt`).
- Traducción: [MyMemory](https://mymemory.translated.net/) · Definiciones: [Free Dictionary API](https://dictionaryapi.dev/).

## Limitaciones conocidas

- La corrección de pronunciación se basa en lo que entiende el reconocimiento de voz (palabras mal reconocidas), no en un análisis fonético sonido por sonido.
- La grabación de voz funciona en las apps de Windows e iOS, pero no en la vista web.
- VOA Learning English no se incluyó porque la continuidad de sus feeds es incierta desde 2025.
