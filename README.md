# 🤖 ArcaneBot — Echo Bot para ArcaneChat / DeltaChat (24/7)

Bot de eco ("echobot") para **ArcaneChat** y **DeltaChat**, alojado en
**GitHub Actions** funcionando 24/7, y también desplegable en **Deplexo** y
**Wispbyte** desde el navegador (sin usar la línea de comandos).

- Crea su cuenta automáticamente en el chatmail **arcanechat.me** (anónimo, sin
  teléfono ni email).
- Imprime en los **logs el usuario, la contraseña y el enlace de invitación
  (XDC)** para DeltaChat/ArcaneChat.
- En el **primer contacto** (tras establecerse el cifrado), envía un mensaje de
  **bienvenida con reglas sencillas + el comando `/start`**.
- `/start` inicia el proceso inicial del bot; cualquier otro texto se devuelve
  como **eco**.
- Incluye **icono/avatar** para la cuenta del bot (válido en ArcaneChat y
  DeltaChat, porque es la misma cuenta chatmail).

---

## 📚 Repos de referencia estudiados

| Repo | Qué aportó |
|------|------------|
| [ArcaneChat/arcanebot-cli-py](https://github.com/ArcaneChat/arcanebot-cli-py) | Librería `deltabot-cli` (wrapper de `deltachat2`) para crear bots rápido. |
| [deltachat-bot/echo](https://github.com/deltachat-bot/echo) | El "Hola Mundo" de los bots: el echo bot en varios lenguajes. |
| [simplebot-org/simplebot](https://github.com/simplebot-org/simplebot) | Bot extensible en Python (archivado; usado como referencia de arquitectura). |
| [aidik/delta-chat-ai-bot](https://github.com/aidik/delta-chat-ai-bot) | Ejemplo de bot con `deltachat2` + `.env` + `Dockerfile`, y cómo leer `addr`/`mail_pw`. |
| [adbenitez/deltachat2](https://github.com/adbenitez/deltachat2) | API de bajo nivel: `add_transport_from_qr("dcaccount:...")` crea la cuenta y `get_chat_securejoin_qr_code()` da el enlace. |
| [ArcaneChat/server (chatmail)](https://github.com/ArcaneChat/chatmail) | Confirma que **arcanechat.me** es un *chatmail server* con creación anónima de cuentas. |

**Conclusión clave:** un bot puede **crear su propia cuenta** en un chatmail
(`dcaccount:arcanechat.me`) y obtener su enlace de invitación sin intervención
manual, que es justo lo que hace este proyecto.

---

## 🗂️ Estructura del proyecto

```
arcanebot/
├── bot.py                  # Bot principal (deltachat2): cuenta, onboarding, eco, 24/7
├── config.py               # Configuración desde variables de entorno
├── invite.py               # Convierte el QR de secure-join en enlace clicable
├── onboarding.py           # Mensajes de bienvenida, /start, /help, reglas
├── requirements.txt        # deltachat2[full]
├── Dockerfile              # Imagen para Deplexo / Wispbyte (volumen /data)
├── Procfile / runtime.txt  # Para plataformas tipo Heroku
├── assets/
│   ├── bot-avatar.png      # Avatar de la cuenta (256px) — ArcaneChat y DeltaChat
│   ├── icon.png            # Icono del proyecto
│   └── icon-96.png / icon-64.png
├── images/                 # Diagramas SVG (arquitectura, flujo de bienvenida, logo)
├── tests/test_logic.py     # Pruebas de la lógica pura (sin red)
└── .github/workflows/
    ├── bot.yml             # Ejecuta el bot 24/7 (auto-redespacho en GitHub Actions)
    └── watchdog.yml        # Cron cada 6 min que lo mantiene vivo
```

---

## ⚙️ Variables de entorno (todas opcionales)

| Variable | Por defecto | Descripción |
|----------|-------------|-------------|
| `CHATMAIL_DOMAIN` | `arcanechat.me` | Servidor chatmail donde se crea la cuenta. |
| `DELTA_ADDR` | *(vacío)* | Si lo pones, el bot **reutiliza** una cuenta existente (en vez de crear una). |
| `DELTA_PASSWORD` | *(vacío)* | Contraseña de la cuenta existente. |
| `BOT_NAME` | `EchoBot Arcane` | Nombre mostrado. |
| `BOT_STATUS` | mensaje corto | Estado/bio de la cuenta. |
| `BOT_AVATAR` | `assets/bot-avatar.png` | Imagen de avatar/icono. |
| `BOT_DATA_DIR` | `./bot_data` | Donde se guarda la identidad (keypair + db). **Persiste aquí.** |
| `PORT` | `8080` | Puerto del health-check (lo usan Deplexo/Wispbyte). |
| `RESTART_AFTER_MIN` | `345` | En GitHub Actions, minutos antes de auto-reiniciarse. |

> 💡 **Persistencia de identidad:** la carpeta `BOT_DATA_DIR` contiene la clave
> privada y la base de datos de la cuenta. En Deplexo/Wispbyte móntala como
> volumen (`/data`). En GitHub Actions se guarda como *Artifact* automáticamente.

---

## 🚀 Opción A — GitHub Actions (24/7, sin CLI)

Todo se hace desde el navegador, en github.com.

1. **Haz fork** de este repo a tu cuenta (botón *Fork*).
2. Ve a **Settings → Actions → General → Workflow permissions** y activa
   *"Read and write permissions"* (lo necesita para reprogramarse solo).
3. *(Opcional)* En **Settings → Secrets and variables → Actions → New repository
   secret** puedes añadir `BOT_NAME`, `BOT_STATUS`, o `DELTA_ADDR`/`DELTA_PASSWORD`
   si ya tienes una cuenta. Si no pones nada, el bot **crea la cuenta solo**.
4. Ve a **Actions → bot.yml → Run workflow** y pulsa *Run workflow*. También
   puedes esperar al *Watchdog* (cada 6 min lo arranca solo).
5. En **Actions → la ejecución → Logs** verás algo como:

   ```
   CUENTA CREADA AUTOMATICAMENTE ✅
   USUARIO / EMAIL : xxxxxxxx@arcanechat.me
   CONTRASEÑA      : <contraseña larga>
   ...
   BOT LISTO ✅
   Enlace de invitación (XDC) para ArcaneChat / DeltaChat:
     https://i.delta.chat/#<fingerprint>&a=xxxx@arcanechat.me&...
   ```

   👉 **Ahí están tus credenciales y el enlace de contacto.** Cópialos.

6. El bot ya está **online 24/7**: `bot.yml` se auto-reinicia antes del límite de
   6 h y `watchdog.yml` (cron) lo revive si algo falla.

### ¿Cómo funciona el 24/7 en GitHub Actions?

- GitHub Actions mata los jobs a las 6 h. Este bot se **auto-reinicia a los
  345 min** (vía `RESTART_AFTER_MIN`) y además un *cron* cada 6 min
  (`watchdog.yml`) comprueba que haya un run activo; si no, lanza uno nuevo.
- La **identidad** (keypair + db) se guarda como *Artifact* al terminar cada run
  y se recupera al iniciar el siguiente, así el **enlace de invitación se
  mantiene estable**.

---

## 🟦 Opción B — Deplexo (desde GitHub, navegador)

1. Entra en **[deplexo.com/dashboard](https://deplexo.com/dashboard)** y conecta
   tu cuenta de GitHub.
2. Crea un **nuevo proyecto / despliegue desde GitHub** y elige este repositorio.
3. Tipo de servicio: **Worker / Background / Proceso de larga duración** (no web).
   - *Build command:* `pip install -r requirements.txt`
   - *Start / Run command:* `python bot.py`
   - *Puerto / health:* `8080` (el bot responde `200 OK` en `/`).
4. **Variables de entorno:** añade `BOT_DATA_DIR=/data` (y opcionalmente
   `BOT_NAME`, `CHATMAIL_DOMAIN`, etc.).
5. **Volumen / disco persistente:** monta `/data` para que la identidad del bot
   sobreviva a reinicios (clave para que el enlace no cambie).
6. Despliega. En los **logs** aparecerá el **enlace de invitación del bot de
   ArcaneChat/DeltaChat** (lo que pediste: "que en los log me salga el enlace de
   invitación"). Deplexo mantiene el proceso **24/7** y lo reinicia solo.
7. (Opcional) Si prefieres subir el **ZIP**, usa `arcanebot-deplexo.zip` (incluido
   al descargar este proyecto) y súbelo como "deploy from zip".

---

## 🟪 Opción C — Wispbyte (navegador)

El procedimiento es el mismo que en Deplexo:

1. Conecta tu GitHub en **wispbyte.com** y elige el repo.
2. Servicio de **background/worker**:
   - Build: `pip install -r requirements.txt`
   - Run: `python bot.py`
   - Puerto: `8080`
3. Variables: `BOT_DATA_DIR=/data` (y las que quieras).
4. Monta un **volumen persistente en `/data`**.
5. Despliega y lee el **enlace de invitación en los logs**.

---

## 💬 Cómo probar el bot (verificación)

Una vez desplegado y con el enlace de los logs:

1. Abre el **enlace `https://i.delta.chat/#...`** en tu móvil (ArcaneChat o
   Delta Chat). Se abrirá una pantalla de *Secure Join*.
2. Acepta. En segundos se establece el **cifrado de extremo a extremo** y el bot
   te enviará automáticamente el **mensaje de bienvenida + reglas + `/start`**.
3. Escribe **`/start`** → el bot confirma el proceso inicial.
4. Escríbele cualquier cosa → la devuelve como **eco**.
5. Desde otra cuenta repite el paso 1 para confirmar que el flujo de
   bienvenida funciona con varios usuarios.

> ✅ **Pruebas automáticas incluidas:** `python3 tests/test_logic.py` verifica la
> conversión del enlace de invitación, la extracción del email, los mensajes de
> bienvenida/`/start` y la persistencia de "primer contacto". (Se ejecutan sin
> red; las pruebas de chat en vivo requieren abrir el enlace desde la app, como
> se describe arriba.)

---

## 🖼️ Imágenes e icono

- `assets/bot-avatar.png` (256×256) se usa como **avatar de la cuenta del bot**
  tanto en **ArcaneChat** como en **DeltaChat** (es la misma cuenta chatmail).
- `assets/icon.png` / `icon-96.png` / `icon-64.png` son el icono del proyecto.
- `images/*.svg` son diagramas pequeños para la documentación (arquitectura y
  flujo de bienvenida).

Para cambiar el icono, reemplaza `assets/bot-avatar.png` (cuadrada, 256×256) y
vuelve a desplegar.

---

## 🔄 Cómo actualizar

- **GitHub Actions / Deplexo / Wispbyte (desde GitHub):** haz `commit` + `push`
  de tus cambios al repo. Los despliegues conectados se reconstruyen solos; el
  bot se reinicia con la nueva versión y conserva la identidad en `BOT_DATA_DIR`
  (o en el Artifact de GitHub).
- **Por ZIP (Deplexo):** regenera `arcanebot-deplexo.zip`, sube la nueva versión
  y redespiega. El volumen `/data` conserva la cuenta.
- **Cambiar la cuenta:** borra el volumen `/data` (o el Artifact `bot-data` en
  GitHub) y el bot creará una cuenta nueva en el siguiente arranque.

---

## ⚠️ Nota de transparencia (importante leer)

Desde este asistente **no puedo crear ni operar una cuenta real de
arcanechat.me** ni chatear con ella desde aquí (no tengo un cliente DeltaChat ni
forma de completar el registro interactivo, y publicar una contraseña real en
este chat sería inseguro).

Por eso este proyecto sigue el **patrón correcto y seguro**: el propio bot
**crea la cuenta automáticamente en el primer arranque** y **imprime las
credenciales reales (usuario + contraseña) y el enlace de invitación en los
logs**. Tú solo tienes que desplegarlo (desde el navegador) y copiar esos datos
de los logs. Si lo prefieres, también puedes crear la cuenta tú mismo en la app
ArcaneChat y pasar `DELTA_ADDR` / `DELTA_PASSWORD` como secretos; el bot las
reutilizará.

---

## 🧰 Solución de problemas

- **No aparece el enlace en los logs:** espera a que termine la configuración
  inicial (la creación de la cuenta en el chatmail puede tardar unos segundos).
- **"Account creation blocked" / rate limit:** el chatmail puede limitar cuentas
  nuevas; espera un poco o usa `DELTA_ADDR`/`DELTA_PASSWORD` de una cuenta que
  ya tengas.
- **El enlace cambió tras un reinicio:** en GitHub Actions significa que el
  Artifact no se restauró; asegúrate de no borrar el artifact `bot-data`. En
  Deplexo/Wispbyte, verifica que el volumen `/data` esté montado.
- **El bot no responde:** comprueba en los logs que aparezca `BOT LISTO ✅` y el
  `Health server en 0.0.0.0:8080`.
