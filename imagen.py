#!/usr/bin/env python3
"""Genera o edita imágenes con GPT usando tu suscripción de ChatGPT (no la API de OpenAI).

Usa la herramienta de imágenes que trae Codex (image_gen) con tu sesión de ChatGPT. A Codex se le
quitan las llaves de API del entorno y, si su sesión es de llave de API, no corre: así nunca cobra
por uso.

Uso (Mac: ./imagen · Windows: .\\imagen):
  imagen "prompt" -o salida.png
  imagen "prompt" -o salida.jpg --formato vertical
  imagen "cambia el fondo a una playa" -o salida.png --ref foto.jpg [--ref otra.png]
  imagen "prompt" -o carpeta/variante.png -n 3        (variante-1.png, -2, -3)
  imagen --archivo-prompt prompt.txt -o salida.png    (prompt largo o con comillas)
  imagen --cuota                                      (cuánto te queda de tu plan)
  imagen --entrar                                     (abre el navegador para entrar a ChatGPT)

Formatos: cuadrado (default), vertical (2:3), horizontal (3:2).
Si la salida termina en .jpg/.jpeg se convierte. --max 1024 limita el lado largo.
Usa el primer modelo que Codex lista para tu cuenta; para forzar otro: IMAGEN_GPT_MODELO=<modelo>.
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
WIN = sys.platform == "win32"
EXE = ".exe" if WIN else ""
CODEX_PROPIO = RAIZ / "herramientas" / "codex" / "bin" / ("codex" + EXE)
CODEX_HOME = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
GEN_DIR = CODEX_HOME / "generated_images"
FORMATOS = {
    "cuadrado": "square (1:1)",
    "vertical": "portrait (2:3)",
    "horizontal": "landscape (3:2)",
}
EXTS = {".png", ".jpg", ".jpeg", ".webp"}
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
LANZADOR = ".\\imagen" if WIN else "./imagen"

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# ───────────────────────── Codex ─────────────────────────

def buscar_codex() -> str | None:
    """El Codex de la terminal; si no hay, el que trae la extensión de Codex (OpenAI) en VS Code,
    Cursor o Windsurf (la versión más nueva); si no, el que bajó el instalador a herramientas/."""
    forzado = os.environ.get("IMAGEN_GPT_CODEX")
    if forzado and Path(forzado).is_file():
        return forzado
    en_path = shutil.which("codex" + EXE)  # en Windows solo el .exe: los .cmd de npm no sirven aquí
    if en_path:
        return en_path
    for editor in (".vscode", ".vscode-insiders", ".cursor", ".windsurf"):
        ext = Path.home() / editor / "extensions"
        if not ext.is_dir():
            continue
        cands = sorted(ext.glob("openai.chatgpt-*/bin/*/codex" + EXE),
                       key=lambda p: [int(x) for x in re.findall(r"\d+", p.parents[2].name)])
        if cands:
            return str(cands[-1])
    return str(CODEX_PROPIO) if CODEX_PROPIO.is_file() else None


def entorno() -> dict:
    """Entorno sin llaves de API: Codex solo puede usar la sesión de ChatGPT."""
    return {k: v for k, v in os.environ.items() if not k.startswith("OPENAI_") and k != "CODEX_API_KEY"}


def sale(cmd: list, **k) -> subprocess.CompletedProcess:
    k.setdefault("stdin", subprocess.DEVNULL)
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env=entorno(), **k)


def sesion(codex: str) -> tuple[str, str]:
    """('chatgpt' | 'api' | 'ninguna', lo que contestó Codex)."""
    try:
        r = sale([codex, "login", "status"], timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "ninguna", str(e)
    t = (r.stdout + r.stderr).strip()
    if r.returncode == 0 and "chatgpt" in t.lower():
        return "chatgpt", t
    if r.returncode == 0 and "api" in t.lower():
        return "api", t
    return "ninguna", t


AVISO_API = ("Codex tiene sesión con una LLAVE DE API de OpenAI: así cobraría por cada imagen, y esta herramienta "
             "no lo permite.\nPregúntale a la persona si quiere cambiar a su cuenta de ChatGPT. Si dice que sí: "
             "`codex logout` y luego `{} --entrar`.".format(LANZADOR))


def entrar(codex: str, con_codigo: bool) -> int:
    estado, _ = sesion(codex)
    if estado == "chatgpt":
        print("Ya hay sesión de ChatGPT en Codex. No hace falta entrar otra vez.")
        return 0
    if estado == "api":
        print(AVISO_API)
        return 1
    print("Se abre el navegador: entra con tu cuenta de ChatGPT y autoriza a Codex. Esta ventana espera." if not con_codigo
          else "Abre el link que sale abajo en cualquier navegador y escribe el código.", flush=True)
    subprocess.run([codex, "login"] + (["--device-auth"] if con_codigo else []), env=entorno())
    estado, t = sesion(codex)
    if estado == "chatgpt":
        print("Listo: sesión de ChatGPT guardada.")
        return 0
    print(f"No quedó la sesión ({t or 'sin respuesta'}). Repite: {LANZADOR} --entrar")
    return 1


# ───────────────────────── cuota ─────────────────────────

def cuando(ts: float) -> str:
    t = datetime.fromtimestamp(ts).astimezone()
    hoy = datetime.now().astimezone().date()
    dia = "hoy" if t.date() == hoy else "mañana" if (t.date() - hoy).days == 1 else f"{DIAS[t.weekday()]} {t.day}"
    return f"{dia} {t.strftime('%H:%M')}"


def leer_cuota(codex: str) -> dict:
    """Le pregunta en vivo al servidor local de Codex (account/rateLimits/read)."""
    p = subprocess.Popen([codex, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=entorno())
    lineas: queue.Queue = queue.Queue()

    def lee() -> None:  # hilo aparte: en Windows no se puede esperar una tubería con select
        for linea in p.stdout:
            lineas.put(linea)
        lineas.put(None)

    threading.Thread(target=lee, daemon=True).start()
    try:
        def send(o: dict) -> None:
            p.stdin.write(json.dumps(o) + "\n")
            p.stdin.flush()

        send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "imagen-gpt", "version": "1"}}})
        send({"method": "initialized"})
        send({"id": 2, "method": "account/rateLimits/read"})
        fin = time.time() + 30
        while time.time() < fin:
            try:
                linea = lineas.get(timeout=1)
            except queue.Empty:
                continue
            if linea is None:
                break
            try:
                o = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if o.get("id") == 2:
                if "error" in o:
                    raise RuntimeError(o["error"].get("message", str(o["error"])))
                return o["result"]
        raise RuntimeError("Codex no contestó a tiempo")
    finally:
        p.kill()


def cuota(codex: str) -> int:
    try:
        r = leer_cuota(codex)
    except (OSError, RuntimeError) as e:
        print(f"No pude leer la cuota de Codex: {e}")
        print(f"Si es la sesión: {LANZADOR} --entrar")
        return 1
    rl = r.get("rateLimits") or {}
    print(f"Lo que te queda de tu suscripción de ChatGPT (plan {(rl.get('planType') or '?').capitalize()})\n")
    for clave, etiqueta in (("primary", "cada 5 horas"), ("secondary", "semanal")):
        v = rl.get(clave)
        if not v:
            continue
        queda = max(0, 100 - int(round(v.get("usedPercent", 0))))
        llenos = round(queda / 10)
        estado = "bien" if queda >= 50 else "cuidado" if queda >= 20 else "casi vacío"
        print(f"  {etiqueta:<13} {'█' * llenos}{'░' * (10 - llenos)} {queda:>3}%  {estado:<10} se recarga {cuando(v['resetsAt'])}")
    libres = [c for c in (r.get("rateLimitResetCredits") or {}).get("credits", []) if c.get("status") == "available"]
    if libres:
        print(f"\n  Reinicios gratis guardados: {len(libres)} (rellenan todo al 100%; el primero vence "
              f"{cuando(min(c['expiresAt'] for c in libres))})")
    if rl.get("rateLimitReachedType"):
        print(f"\n  Ojo: llegaste al límite ({rl['rateLimitReachedType']}).")
    return 0


# ───────────────────────── imágenes ─────────────────────────

def imagenes_de(thread_id: str | None, desde: float) -> list[Path]:
    """Imágenes de ESTA sesión de Codex (carpeta = thread_id); así varias corridas en paralelo no se cruzan."""
    if not thread_id or not (GEN_DIR / thread_id).is_dir():
        return []
    nuevas = [p for p in (GEN_DIR / thread_id).rglob("*") if p.suffix.lower() in EXTS and p.stat().st_mtime >= desde]
    return sorted(nuevas, key=lambda p: p.stat().st_mtime)


def thread_de(salida_json: str) -> str | None:
    for linea in salida_json.splitlines():
        try:
            o = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if isinstance(o, dict) and o.get("type") == "thread.started":
            return o.get("thread_id")
    return None


def convertir(origen: Path, destino: Path, max_lado: int | None) -> Path:
    """Copia tal cual, o convierte/achica con Pillow. Devuelve dónde quedó (cambia de extensión si no se pudo convertir)."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    a_jpg = destino.suffix.lower() in (".jpg", ".jpeg")
    if not max_lado and destino.suffix.lower() == origen.suffix.lower():
        shutil.copy2(origen, destino)
        return destino
    try:
        from PIL import Image
        with Image.open(origen) as im:
            if max_lado:
                im.thumbnail((max_lado, max_lado), Image.LANCZOS)
            if a_jpg:
                im.convert("RGB").save(destino, quality=90)
            else:
                im.save(destino)
        return destino
    except Exception as e:  # sin Pillow o formato raro: se entrega el original
        destino = destino.with_suffix(origen.suffix)
        print(f"(No pude convertir: {e}. Guardé el original en {destino})")
        shutil.copy2(origen, destino)
        return destino


