"""
Planificador de Estudio · Aplicación web local
----------------------------------------------
Abre una pantalla en el navegador para gestionar tus tareas y exámenes sin
tocar el CSV. Cada vez que añades, completas o borras algo, el plan de estudio
se recalcula automáticamente.

  * Añadir tareas, prácticas, exámenes y proyectos
  * Marcarlas como hechas (o deshacerlo) y borrarlas
  * Ver qué toca estudiar hoy y mañana
  * Cambiar las horas de estudio al día y descansar el fin de semana
  * Ver el plan completo y descargar el calendario (.ics) para el móvil

Uso:
    python app_planificador.py      (se abre solo en el navegador)
    Para cerrarlo: Ctrl + C en la terminal, o el botón ⏹ de VS Code.

Solo usa la librería estándar de Python: no hay que instalar nada.
Proyecto desarrollado con ayuda de IA.
"""

import csv
import json
import socket
import threading
import webbrowser
from datetime import date, datetime, timedelta
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

from planificador import (BASE, BLOQUE, CSV_POR_DEFECTO, DIAS, cargar_tareas,
                          color_asignatura, generar_html, generar_ics,
                          planificar)

CSV = CSV_POR_DEFECTO
AJUSTES = BASE / "datos" / "ajustes.json"
TIPOS = ["Tarea", "Práctica", "Examen", "Proyecto"]


# ---------------------------------------------------------------- datos

def leer_tareas() -> list[dict]:
    if not CSV.exists():
        CSV.parent.mkdir(parents=True, exist_ok=True)
        guardar_tareas([])
    return cargar_tareas(CSV)


def guardar_tareas(tareas: list[dict]) -> None:
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["asignatura", "tarea", "tipo", "fecha_entrega", "horas", "completada"])
        for t in tareas:
            w.writerow([t["asignatura"], t["tarea"], t["tipo"], t["entrega"].isoformat(),
                        f'{t["horas"]:g}', "si" if t["completada"] else "no"])


def leer_ajustes() -> dict:
    try:
        return {"horas_dia": 3, "sin_finde": False, **json.loads(AJUSTES.read_text(encoding="utf-8"))}
    except (FileNotFoundError, json.JSONDecodeError):
        return {"horas_dia": 3, "sin_finde": False}


def guardar_ajustes(ajustes: dict) -> None:
    AJUSTES.parent.mkdir(parents=True, exist_ok=True)
    AJUSTES.write_text(json.dumps(ajustes, indent=2), encoding="utf-8")


def calcular():
    """Carga tareas y ajustes y devuelve todo lo necesario para pintar."""
    tareas, aj, hoy = leer_tareas(), leer_ajustes(), date.today()
    plan, en_riesgo, atrasadas = planificar(tareas, hoy, aj["horas_dia"], aj["sin_finde"])
    return tareas, aj, hoy, plan, en_riesgo, atrasadas


# ---------------------------------------------------------------- página

