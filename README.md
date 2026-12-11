# 📚 Planificador de Estudio Automático

> 🤖 **Proyecto desarrollado con IA.** Lo he creado con ayuda de inteligencia artificial para practicar la automatización con Python y resolver un problema real del día a día: organizar el estudio del ciclo junto con el trabajo.

Script en **Python** que **reparte automáticamente tus horas de estudio**. Le das una lista de tareas y exámenes, con su fecha de entrega y las horas que crees que te llevarán, y el script genera un **plan día a día**, un **calendario para el móvil (.ics)** y **avisos** de lo que está atrasado o en riesgo.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![HTML](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![IA](https://img.shields.io/badge/Hecho%20con-IA-8A2BE2?style=for-the-badge)

---

## ✨ Qué hace

- 🖥️ **Tiene una aplicación con pantalla** que se abre en el navegador: añades tareas, las marcas como hechas y ves qué te toca estudiar hoy y mañana, sin tocar ningún archivo.
- 📥 **Lee** tus tareas, prácticas y exámenes desde un CSV.
- 🧮 **Planifica automáticamente:** reparte las horas en bloques de 30 minutos priorizando lo que se entrega antes (algoritmo *Earliest Deadline First*).
- 🗓️ **Respeta tu tiempo:** tú eliges cuántas horas al día estudias y si descansas el fin de semana.
- ⚠️ **Avisa** de las tareas atrasadas y de las que no te da tiempo a terminar antes de la entrega.
- 📊 **Genera un plan visual en HTML** con el calendario, colores por asignatura y el estado de cada tarea.
- 📅 **Exporta un archivo `.ics`** con las entregas y los bloques de estudio, para importarlo en **Google Calendar, Outlook o el móvil**.

## 🖼️ Capturas

**Aplicación**

![Aplicación](PlanificadorEstudio/captura_app.png)

**Plan completo**

![Plan de estudio](PlanificadorEstudio/captura_plan.png)

## 📂 Estructura

```
PlanificadorEstudio/
├── app_planificador.py   # Aplicación con pantalla (se abre en el navegador)
├── planificador.py       # Lógica: planificación, plan HTML y calendario .ics
├── datos/
│   ├── tareas.csv        # Tareas de ejemplo
│   └── ajustes.json      # Se crea al guardar los ajustes desde la app
└── salida/               # Se crea al ejecutar: plan HTML + calendario .ics
```

## ▶️ Cómo usarlo

**Requisitos:** Python 3.10 o superior. No hace falta instalar nada más.

> 📁 Los ficheros del proyecto están en la carpeta [`PlanificadorEstudio/`](PlanificadorEstudio). Los comandos de abajo se ejecutan desde dentro de ella (`cd PlanificadorEstudio`).

### Opción 1: con la aplicación (recomendado)

```bash
python app_planificador.py
```

Se abre sola en el navegador. Desde ahí puedes:
- ➕ **Añadir** tareas, prácticas, exámenes y proyectos.
- ✔ **Marcarlas como hechas** (o deshacerlo con ↺) y ✕ **borrarlas**.
- 📖 Ver **qué toca estudiar hoy y mañana**.
- ⚙️ Cambiar las **horas de estudio al día** y elegir si **descansas el fin de semana**.
- 🗓️ Ver el **plan completo** y 📅 **descargar el calendario** para el móvil.

El plan se recalcula automáticamente con cada cambio. Para cerrar la aplicación, pulsa `Ctrl + C` en la terminal.

### Opción 2: desde la terminal

```bash
# Plan con 3 h de estudio al día (por defecto)
python planificador.py

# 4 h al día y sin estudiar el fin de semana
python planificador.py --horas-dia 4 --sin-finde

# Simular el plan desde otra fecha
python planificador.py --hoy 2026-12-10
```

Salida en la terminal:

```
📚 9 tareas leídas · 8 pendientes

🗓️  Próximos 3 días:
  Jue 10/12: Sistemas de Gestión Empresarial (1.5 h), Programación (1.5 h)
  Vie 11/12: Programación (2.5 h), Desarrollo de Interfaces (0.5 h)
  Sáb 12/12: Desarrollo de Interfaces (2.5 h), Bases de Datos (0.5 h)
⏰ Atrasada: Script creación de tablas (Bases de Datos)

📄 Plan:       salida/plan_estudio.html
📅 Calendario: salida/plan_estudio.ics
```

### Importar el calendario en Google Calendar
1. Abre Google Calendar en el ordenador.
2. Pulsa la ⚙️ y entra en **Configuración**, luego en **Importar y exportar**.
3. Selecciona `salida/plan_estudio.ics` y pulsa **Importar**.

## ⚙️ Formato del CSV

Separado por `;`:

```
asignatura;tarea;tipo;fecha_entrega;horas;completada
Bases de Datos;Examen SQL;Examen;2026-12-16;6;no
Programación;Ejercicios de excepciones;Tarea;2026-12-05;2;si
```

Cuando termines una tarea, cambia `completada` a `si` y vuelve a ejecutar el script: el plan se recalcula solo.

## 🧠 Lo que he aprendido

- Diseñar un **algoritmo de planificación** (*Earliest Deadline First*)
- Trabajar con **fechas** en Python (`datetime`, `timedelta`)
- Generar ficheros en el formato estándar **iCalendar (.ics)**
- Crear una **aplicación web local** con `http.server`: formularios, validación, guardado de ajustes en JSON y descarga de ficheros
- Crear **informes HTML** desde código
- Usar la **IA como apoyo** para diseñar la lógica y documentar el proyecto

---

👤 **Autor:** Gabriel González-Chamarro · [GitHub](https://github.com/gabiggg-prog)
