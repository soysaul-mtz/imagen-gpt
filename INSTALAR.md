# Instalar imagen-gpt · instrucciones para Claude

Vas a instalar en esta compu una herramienta para que generes y edites imágenes con GPT usando **la suscripción de ChatGPT de la persona**, sin gastar la API de OpenAI. Por dentro usa Codex, el programa oficial de OpenAI, con la sesión de ChatGPT.

Háblale a la persona en español, simple y corto («estoy bajando las herramientas, es un minuto»), y avísale antes de cada ventana que le vaya a salir. **No le pidas que abra la Terminal ni que edite archivos. Nunca le pidas contraseñas ni llaves en el chat.**

Todo se instala **dentro de la carpeta `imagen-gpt`**. No hace falta contraseña de administrador y no se instala nada en el sistema. **En Windows no hace falta Ubuntu ni WSL: no los instales ni los propongas.**

## 1. Revisa la compu

| | Windows | Mac |
|---|---|---|
| Sistema | Windows 10 u 11 de 64 bits | macOS 12 o más nuevo (chip Apple o Intel) |
| Disco | 1 GB libre | 1 GB libre |
| Cuenta | ChatGPT con suscripción (Plus o superior) | Igual |

Pregúntale a la persona si tiene suscripción de ChatGPT. Si no tiene, díselo claro y detente: sin ella no funciona.

## 2. Baja la herramienta

Pesa menos de 100 KB.

**Windows** (PowerShell). Si la carpeta de usuario tiene acentos, «ñ» u otros símbolos, usa `C:\imagen-gpt` en vez de `$env:USERPROFILE\imagen-gpt`.
```
$d = "$env:USERPROFILE\imagen-gpt"; New-Item -ItemType Directory -Force $d | Out-Null
curl.exe -L https://github.com/soysaul-mtz/imagen-gpt/archive/refs/heads/main.tar.gz -o "$env:TEMP\imagen-gpt.tar.gz"
tar -xzf "$env:TEMP\imagen-gpt.tar.gz" --strip-components 1 -C $d
```

**Mac**
```
mkdir -p ~/imagen-gpt && curl -L https://github.com/soysaul-mtz/imagen-gpt/archive/refs/heads/main.tar.gz | tar -xz --strip-components 1 -C ~/imagen-gpt
```

Si la carpeta ya existe, bajarla encima la actualiza sin perder nada.

## 3. Instala

Desde la carpeta `imagen-gpt`:

- **Windows:** `powershell -ExecutionPolicy Bypass -File instalar.ps1`
- **Mac:** `sh instalar.sh`

Qué hace, en 4 pasos que terminan con ✓:

1. **Python y Pillow** (unos 110 MB ya instalados): corren la herramienta y convierten las imágenes a JPG.
2. **Codex**: si la compu ya lo tiene (en la terminal o en la extensión de Codex de VS Code, Cursor o Windsurf), usa ese y no baja nada. Si no, baja el paquete oficial de OpenAI: unos 200 MB de descarga y unos 500 MB instalado. Tarda unos minutos; avísale a la persona.
3. **Sesión de ChatGPT**: solo revisa si ya hay.
4. **Claude**: deja los comandos `/imagen` y `/cuota-gpt` en `~/.claude/commands/` y agrega a `~/.claude/CLAUDE.md` la regla de que toda imagen va por esta herramienta. Si ya había un `/imagen` distinto, lo guarda como `imagen.md.anterior`.

Si se corta el internet, córrelo otra vez: sigue donde se quedó. Si un paso marca ✗, lee el mensaje, que dice qué hacer.

## 4. Entra con la cuenta de ChatGPT

Si el paso 3 de la instalación dijo «Codex ya tiene tu sesión de ChatGPT», sáltate este paso.

Si no, avísale a la persona: «se va a abrir tu navegador; entra con tu cuenta de ChatGPT y dale permiso a Codex». Luego corre, **en segundo plano o con espera larga** porque se queda esperando a que la persona termine:

- **Windows:** `powershell -ExecutionPolicy Bypass -File instalar.ps1 entrar`
- **Mac:** `sh instalar.sh entrar`

Si el navegador no se abre (por ejemplo en una compu remota), usa `entrar codigo` en lugar de `entrar`: da un link y un código que la persona escribe en cualquier navegador.

**Si avisa que Codex tiene sesión con una llave de API:** no sigas. Así cobraría por cada imagen. Explícaselo a la persona y pregúntale si quiere cambiar a su cuenta de ChatGPT. Solo si dice que sí, cierra esa sesión con `codex logout` y repite `entrar`. La herramienta se niega a generar mientras la sesión sea de llave de API.

## 5. Prueba

- **Windows:** `powershell -ExecutionPolicy Bypass -File instalar.ps1 verificar`
- **Mac:** `sh instalar.sh verificar`

Revisa cada pieza y genera una imagen de prueba (`prueba.jpg`, un barquito de papel rojo). Tarda de 20 a 60 segundos. Cuenta en el límite del plan de ChatGPT, pero no cobra dinero.

Cuando diga «Todo funciona», mira la imagen tú y ábresela a la persona: en Windows con `start ""` y en Mac con `open`.

## 6. Cierra

Dile a la persona, corto:

- que ya quedó instalado y que desde ahora, en cualquier conversación nueva, basta con pedirte una imagen o escribir `/imagen` y lo que quiere;
- que también puedes editar una foto suya o usarla de referencia;
- que `/cuota-gpt` le dice cuánto le queda de su plan;
- que las imágenes salen de su suscripción de ChatGPT, y que no vas a usar la API de pago sin su permiso.

## Cómo se usa (para ti, Claude)

El comando exacto de esta compu quedó escrito en `~/.claude/commands/imagen.md`. La forma es:

```
imagen "<prompt>" -o <salida.png|.jpg> [--formato cuadrado|vertical|horizontal] [--ref foto.jpg ...] [-n 1-4] [--max 1024]
imagen --archivo-prompt prompt.txt -o salida.png     (prompt largo o con comillas)
imagen --cuota
imagen --entrar
```

- En Mac es `~/imagen-gpt/imagen`. En Windows es `.venv\Scripts\python.exe imagen.py` dentro de la carpeta (o `.\imagen` a mano).
- Después de generar, mira la imagen antes de entregarla.
- Si falla, lee el mensaje: casi siempre es la sesión (`--entrar`) o el límite del plan (`--cuota`). No caigas a la API de OpenAI sin que la persona lo autorice.