CSS = """
 *{box-sizing:border-box}
 body{font-family:system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 20px;color:#1f2937;background:#f3f4f6}
 h1{margin:0 0 4px} h2{margin:0 0 14px;font-size:19px} .sub{color:#6b7280;margin:0 0 20px}
 .card{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:18px;margin-bottom:16px}
 .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}
 .kpi{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px} .kpi b{display:block;font-size:22px;margin-top:4px}
 .dos{display:grid;grid-template-columns:1fr 1fr;gap:16px}
 form.nuevo{display:grid;grid-template-columns:1.2fr 1.6fr 1fr 1fr 90px auto;gap:10px;align-items:end}
 label{font-size:13px;color:#4b5563;display:flex;flex-direction:column;gap:4px}
 input,select{font:inherit;padding:9px 10px;border:1px solid #d1d5db;border-radius:8px;background:#fff;width:100%}
 button,.btn{font:inherit;cursor:pointer}
 .btn{background:#6366f1;color:#fff;border:0;border-radius:8px;padding:10px 16px;font-weight:600;text-decoration:none;display:inline-block;white-space:nowrap}
 .btn:hover{filter:brightness(.93)} .verde{background:#059669} .gris{background:#4b5563}
 .acciones{display:flex;gap:10px;flex-wrap:wrap}
 .bloque{border-left:4px solid;background:#f9fafb;padding:7px 10px;margin:6px 0;border-radius:4px;font-size:14px;display:flex;justify-content:space-between;gap:8px}
 .bloque span{color:#6b7280;white-space:nowrap} .nada{color:#9ca3af}
 table{width:100%;border-collapse:collapse;font-size:14px} td,th{padding:8px;border-bottom:1px solid #f3f4f6;text-align:left}
 td i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
 tr.hecha td{color:#9ca3af;text-decoration:line-through} tr.hecha td:last-child,tr.hecha td:nth-last-child(2){text-decoration:none}
 .tag{padding:2px 8px;border-radius:999px;font-size:12px;font-weight:600;text-decoration:none!important;display:inline-block}
 .t-rojo{background:#fee2e2;color:#b91c1c} .t-ambar{background:#fef3c7;color:#92400e} .t-verde{background:#d1fae5;color:#065f46} .t-gris{background:#f3f4f6;color:#4b5563}
 .ico{border:1px solid #d1d5db;background:#fff;border-radius:6px;padding:3px 9px} .ico:hover{background:#ecfdf5}
 .x{border:0;background:none;color:#9ca3af;font-size:15px} .x:hover{color:#dc2626}
 .msg{padding:10px 14px;border-radius:8px;margin-bottom:14px} .ok{background:#d1fae5;color:#065f46} .err{background:#fee2e2;color:#991b1b}
 ul.avisos{margin:0;padding-left:18px} ul.avisos li{margin:4px 0}
 form.ajustes{display:flex;gap:14px;align-items:end;flex-wrap:wrap} form.ajustes label{width:150px}
 .check{flex-direction:row;align-items:center;gap:6px;width:auto!important;padding-bottom:10px} .check input{width:auto}
 @media(max-width:850px){.dos,.kpis{grid-template-columns:1fr} form.nuevo{grid-template-columns:1fr 1fr}}
"""


def bloque_dia(dia, plan, colores) -> str:
    bloques = plan.get(dia, [])
    if not bloques:
        return '<p class="nada">Día libre 🎉</p>'
    return "".join(f'<div class="bloque" style="border-color:{colores[t["asignatura"]]}">'
                   f'<div><b>{escape(t["asignatura"])}</b> · {escape(t["tarea"])}</div><span>{h:g} h</span></div>'
                   for t, h in bloques)