def modelo_de_la_cuenta() -> str | None:
    """Primer modelo que Codex lista para tu cuenta (models_cache.json de Codex). Evita que falle cuando
    config.toml apunta a un modelo que tu plan no incluye. Si no hay lista, Codex usa el suyo."""
    if os.environ.get("IMAGEN_GPT_MODELO"):
        return os.environ["IMAGEN_GPT_MODELO"]
    try:
        cache = json.loads((CODEX_HOME / "models_cache.json").read_text(encoding="utf-8"))
        visibles = sorted((m for m in cache.get("models", []) if m.get("visibility") == "list"),
                          key=lambda m: m.get("priority", 99))
        return visibles[0]["slug"] if visibles else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def generar(codex: str, a: argparse.Namespace) -> int:
    prompt = a.prompt
    if a.archivo_prompt:
        try:
            prompt = Path(a.archivo_prompt).read_text(encoding="utf-8").strip()
        except OSError as e:
            print(f"No pude leer {a.archivo_prompt}: {e}")
            return 1
    if not prompt or not a.salida:
        print(f'Falta el prompt o la salida. Ejemplo: {LANZADOR} "un faro al atardecer" -o faro.png')
        return 1
    n = max(1, min(a.n, 4))
    for r in a.ref:
        if not Path(r).is_file():
            print(f"No existe la referencia: {r}")
            return 1

    estado, _ = sesion(codex)
    if estado == "api":
        print(AVISO_API)
        return 1
    if estado == "ninguna":
        print(f"Codex no tiene sesión. Entra con tu cuenta de ChatGPT: {LANZADOR} --entrar")
        return 1

    tarea = ("Use the attached image(s) as reference. If the request is an edit, edit the attached image; "
             "otherwise use them as visual reference. ") if a.ref else ""
    instruccion = (
        f"Generate {n} image{'s' if n > 1 else ''} with your BUILT-IN image generation tool (image_gen) ONLY. "
        "Do NOT run any script, do NOT call any API, do NOT run shell commands, do NOT copy or move files. "
        f"{tarea}Aspect ratio: {FORMATOS[a.formato]}. "
        f"{'Each image must be a distinct variation. ' if n > 1 else ''}"
        "Use the user's description faithfully; keep any text written inside the image exactly as given, "
        "in the same language. When done, reply with just: OK.\n\n"
        f"Description:\n{prompt}"
    )

    cmd = [codex, "exec", "--json", "--sandbox", "read-only", "--ephemeral", "--skip-git-repo-check"]
    modelo = modelo_de_la_cuenta()
    if modelo:
        cmd += ["-m", modelo]
    for r in a.ref:
        cmd += ["-i", str(Path(r).resolve())]
    cmd += ["--", "-"]  # "-" = la instrucción llega por la entrada (sin líos de comillas); "--" evita que -i se la trague

    inicio = time.time() - 1
    with tempfile.TemporaryDirectory() as tmp:
        try:
            res = sale(cmd, cwd=tmp, stdin=None, input=instruccion, timeout=900)
        except subprocess.TimeoutExpired:
            print("Codex tardó más de 15 minutos; lo corté.")
            return 1

    nuevas = imagenes_de(thread_de(res.stdout), inicio)
    if not nuevas:
        print("Codex no generó ninguna imagen.")
        ruido = ("rmcp::", "codex_mcp_startup")  # avisos de conectores de Codex que no tienen que ver con la imagen
        salida = "\n".join(l for l in (res.stdout + res.stderr).splitlines() if not any(r in l for r in ruido)).strip()
        print(salida[-1500:])
        print(f"Si es el límite de tu plan, revísalo con: {LANZADOR} --cuota")
        return 1

    destino = Path(a.salida).expanduser()
    elegidas = nuevas[-n:]
    for i, origen in enumerate(elegidas, 1):
        d = destino if len(elegidas) == 1 else destino.with_name(f"{destino.stem}-{i}{destino.suffix}")
        print(convertir(origen, d, a.max).resolve())
    if len(elegidas) < n:
        print(f"(Pediste {n}, Codex generó {len(elegidas)}.)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Imágenes con GPT usando tu suscripción de ChatGPT (no la API)")
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("-o", "--salida")
    ap.add_argument("--formato", choices=FORMATOS, default="cuadrado")
    ap.add_argument("--ref", action="append", default=[], help="imagen de referencia o a editar (repetible)")
    ap.add_argument("-n", type=int, default=1, help="cuántas variantes (máx 4)")
    ap.add_argument("--max", type=int, default=None, help="lado largo máximo en px (ej. 1024 para web)")
    ap.add_argument("--archivo-prompt", help="lee el prompt de un archivo de texto")
    ap.add_argument("--cuota", action="store_true", help="cuánto te queda de tu plan de ChatGPT en Codex")
    ap.add_argument("--entrar", action="store_true", help="entra a Codex con tu cuenta de ChatGPT (abre el navegador)")
    ap.add_argument("--con-codigo", action="store_true", help="con --entrar: da un link y un código en vez de abrir el navegador")
    a = ap.parse_args()

    codex = buscar_codex()
    if not codex:
        print("No encontré Codex. Corre el instalador de esta carpeta (instalar.sh en Mac, instalar.ps1 en Windows): lo baja solo.")
        return 1
    if a.entrar:
        return entrar(codex, a.con_codigo)
    if a.cuota:
        return cuota(codex)
    return generar(codex, a)


if __name__ == "__main__":
    sys.exit(main())
