"""
Planificador de Estudio Automático
----------------------------------
Lee una lista de tareas y exámenes (CSV) con su fecha de entrega y las horas
estimadas, y reparte automáticamente las horas de estudio en los próximos días
priorizando lo que vence antes. Genera:

  * Un plan visual en HTML (calendario día a día)
  * Un archivo .ics para importar en Google Calendar / Outlook / móvil
  * Un resumen en consola con avisos de tareas atrasadas o en riesgo

Uso:
    python planificador.py
    python planificador.py --horas-dia 4 --sin-finde
    python planificador.py --hoy 2026-12-10      # simular otra fecha

Proyecto desarrollado con ayuda de IA.
"""

import argparse
import csv
import sys
import uuid
import math
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

BASE = Path(__file__).parent
CSV_POR_DEFECTO = BASE / "datos" / "tareas.csv"
SALIDA = BASE / "salida"
BLOQUE = 0.5          # el plan se reparte en bloques de media hora
HORA_INICIO = 17      # hora a la que empiezan los bloques en el calendario

COLORES = ["#6366f1", "#10b981", "#f59e0b", "#ef4444", "#06b6d4", "#8b5cf6", "#ec4899"]


# ---------------------------------------------------------------- carga

def cargar_tareas(ruta: Path) -> list[dict]:
    """Lee el CSV: asignatura;tarea;tipo;fecha_entrega;horas;completada"""
    tareas = []
    with open(ruta, encoding="utf-8") as f:
        for n, fila in enumerate(csv.DictReader(f, delimiter=";"), start=2):
            try:
                tareas.append({
                    "id": n - 1,
                    "asignatura": fila["asignatura"].strip(),
                    "tarea": fila["tarea"].strip(),
                    "tipo": fila.get("tipo", "Tarea").strip() or "Tarea",
                    "entrega": datetime.strptime(fila["fecha_entrega"].strip(), "%Y-%m-%d").date(),
                    "horas": math.ceil(float(fila["horas"].replace(",", ".")) / BLOQUE) * BLOQUE,
                    "completada": fila.get("completada", "no").strip().lower() in ("si", "sí", "x", "1", "true"),
                })
            except (KeyError, ValueError) as e:
                print(f"⚠️  Línea {n} ignorada ({e})")
    return tareas


# ---------------------------------------------------------------- lógica

def planificar(tareas: list[dict], hoy: date, horas_dia: float, sin_finde: bool):
    """
    Reparte las horas con el criterio 'primero lo que vence antes' (EDF).
    Cada día (hasta la víspera de cada entrega) se llena hasta 'horas_dia' con las tareas pendientes de entrega
    más próxima. Devuelve el plan {fecha: [(tarea, horas)]} y las tareas en riesgo.
    """
    pendientes = [t for t in tareas if not t["completada"] and t["entrega"] >= hoy]
    for t in pendientes:
        t["restante"] = t["horas"]

    plan: dict[date, list] = {}
    dia = hoy
    ultimo = max((t["entrega"] for t in pendientes), default=hoy)

    while dia <= ultimo:
        if not (sin_finde and dia.weekday() >= 5):
            capacidad = horas_dia
            # Se estudia hasta el día ANTES de la entrega (salvo si la entrega es hoy)
            activas = sorted((t for t in pendientes if t["restante"] > 0
                              and (t["entrega"] > dia or t["entrega"] == hoy)),
                             key=lambda t: (t["entrega"], -t["restante"]))
            for t in activas:
                if capacidad <= 0:
                    break
                asignar = min(t["restante"], capacidad)
                t["restante"] -= asignar
                capacidad -= asignar
                plan.setdefault(dia, []).append((t, asignar))
        dia += timedelta(days=1)

    en_riesgo = [t for t in pendientes if t["restante"] > 0]
    atrasadas = [t for t in tareas if not t["completada"] and t["entrega"] < hoy]
    return plan, en_riesgo, atrasadas


def color_asignatura(asignaturas: list[str]) -> dict:
    return {a: COLORES[i % len(COLORES)] for i, a in enumerate(sorted(set(asignaturas)))}


# ---------------------------------------------------------------- salidas

DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def generar_html(tareas, plan, en_riesgo, atrasadas, hoy, horas_dia) -> str:
    colores = color_asignatura([t["asignatura"] for t in tareas])
    pendientes = [t for t in tareas if not t["completada"]]
    total_h = sum(t["horas"] for t in pendientes if t["entrega"] >= hoy)
    hechas = sum(t["completada"] for t in tareas)

    dias_html = ""
    dias_entrega = {t["entrega"] for t in tareas if not t["completada"] and t["entrega"] >= hoy}
    for dia in sorted(set(plan) | dias_entrega):
        bloques = "".join(
            f'<div class="bloque" style="border-color:{colores[t["asignatura"]]}">'
            f'<b>{escape(t["asignatura"])}</b> · {escape(t["tarea"])}<span>{h:g} h</span></div>'
            for t, h in plan.get(dia, []))
        entregas = [t for t in tareas if t["entrega"] == dia and not t["completada"]]
        marca = "".join(f'<div class="entrega">📌 Entrega: {escape(t["tarea"])}</div>' for t in entregas)
        clase = "dia hoy" if dia == hoy else "dia"
        dias_html += (f'<div class="{clase}"><div class="fecha">{DIAS[dia.weekday()]} {dia:%d/%m}'
                      f'<small>{sum(h for _, h in plan.get(dia, [])):g} h</small></div>{bloques}{marca}</div>')

    filas = ""
    for t in sorted(tareas, key=lambda t: t["entrega"]):
        dias_rest = (t["entrega"] - hoy).days
        if t["completada"]:
            estado = '<span class="ok">✔ Hecha</span>'
        elif dias_rest < 0:
            estado = '<span class="mal">Atrasada</span>'
        elif t in en_riesgo:
            estado = '<span class="mal">En riesgo</span>'
        else:
            estado = f'<span class="pend">{"Mañana" if dias_rest == 1 else "Hoy" if dias_rest == 0 else f"Faltan {dias_rest} días"}</span>'
        filas += (f'<tr><td><i style="background:{colores[t["asignatura"]]}"></i>{escape(t["asignatura"])}</td>'
                  f'<td>{escape(t["tarea"])}</td><td>{escape(t["tipo"])}</td>'
                  f'<td>{t["entrega"]:%d/%m/%Y}</td><td>{t["horas"]:g} h</td><td>{estado}</td></tr>')

    avisos = "".join(f'<li>⏰ <b>{escape(t["tarea"])}</b> ({escape(t["asignatura"])}) venció el {t["entrega"]:%d/%m}</li>' for t in atrasadas)
    avisos += "".join(f'<li>⚠️ <b>{escape(t["tarea"])}</b>: faltan {t["restante"]:g} h que no caben antes de la entrega. Sube las horas diarias.</li>' for t in en_riesgo)
    avisos = avisos or "<li>✅ Todo cabe en el plan. ¡A por ello!</li>"

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Plan de estudio</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:1100px;margin:40px auto;padding:0 20px;color:#1f2937;background:#f9fafb}}
 h1{{margin-bottom:4px}} .sub{{color:#6b7280;margin-top:0}}
 .kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:24px 0}}
 .kpi{{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:14px}} .kpi b{{display:block;font-size:22px;margin-top:4px}}
 .card{{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:18px;margin-bottom:18px}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}}
 .dia{{border:1px solid #e5e7eb;border-radius:8px;padding:10px;background:#fcfcfd}} .dia.hoy{{border:2px solid #6366f1}}
 .fecha{{font-weight:600;margin-bottom:6px;display:flex;justify-content:space-between}} .fecha small{{color:#6b7280;font-weight:400}}
 .bloque{{border-left:4px solid;background:#fff;padding:5px 8px;margin:4px 0;font-size:13px;border-radius:4px;display:flex;flex-direction:column}}
 .bloque span{{color:#6b7280;font-size:12px}} .entrega{{font-size:12px;color:#b91c1c;margin-top:4px}}
 table{{width:100%;border-collapse:collapse;font-size:14px}} td,th{{padding:7px 8px;border-bottom:1px solid #f3f4f6;text-align:left}}
 td i{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}}
 .ok{{color:#059669}} .mal{{color:#dc2626;font-weight:600}} .pend{{color:#6b7280}}
</style></head><body>
<h1>📚 Plan de estudio</h1>
<p class="sub">Generado el {hoy:%d/%m/%Y} · {horas_dia:g} h de estudio al día</p>
<div class="kpis">
 <div class="kpi">Tareas pendientes<b>{len(pendientes)}</b></div>
 <div class="kpi">Completadas<b style="color:#059669">{hechas}/{len(tareas)}</b></div>
 <div class="kpi">Horas por estudiar<b>{total_h:g} h</b></div>
 <div class="kpi">Días con estudio<b>{len(plan)}</b></div>
</div>
<div class="card"><h2>Avisos</h2><ul>{avisos}</ul></div>
<div class="card"><h2>Calendario</h2><div class="grid">{dias_html}</div></div>
<div class="card"><h2>Todas las tareas</h2>
<table><tr><th>Asignatura</th><th>Tarea</th><th>Tipo</th><th>Entrega</th><th>Horas</th><th>Estado</th></tr>{filas}</table></div>
</body></html>"""


def generar_ics(tareas, plan) -> str:
    """Crea un calendario iCalendar con las entregas y los bloques de estudio."""
    ahora = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    eventos = []

    def evento(resumen, inicio, fin, todo_el_dia=False):
        fmt = "%Y%m%d" if todo_el_dia else "%Y%m%dT%H%M%S"
        tipo = ";VALUE=DATE" if todo_el_dia else ""
        eventos.append("\r\n".join([
            "BEGIN:VEVENT", f"UID:{uuid.uuid4()}@planificador", f"DTSTAMP:{ahora}",
            f"DTSTART{tipo}:{inicio.strftime(fmt)}", f"DTEND{tipo}:{fin.strftime(fmt)}",
            f"SUMMARY:{resumen}", "END:VEVENT"]))

    for t in tareas:
        if not t["completada"]:
            evento(f"📌 Entrega: {t['tarea']} ({t['asignatura']})", t["entrega"],
                   t["entrega"] + timedelta(days=1), todo_el_dia=True)

    for dia, bloques in plan.items():
        inicio = datetime.combine(dia, datetime.min.time()).replace(hour=HORA_INICIO)
        for t, horas in bloques:
            fin = inicio + timedelta(hours=horas)
            evento(f"📖 {t['asignatura']}: {t['tarea']}", inicio, fin)
            inicio = fin

    return "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//PlanificadorEstudio//ES",
                        "CALSCALE:GREGORIAN", *eventos, "END:VCALENDAR"]) + "\r\n"


# ---------------------------------------------------------------- main

def main() -> None:
    p = argparse.ArgumentParser(description="Reparte automáticamente tus horas de estudio.")
    p.add_argument("-f", "--fichero", type=Path, default=CSV_POR_DEFECTO, help="CSV de tareas")
    p.add_argument("--horas-dia", type=float, default=3, help="Horas de estudio al día (por defecto 3)")
    p.add_argument("--sin-finde", action="store_true", help="No planificar sábados ni domingos")
    p.add_argument("--hoy", help="Fecha de inicio AAAA-MM-DD (por defecto, hoy)")
    args = p.parse_args()

    if not args.fichero.exists():
        sys.exit(f"❌ No existe el fichero {args.fichero}")

    hoy = datetime.strptime(args.hoy, "%Y-%m-%d").date() if args.hoy else date.today()
    tareas = cargar_tareas(args.fichero)
    plan, en_riesgo, atrasadas = planificar(tareas, hoy, args.horas_dia, args.sin_finde)

    SALIDA.mkdir(exist_ok=True)
    (SALIDA / "plan_estudio.html").write_text(
        generar_html(tareas, plan, en_riesgo, atrasadas, hoy, args.horas_dia), encoding="utf-8")
    (SALIDA / "plan_estudio.ics").write_text(generar_ics(tareas, plan), encoding="utf-8", newline="")

    print(f"📚 {len(tareas)} tareas leídas · {sum(not t['completada'] for t in tareas)} pendientes")
    print("\n🗓️  Próximos 3 días:")
    for dia in sorted(plan)[:3]:
        print(f"  {DIAS[dia.weekday()]} {dia:%d/%m}: " +
              ", ".join(f"{t['asignatura']} ({h:g} h)" for t, h in plan[dia]))
    for t in atrasadas:
        print(f"⏰ Atrasada: {t['tarea']} ({t['asignatura']})")
    for t in en_riesgo:
        print(f"⚠️  En riesgo: {t['tarea']} — faltan {t['restante']:g} h")
    print(f"\n📄 Plan:       {SALIDA / 'plan_estudio.html'}")
    print(f"📅 Calendario: {SALIDA / 'plan_estudio.ics'}  (impórtalo en Google Calendar)")


if __name__ == "__main__":
    main()
