"""Instalador de imagen-gpt: el mismo para Windows 10/11 y Mac. Todo queda DENTRO de esta carpeta (herramientas/ y
.venv/): no pide contraseña de administrador, no instala programas en el sistema y NO usa Ubuntu ni WSL.

No se corre directo. Se lanza con:   Windows:  powershell -ExecutionPolicy Bypass -File instalar.ps1 [entrar | verificar]
                                     Mac:      sh instalar.sh [entrar | verificar]
  (sin nada)    instala lo que falte: Python con Pillow (≈110 MB) y Codex solo si la compu no lo tiene (≈200 MB de descarga, ≈500 MB instalado)
  entrar        abre el navegador para entrar a Codex con la cuenta de ChatGPT  (entrar codigo: da un link y un código)
  verificar     revisa cada pieza y genera una imagen de prueba (cuenta en el límite del plan; no cobra dinero)
"""
import os, sys, shutil, platform, subprocess, tarfile, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__)); os.chdir(RAIZ); sys.path.insert(0, RAIZ)
HB = os.path.join(RAIZ, "herramientas"); BIN = os.path.join(HB, "bin"); os.makedirs(BIN, exist_ok=True)
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
EXE = ".exe" if WIN else ""
PYV = os.path.join(RAIZ, ".venv", "Scripts", "python.exe") if WIN else os.path.join(RAIZ, ".venv", "bin", "python")
UV = os.path.join(BIN, "uv" + EXE)
IMAGEN = os.path.join(RAIZ, "imagen.py")
ARGS = sys.argv[1:]
os.environ["UV_PYTHON_INSTALL_DIR"] = os.path.join(HB, "python"); os.environ["PYTHONUTF8"] = "1"
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
if WIN: os.system("")   # activa los colores en la consola de Windows
import imagen   # buscar_codex() y sesion(): la misma lógica que usa la herramienta

ok = lambda t: print(f"\033[32m✓\033[0m {t}", flush=True)
paso = lambda t: print(f"\n\033[36m▸ {t}\033[0m", flush=True)
aviso = lambda t: print(f"\033[33m⚠ {t}\033[0m", flush=True)
def alto(t): print(f"\033[31m✗ {t}\033[0m", flush=True); sys.exit(1)
def sale(cmd, **k): return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, **k)
LANZA = "powershell -ExecutionPolicy Bypass -File instalar.ps1" if WIN else "sh instalar.sh"