def pagina(ok: str = "", error: str = "") -> str:
    tareas, aj, hoy, plan, en_riesgo, atrasadas = calcular()
    colores = color_asignatura([t["asignatura"] for t in tareas] or ["-"])
    pendientes = [t for t in tareas if not t["completada"]]
    horas = sum(t["horas"] for t in pendientes if t["entrega"] >= hoy)
    proxima = min((t for t in pendientes if t["entrega"] >= hoy), key=lambda t: t["entrega"], default=None)
    manana = hoy + timedelta(days=1)

    avisos = "".join(f'<li>⏰ <b>{escape(t["tarea"])}</b> ({escape(t["asignatura"])}) venció el {t["entrega"]:%d/%m}. '
                     f'¿Ya la hiciste? Márcala como hecha.</li>' for t in atrasadas)
    avisos += "".join(f'<li>⚠️ <b>{escape(t["tarea"])}</b>: faltan {t["restante"]:g} h que no caben antes de la entrega. '
                      f'Sube las horas de estudio al día.</li>' for t in en_riesgo)
    avisos = f'<div class="card"><h2>Avisos</h2><ul class="avisos">{avisos}</ul></div>' if avisos else ""

    def estado(t):
        dias = (t["entrega"] - hoy).days
        if t["completada"]:
            return '<span class="tag t-verde">✔ Hecha</span>'
        if dias < 0:
            return '<span class="tag t-rojo">Atrasada</span>'
        if t in en_riesgo:
            return '<span class="tag t-rojo">En riesgo</span>'
        if dias == 0:
            return '<span class="tag t-ambar">¡Hoy!</span>'
        if dias == 1:
            return '<span class="tag t-ambar">Mañana</span>'
        if dias <= 3:
            return f'<span class="tag t-ambar">Faltan {dias} días</span>'
        return f'<span class="tag t-gris">Faltan {dias} días</span>'

    filas = ""
    for i, t in sorted(enumerate(tareas), key=lambda x: (x[1]["completada"], x[1]["entrega"])):
        boton = "↺" if t["completada"] else "✔"
        titulo = "Marcar como pendiente" if t["completada"] else "Marcar como hecha"
        filas += (f'<tr class="{"hecha" if t["completada"] else ""}">'
                  f'<td><i style="background:{colores[t["asignatura"]]}"></i>{escape(t["asignatura"])}</td>'
                  f'<td>{escape(t["tarea"])}</td><td>{escape(t["tipo"])}</td>'
                  f'<td>{t["entrega"]:%d/%m/%Y}</td><td>{t["horas"]:g} h</td><td>{estado(t)}</td>'
                  f'<td><form method="post" action="/completar"><input type="hidden" name="id" value="{i}">'
                  f'<button class="ico" title="{titulo}">{boton}</button></form></td>'
                  f'<td><form method="post" action="/borrar" onsubmit="return confirm(\'¿Borrar esta tarea?\')">'
                  f'<input type="hidden" name="id" value="{i}"><button class="x" title="Borrar">✕</button></form></td></tr>')
    filas = filas or '<tr><td colspan="8" class="nada" style="text-align:center;padding:30px">No hay tareas. ¡Añade la primera!</td></tr>'

    asignaturas = sorted({t["asignatura"] for t in tareas})
    tipos = "".join(f"<option>{t}</option>" for t in TIPOS)

    cuerpo = f"""
<h1>📚 Planificador de Estudio</h1>
<p class="sub">Apunta tus tareas y exámenes: el plan de estudio se reparte solo según las fechas de entrega.</p>
<div class="card">
 <form class="nuevo" method="post" action="/anadir">
  <label>Asignatura<input name="asignatura" list="asigs" placeholder="Programación" required maxlength="40"></label>
  <label>Tarea / examen<input name="tarea" placeholder="Examen tema 4" required maxlength="80"></label>
  <label>Tipo<select name="tipo">{tipos}</select></label>
  <label>Fecha de entrega<input type="date" name="fecha" min="{hoy.isoformat()}" required></label>
  <label>Horas<input type="number" name="horas" min="0.5" step="0.5" value="2" required></label>
  <button class="btn">Añadir</button>
  <datalist id="asigs">{"".join(f'<option value="{escape(a)}">' for a in asignaturas)}</datalist>
 </form>
</div>
<div class="kpis">
 <div class="kpi">Pendientes<b>{len(pendientes)}</b></div>
 <div class="kpi">Completadas<b style="color:#059669">{len(tareas) - len(pendientes)}/{len(tareas)}</b></div>
 <div class="kpi">Horas por estudiar<b>{horas:g} h</b></div>
 <div class="kpi">Próxima entrega<b style="font-size:17px">{f'{escape(proxima["tarea"])} · {proxima["entrega"]:%d/%m}' if proxima else '—'}</b></div>
</div>
{avisos}
<div class="dos">
 <div class="card"><h2>📖 Hoy toca · {DIAS[hoy.weekday()]} {hoy:%d/%m}</h2>{bloque_dia(hoy, plan, colores)}</div>
 <div class="card"><h2>🗓️ Mañana · {DIAS[manana.weekday()]} {manana:%d/%m}</h2>{bloque_dia(manana, plan, colores)}</div>
</div>
<div class="card">
 <div style="display:flex;justify-content:space-between;align-items:end;gap:14px;flex-wrap:wrap">
  <form class="ajustes" method="post" action="/ajustes">
   <label>Horas de estudio al día<input type="number" name="horas_dia" min="0.5" max="12" step="0.5" value="{aj['horas_dia']:g}"></label>
   <label class="check"><input type="checkbox" name="sin_finde" {"checked" if aj["sin_finde"] else ""}> Descansar el fin de semana</label>
   <button class="btn gris">Guardar</button>
  </form>
  <div class="acciones">
   <a class="btn" href="/plan" target="_blank">🗓️ Ver plan completo</a>
   <a class="btn verde" href="/calendario">📅 Descargar calendario</a>
  </div>
 </div>
</div>
<div class="card"><h2>📋 Tareas</h2>
 <table><tr><th>Asignatura</th><th>Tarea</th><th>Tipo</th><th>Entrega</th><th>Horas</th><th>Estado</th><th></th><th></th></tr>{filas}</table>
</div>"""
    mensaje = (f'<div class="msg ok">{escape(ok)}</div>' if ok else "") + \
              (f'<div class="msg err">{escape(error)}</div>' if error else "")
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Planificador de Estudio</title>
<style>{CSS}</style></head><body>{mensaje}{cuerpo}</body></html>"""


# ---------------------------------------------------------------- servidor

class App(BaseHTTPRequestHandler):

    def _enviar(self, cuerpo, codigo=200, tipo="text/html; charset=utf-8", extra=None):
        datos = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(datos)

    def _volver(self, **params):
        params = {k: v for k, v in params.items() if v}
        self.send_response(303)
        self.send_header("Location", "/" + (f"?{urlencode(params)}" if params else ""))
        self.end_headers()

    def _formulario(self) -> dict:
        largo = int(self.headers.get("Content-Length", 0))
        return {k: v[0].strip() for k, v in parse_qs(self.rfile.read(largo).decode("utf-8")).items()}

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            self._enviar(pagina(q.get("ok", ""), q.get("error", "")))
        elif url.path == "/plan":
            tareas, aj, hoy, plan, en_riesgo, atrasadas = calcular()
            self._enviar(generar_html(tareas, plan, en_riesgo, atrasadas, hoy, aj["horas_dia"]))
        elif url.path == "/calendario":
            tareas, _, _, plan, _, _ = calcular()
            self._enviar(generar_ics(tareas, plan), tipo="text/calendar; charset=utf-8",
                         extra={"Content-Disposition": 'attachment; filename="plan_estudio.ics"'})
        else:
            self._enviar("<h1>404</h1>", 404)

    def do_POST(self):
        f = self._formulario()
        tareas = leer_tareas()
        try:
            if self.path == "/anadir":
                asignatura = f.get("asignatura", "").replace(";", ",")
                nombre = f.get("tarea", "").replace(";", ",")
                if not asignatura or not nombre:
                    raise ValueError("Rellena la asignatura y la tarea")
                entrega = datetime.strptime(f.get("fecha", ""), "%Y-%m-%d").date()
                horas = float(f.get("horas", "0").replace(",", "."))
                if horas <= 0:
                    raise ValueError("Las horas tienen que ser mayores que 0")
                horas = max(BLOQUE, round(horas / BLOQUE) * BLOQUE)
                tipo = f.get("tipo") if f.get("tipo") in TIPOS else "Tarea"
                tareas.append({"asignatura": asignatura, "tarea": nombre, "tipo": tipo,
                               "entrega": entrega, "horas": horas, "completada": False})
                guardar_tareas(tareas)
                self._volver(ok=f"Añadida: {nombre} ({asignatura}) para el {entrega:%d/%m}. El plan se ha recalculado.")

            elif self.path == "/completar":
                t = tareas[int(f.get("id", "-1"))]
                t["completada"] = not t["completada"]
                guardar_tareas(tareas)
                self._volver(ok=f"¡Bien! {t['tarea']} completada 🎉" if t["completada"]
                             else f"{t['tarea']} vuelve a estar pendiente")

            elif self.path == "/borrar":
                t = tareas.pop(int(f.get("id", "-1")))
                guardar_tareas(tareas)
                self._volver(ok=f"Borrada: {t['tarea']}")

            elif self.path == "/ajustes":
                horas = float(f.get("horas_dia", "3").replace(",", "."))
                if not 0.5 <= horas <= 12:
                    raise ValueError("Las horas al día tienen que estar entre 0,5 y 12")
                guardar_ajustes({"horas_dia": horas, "sin_finde": "sin_finde" in f})
                self._volver(ok=f"Ajustes guardados: {horas:g} h al día"
                                f"{', sin fines de semana' if 'sin_finde' in f else ''}.")
            else:
                self._enviar("<h1>404</h1>", 404)

        except IndexError:
            self._volver(error="No se ha encontrado esa tarea")
        except ValueError as e:
            texto = str(e)
            if "does not match" in texto or "could not convert" in texto or "invalid literal" in texto:
                texto = "Revisa la fecha y las horas"
            self._volver(error=texto)

    def log_message(self, *args):
        pass


def puerto_libre(inicio: int = 8000) -> int:
    for p in range(inicio, inicio + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    raise RuntimeError("No hay puertos libres")


def main() -> None:
    puerto = puerto_libre()
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), App)
    url = f"http://localhost:{puerto}"
    print(f"📚 Planificador de Estudio abierto en {url}")
    print("   Para cerrarlo pulsa Ctrl + C (o el botón ⏹ en VS Code)")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Cerrado")


if __name__ == "__main__":
    main()
