# imagen-gpt

Para pedirle imágenes a Claude y que las haga con **tu suscripción de ChatGPT**, sin pagar la API de OpenAI.

Claude escribe el prompt, GPT genera la imagen y Claude la revisa antes de entregártela. También edita una foto tuya o la usa de referencia. Por dentro usa Codex, el programa oficial de OpenAI, con tu sesión de ChatGPT. Si Codex está con una llave de API, la herramienta se niega a correr para que nunca te cobre por uso.

Funciona en **Windows 10/11** y en **Mac**. Todo se instala dentro de una carpeta: sin permisos de administrador, **sin Ubuntu, sin WSL** y sin programas en el sistema.

## Para instalarlo

Abre Claude Code en la compu donde lo quieres y pégale esto:

```
Lee https://raw.githubusercontent.com/soysaul-mtz/imagen-gpt/main/INSTALAR.md y sigue sus instrucciones al pie de la letra.
```

Claude instala todo, te abre el navegador para que entres con tu cuenta de ChatGPT y genera una imagen de prueba.

## Lo que necesitas tener

- Windows 10 u 11 de 64 bits, o una Mac con macOS 12 o más nuevo.
- Una cuenta de ChatGPT con suscripción (Plus o superior).
- 1 GB libre en el disco.

## Cuánto pesa

| Qué | Tamaño | Para qué |
|---|---|---|
| La herramienta | menos de 100 KB | Los archivos de este repositorio |
| Python y Pillow | unos 110 MB | Corren la herramienta y convierten a JPG |
| Codex | unos 200 MB de descarga, 500 MB instalado | Solo se baja si tu compu no lo tiene. Si ya usas la extensión de Codex en VS Code, Cursor o Windsurf, usa esa y no baja nada |

## Cómo se usa

Ya instalado, en cualquier conversación de Claude:

- Pídele la imagen con tus palabras: «hazme una portada vertical de un faro de noche».
- O escribe `/imagen` y lo que quieres.
- Para editar: «a esta foto cámbiale el fondo por una playa» y le pasas el archivo.
- `/cuota-gpt` te dice cuánto te queda de tu plan y cuándo se recarga.

Cada imagen tarda de 20 a 60 segundos y cuenta en el límite de tu plan de ChatGPT. No cobra dinero aparte.

## Qué hay adentro

| Archivo | Para qué |
|---|---|
| `INSTALAR.md` | Instalación, paso a paso para Claude |
| `instalar.sh` / `instalar.ps1` | Arrancan el instalador (Mac / Windows) |
| `instalar.py` | El instalador: instala, abre la entrada a ChatGPT y prueba |
| `imagen.py` | La herramienta: genera, edita, cuota y entrada |
| `imagen` / `imagen.cmd` | El comando (Mac / Windows) |
| `claude/` | El comando `/imagen`, el `/cuota-gpt` y la regla que se agrega a tu `CLAUDE.md` |

No trae llaves ni datos de nadie: cada quien entra con su propia cuenta de ChatGPT.

Probado en Mac con chip Apple. La versión de Windows usa los mismos archivos, pero todavía no se ha probado en una compu con Windows.