def baja(url, destino):
    """Descarga con reintento; escribe primero a .parte para no dejar un archivo a medias."""
    for intento in (1, 2, 3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "imagen-gpt"}), timeout=60) as r, open(destino + ".parte", "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            os.replace(destino + ".parte", destino); return destino
        except Exception as e:
            if intento == 3: alto(f"no pude descargar {url} ({e}). Revisa el internet y vuelve a correr el instalador: sigue donde se quedó.")


def trio():
    """Nombre que usa OpenAI para esta compu en las descargas de Codex."""
    arm = platform.machine().lower() in ("arm64", "aarch64")
    cpu = "aarch64" if arm else "x86_64"
    return f"{cpu}-pc-windows-msvc" if WIN else f"{cpu}-apple-darwin" if MAC else f"{cpu}-unknown-linux-musl"


def baja_codex():
    """Baja el paquete oficial de la última versión (github.com/openai/codex/releases) a herramientas/codex/.
    Trae codex y sus ayudantes (el que hace las imágenes y, en Windows, los que lo corren encerrado)."""
    nombre = f"codex-package-{trio()}.tar.gz"; dest = os.path.join(HB, "codex")
    tgz = baja(f"https://github.com/openai/codex/releases/latest/download/{nombre}", os.path.join(HB, nombre))
    shutil.rmtree(dest, ignore_errors=True); os.makedirs(dest)
    try:
        with tarfile.open(tgz) as t: t.extractall(dest, filter="data")   # "data": nunca escribe fuera de la carpeta
    except Exception as e:
        shutil.rmtree(dest, ignore_errors=True); os.remove(tgz); alto(f"la descarga de Codex llegó dañada ({e}). Repite el instalador.")
    os.remove(tgz)


def revisa_equipo():
    if WIN:
        if any(ord(ch) > 127 for ch in RAIZ): alto(f"La carpeta tiene acentos o «ñ» ({RAIZ}) y en Windows eso da problemas. Muévela a una ruta simple, por ejemplo C:\\imagen-gpt, y repite.")
        if platform.machine().upper() not in ("AMD64", "X86_64", "ARM64"): alto("Hace falta Windows de 64 bits.")
    elif MAC:
        if int((platform.mac_ver()[0] or "0").split(".")[0]) < 12: alto("Hace falta macOS 12 o más nuevo.")
    if shutil.disk_usage(RAIZ).free / 1e9 < 1: aviso("Queda menos de 1 GB libre en el disco: puede no alcanzar.")


def ruta(p): return p.replace("\\", "/")   # con diagonales normales sirve igual en PowerShell y en Git Bash


def comando():
    """Cómo llama Claude a la herramienta en esta compu."""
    if WIN: return f'"{ruta(PYV)}" "{ruta(IMAGEN)}"'
    return f'"{os.path.join(RAIZ, "imagen")}"'


def pon_en_claude():
    """Deja el comando /imagen y la regla «las imágenes van por mi suscripción» en la carpeta de Claude de esta compu."""
    cl = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    os.makedirs(os.path.join(cl, "commands"), exist_ok=True)
    nota = "\n> En PowerShell de Windows, pon `&` antes del comando: `& " + comando() + " ...`.\n" if WIN else ""
    def lee(n): return open(os.path.join(RAIZ, "claude", n), encoding="utf-8").read().replace("{{IMAGEN}}", comando()).replace("{{NOTA}}", nota)
    for n in ("imagen.md", "cuota-gpt.md"):
        dest = os.path.join(cl, "commands", n)
        if os.path.exists(dest) and "imagen-gpt" not in open(dest, encoding="utf-8", errors="replace").read():
            shutil.copy2(dest, dest + ".anterior"); aviso(f"ya había un /{n[:-3]} distinto: lo guardé como {n}.anterior")
        open(dest, "w", encoding="utf-8").write(lee(n))
    ok("comandos /imagen y /cuota-gpt en " + os.path.join(cl, "commands"))

    md = os.path.join(cl, "CLAUDE.md"); A, Z = "<!-- imagen-gpt:inicio -->", "<!-- imagen-gpt:fin -->"
    bloque = A + "\n" + lee("regla.md").strip() + "\n" + Z
    viejo = open(md, encoding="utf-8").read() if os.path.exists(md) else ""
    if A in viejo and Z in viejo: nuevo = viejo[:viejo.index(A)] + bloque + viejo[viejo.index(Z) + len(Z):]
    elif "## Imágenes: siempre con mi suscripción de ChatGPT" in viejo: ok("la regla ya estaba en CLAUDE.md: no la toqué"); return
    else: nuevo = (viejo.rstrip() + "\n\n" if viejo.strip() else "") + bloque + "\n"
    open(md, "w", encoding="utf-8").write(nuevo); ok("regla en " + md + " (Claude usa tu suscripción cada vez que pidas una imagen)")


def instala():
    revisa_equipo()

    paso("1/4 Python y Pillow (convierte a JPG y achica las imágenes)")
    if not os.path.exists(PYV) or sale([PYV, "-c", "pass"]).returncode:   # falta, o la carpeta se movió y el entorno apunta a la ruta vieja
        r = sale([UV, "venv", "-q", "--clear", "--python", "3.12", ".venv"])
        if r.returncode: alto("no se pudo crear el entorno de Python:\n" + r.stderr[-800:])
    if sale([PYV, "-c", "import PIL"]).returncode:
        r = sale([UV, "pip", "install", "-q", "--python", PYV, "pillow"])
        if r.returncode: alto("no se pudo instalar Pillow:\n" + r.stderr[-800:])
    if sale([PYV, "-c", "import PIL"]).returncode: alto("Pillow no carga. Repite el instalador.")
    ok("Python y Pillow listos")

    paso("2/4 Codex (el programa de OpenAI que entra con tu cuenta de ChatGPT)")
    c = imagen.buscar_codex()
    if not c:
        print("  Esta compu no lo tiene: bajo el oficial de OpenAI (unos 200 MB, tarda unos minutos)…", flush=True)
        baja_codex()
        c = imagen.buscar_codex()
    v = sale([c, "--version"]) if c else None
    if not v or v.returncode: alto("Codex no arranca" + (f" ({c})" if c else "") + ". Si un antivirus lo bloqueó, permite esta carpeta y repite.")
    ok(f"{v.stdout.strip()}  ·  {c}")

    paso("3/4 Sesión de ChatGPT")
    estado, _ = imagen.sesion(c)
    if estado == "chatgpt": ok("Codex ya tiene tu sesión de ChatGPT")
    elif estado == "api": aviso("Codex tiene sesión con una LLAVE DE API (cobraría por uso). Claude: lee el paso 4 de INSTALAR.md antes de seguir.")
    else: aviso(f"todavía no hay sesión. Claude: corre «{LANZA} entrar» (se abre el navegador; INSTALAR.md, paso 4)")

    paso("4/4 Claude (comando /imagen y la regla de usar tu suscripción)")
    pon_en_claude()
    print(f"\n\033[32mListo.\033[0m Sigue con:  {LANZA} entrar   y luego   {LANZA} verificar")


def verifica():
    mal = []
    def chk(titulo, bien, arreglo="repite el instalador"):
        print(f"\033[32m✓\033[0m {titulo}" if bien else f"\033[31m✗\033[0m {titulo}  →  {arreglo}", flush=True)
        if not bien: mal.append(titulo)
    chk("Python y Pillow", os.path.exists(PYV) and sale([PYV, "-c", "import PIL"]).returncode == 0)
    c = imagen.buscar_codex()
    chk("Codex", bool(c) and sale([c, "--version"]).returncode == 0)
    cl = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    chk("Comando /imagen en Claude", os.path.exists(os.path.join(cl, "commands", "imagen.md")))
    if mal: sys.exit(1)
    estado, _ = imagen.sesion(c)
    chk("Sesión de ChatGPT", estado == "chatgpt", f"Claude: corre «{LANZA} entrar» (INSTALAR.md, paso 4)" if estado == "ninguna" else "tiene llave de API: INSTALAR.md, paso 4")
    if mal: sys.exit(1)
    print("\n\033[36mImagen de prueba (de 20 a 60 segundos; cuenta en el límite de tu plan, no cobra dinero)…\033[0m", flush=True)
    out = os.path.join(RAIZ, "prueba.jpg")
    if os.path.exists(out): os.remove(out)
    r = subprocess.run([PYV, IMAGEN, "Un barquito de papel rojo sobre un lago en calma al amanecer, ilustración minimalista, luz suave", "-o", out, "--max", "1024"])
    if r.returncode or not os.path.exists(out): alto("no salió la imagen de prueba (lee el mensaje de arriba)")
    print(f"\n\033[32m✓ Todo funciona:\033[0m {out}")


if __name__ == "__main__":
    if not os.path.exists(UV): alto("lanza el instalador con instalar.ps1 (Windows) o sh instalar.sh (Mac): ellos preparan lo necesario")
    if "verificar" in ARGS: verifica()
    elif "entrar" in ARGS:
        if not os.path.exists(PYV): alto(f"primero instala: {LANZA}")
        sys.exit(subprocess.run([PYV, IMAGEN, "--entrar"] + (["--con-codigo"] if "codigo" in ARGS else [])).returncode)
    else: instala()
