# Creates sample PDF documents for a made-up company, to test the assistant.
# Vertiente Logística S.L. does not exist: every name, address, email and figure
# here is invented. The PDFs are written to docs/ with LibreOffice.
#
# Usage: python3 make_samples.py

import html
import shutil
import subprocess
import tempfile
from pathlib import Path

COMPANY = "Vertiente Logística S.L."
FOOTER = f"{COMPANY} es una empresa ficticia. Documento de ejemplo creado para pruebas."
DOCS = Path(__file__).with_name("docs")

STYLE = """
body { font-family: 'DejaVu Sans', sans-serif; font-size: 10.5pt; line-height: 1.45; }
h1 { font-size: 18pt; margin-bottom: 2pt; }
h2 { font-size: 13pt; margin-top: 16pt; }
.meta { color: #555; font-size: 9pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; }
th, td { border: 1px solid #888; padding: 4pt 6pt; text-align: left; vertical-align: top; }
th { background: #e4e8ee; }
.footer { color: #777; font-size: 8pt; margin-top: 24pt; border-top: 1px solid #aaa; padding-top: 4pt; }
"""


# Builds a small HTML table from a header row and data rows
def table(header, *rows):
    head = "".join(f"<th>{html.escape(c)}</th>" for c in header)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


# Each document: file name, title, code and version, and its sections in HTML
DOCUMENTS = [
    ("manual-empleado", "Manual del empleado", "RRHH-01 · versión 4.2 · enero 2026", [
        ("1. Bienvenida", """<p>Este manual recoge las normas de trabajo de Vertiente Logística S.L. para toda la plantilla
        de oficinas y almacenes. Ante cualquier duda, contacta con el departamento de Personas en
        <b>personas@vertiente.example</b> o en la extensión 2100.</p>"""),
        ("2. Horario de trabajo", """<p>El horario general de oficinas es de <b>8:30 a 17:30</b> de lunes a jueves, con una hora
        para comer, y de <b>8:00 a 14:00</b> los viernes. Existe flexibilidad de entrada y salida de
        <b>una hora</b> antes o después, siempre que se cumpla la jornada semanal de 40 horas.</p>
        <p>Durante <b>julio y agosto</b> se aplica jornada intensiva de <b>8:00 a 15:00</b>. El personal de
        almacén trabaja a turnos según el calendario publicado por su responsable cada mes.</p>"""),
        ("3. Vacaciones y permisos", """<p>Cada persona tiene derecho a <b>23 días laborables de vacaciones</b> al año. Las
        vacaciones se solicitan en el portal <b>Personas</b> con al menos <b>15 días naturales de antelación</b>
        y deben ser aprobadas por el responsable directo. Se pueden trasladar como máximo
        <b>5 días</b> al año siguiente, que deberán disfrutarse antes del 31 de marzo.</p>""" + table(
            ("Permiso", "Duración"),
            ("Matrimonio o pareja de hecho", "15 días naturales"),
            ("Nacimiento, adopción o acogida", "Según la ley vigente"),
            ("Mudanza de domicilio", "1 día laborable"),
            ("Fallecimiento de familiar de primer grado", "3 días laborables (5 si hay desplazamiento)"),
            ("Asuntos propios", "2 días laborables al año"),
        )),
        ("4. Teletrabajo", """<p>El personal de oficinas puede teletrabajar hasta <b>2 días por semana</b> una vez superados
        los <b>3 primeros meses</b> en la empresa. Los días de teletrabajo se acuerdan con el responsable
        y se registran en el portal Personas. La empresa entrega un portátil y abona
        <b>30 euros al mes</b> como compensación de gastos a quien teletrabaje de forma regular.</p>"""),
        ("5. Periodo de prueba y formación", """<p>El periodo de prueba es de <b>6 meses</b> para perfiles técnicos y titulados y de
        <b>2 meses</b> para el resto. Cada persona dispone de <b>40 horas de formación al año</b> dentro de la
        jornada. Las solicitudes de cursos externos se envían a formacion@vertiente.example.</p>"""),
        ("6. Registro de jornada", """<p>Es obligatorio fichar al entrar y al salir con la aplicación <b>Fichaje</b> o en los
        terminales de los almacenes. Los olvidos se corrigen en el portal Personas en un plazo de
        <b>48 horas</b>.</p>"""),
    ]),
    ("politica-gastos-viajes", "Política de gastos y viajes", "FIN-03 · versión 2.1 · marzo 2026", [
        ("1. Objetivo", """<p>Esta política fija cómo se reservan los viajes de trabajo y qué gastos reembolsa la
        empresa. Se aplica a toda la plantilla y a los colaboradores que viajen en nombre de
        Vertiente Logística.</p>"""),
        ("2. Reservas", """<p>Los viajes se reservan a través de la agencia concertada con al menos <b>7 días de
        antelación</b> siempre que sea posible. Para trayectos de menos de <b>4 horas</b> se usa el tren en
        clase turista. El avión se reserva en clase turista; la clase business solo se autoriza en
        vuelos de más de <b>8 horas</b> y con aprobación de Dirección.</p>"""),
        ("3. Límites de gasto", table(
            ("Concepto", "España", "Extranjero"),
            ("Hotel (por noche)", "hasta 110 €", "hasta 160 €"),
            ("Dieta completa (por día)", "55 €", "80 €"),
            ("Media dieta (sin pernoctar)", "27 €", "40 €"),
            ("Kilometraje en vehículo propio", "0,26 € por km", "No aplica"),
        ) + """<p>Los peajes y el aparcamiento se reembolsan aparte presentando el justificante. No se
        reembolsan bebidas alcohólicas, minibar ni multas de tráfico.</p>"""),
        ("4. Aprobaciones", """<p>Todo viaje requiere la aprobación del responsable directo. Los gastos superiores a
        <b>300 euros</b> por viaje necesitan además la aprobación del departamento de Finanzas, y los
        superiores a <b>2.000 euros</b>, la de Dirección.</p>"""),
        ("5. Liquidación de gastos", """<p>Los gastos se presentan en la aplicación <b>Gastos</b> en un plazo máximo de
        <b>30 días naturales</b> desde la vuelta del viaje, con el ticket o factura de cada importe.
        Los gastos presentados fuera de plazo no se reembolsan. Finanzas paga las liquidaciones
        aprobadas en la nómina del mes siguiente.</p>
        <p>Las personas que viajan más de 6 veces al año pueden solicitar una <b>tarjeta corporativa</b>
        con un límite mensual de 3.000 euros.</p>"""),
    ]),
    ("politica-seguridad-informatica", "Política de seguridad de la información", "TI-02 · versión 3.0 · febrero 2026", [
        ("1. Alcance", """<p>Esta política se aplica a todos los equipos, cuentas y datos de Vertiente Logística, y a
        cualquier persona que acceda a ellos, incluidos colaboradores externos.</p>"""),
        ("2. Contraseñas y acceso", """<p>Las contraseñas deben tener un mínimo de <b>14 caracteres</b>. No es obligatorio
        cambiarlas periódicamente, pero sí de inmediato si se sospecha que están comprometidas. Se
        recomienda usar el gestor de contraseñas corporativo.</p>
        <p>La <b>verificación en dos pasos (MFA)</b> es obligatoria en el correo, la VPN y todas las
        aplicaciones de la empresa. Nunca compartas tu contraseña ni un código de verificación,
        tampoco con el equipo de Sistemas: nunca te los pedirá.</p>"""),
        ("3. Uso de equipos", """<p>La pantalla se bloquea automáticamente tras <b>5 minutos</b> de inactividad, y debe
        bloquearse manualmente al levantarse del puesto. Está prohibido conectar <b>memorias USB</b>
        personales; para intercambiar archivos se usa la nube corporativa. Fuera de la oficina, el
        acceso a los sistemas internos se hace siempre a través de la <b>VPN</b>.</p>"""),
        ("4. Clasificación de la información", table(
            ("Nivel", "Ejemplos", "Puede compartirse con"),
            ("Pública", "Web, catálogo comercial", "Cualquier persona"),
            ("Interna", "Manuales, organigrama", "Plantilla y colaboradores"),
            ("Confidencial", "Contratos, precios pactados con clientes", "Solo quien lo necesite para su trabajo"),
            ("Restringida", "Nóminas, datos de salud", "Personas autorizadas por Dirección"),
        )),
        ("5. Incidentes y phishing", """<p>Cualquier correo sospechoso se reenvía como adjunto a
        <b>seguridad@vertiente.example</b> sin abrir enlaces ni archivos. La pérdida o robo de un portátil
        o móvil de empresa, o cualquier sospecha de incidente, debe comunicarse en un plazo máximo
        de <b>1 hora</b> llamando a Sistemas a la extensión <b>2300</b>, disponible las 24 horas.</p>"""),
    ]),
    ("procedimiento-soporte-clientes", "Procedimiento de soporte a clientes", "OPS-05 · versión 1.4 · abril 2026", [
        ("1. Canales de atención", """<p>Los clientes pueden abrir incidencias en el portal de clientes, por correo a
        <b>soporte@vertiente.example</b> o por teléfono. El horario general de soporte es de lunes a
        viernes de <b>8:00 a 20:00</b>. Las incidencias de prioridad P1 se atienden <b>24 horas, 7 días
        a la semana</b> mediante el teléfono de guardia.</p>"""),
        ("2. Prioridades y tiempos de servicio", """<p>Cada incidencia recibe una prioridad al abrirse. Los tiempos se cuentan en horario
        de soporte, salvo para P1.</p>""" + table(
            ("Prioridad", "Ejemplo", "Primera respuesta", "Resolución"),
            ("P1 - Crítica", "Un almacén completo parado o envíos bloqueados", "30 minutos", "4 horas"),
            ("P2 - Alta", "Retraso en un envío urgente de un cliente", "2 horas", "1 día laborable"),
            ("P3 - Media", "Error en una factura o en el seguimiento", "8 horas", "5 días laborables"),
            ("P4 - Baja", "Consultas y peticiones de información", "2 días laborables", "10 días laborables"),
        )),
        ("3. Escalado", """<p>Si una incidencia P1 no está resuelta en <b>2 horas</b>, el técnico la escala al
        responsable de Operaciones, y a las <b>4 horas</b> a Dirección. Una incidencia P2 sin resolver se
        escala al responsable de Operaciones al finalizar el día laborable.</p>"""),
        ("4. Cierre y compensaciones", """<p>Una incidencia se cierra cuando el cliente confirma la solución o tras <b>3 días
        laborables</b> sin respuesta del cliente. Si se incumple el tiempo de resolución de una P1, el
        cliente recibe un abono del <b>5 %</b> de la factura mensual del servicio afectado, con un máximo
        del 20 % por mes.</p>"""),
    ]),
    ("catalogo-servicios-tarifas", "Catálogo de servicios y tarifas 2026", "COM-01 · versión 2026.1 · enero 2026", [
        ("1. Servicios", """<p>Vertiente Logística ofrece transporte por carretera, almacenaje y preparación de
        pedidos para empresas en la península. Los precios no incluyen IVA.</p>"""),
        ("2. Tarifas de transporte", table(
            ("Servicio", "Precio", "Plazo de entrega"),
            ("Palé estándar, misma provincia", "45 € por palé", "24 horas"),
            ("Palé estándar, península", "85 € por palé", "24 a 48 horas"),
            ("Paquetería hasta 30 kg", "9,50 € por bulto", "24 a 72 horas"),
            ("Servicio urgente", "+40 % sobre la tarifa", "Mismo día si se recoge antes de las 11:00"),
        )),
        ("3. Almacenaje y preparación", table(
            ("Servicio", "Precio"),
            ("Almacenaje de palé", "6,80 € por palé y mes"),
            ("Almacenaje refrigerado (2 a 8 °C)", "14,50 € por palé y mes"),
            ("Preparación de pedido", "1,20 € por pedido + 0,15 € por línea"),
            ("Entrada o salida de palé en almacén", "3,50 € por palé"),
        )),
        ("4. Descuentos por volumen", """<p>Se aplica un descuento del <b>5 %</b> a partir de <b>100 palés</b> transportados al mes,
        del <b>10 %</b> a partir de <b>500 palés</b> y del <b>15 %</b> a partir de <b>1.000 palés</b>. Los descuentos no son
        acumulables con otras promociones.</p>"""),
        ("5. Condiciones de pago", """<p>Las facturas se emiten mensualmente y se pagan por transferencia a <b>30 días</b>.
        Los nuevos clientes pagan por adelantado los dos primeros meses.</p>"""),
    ]),
]


# Builds the HTML of one document
def to_html(title, meta, sections):
    body = "".join(f"<h2>{html.escape(h)}</h2>{content}" for h, content in sections)
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<title>{html.escape(title)}</title><style>{STYLE}</style></head><body>
<p class="meta">{html.escape(COMPANY)}</p><h1>{html.escape(title)}</h1>
<p class="meta">{html.escape(meta)}</p>{body}
<p class="footer">{html.escape(FOOTER)}</p></body></html>"""


def main():
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise SystemExit("LibreOffice is needed to create the PDFs")
    DOCS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, title, meta, sections in DOCUMENTS:
            source = Path(tmp) / f"{name}.html"
            source.write_text(to_html(title, meta, sections), encoding="utf-8")
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf:writer_web_pdf_Export",
                 "--outdir", str(DOCS), str(source)],
                check=True, capture_output=True, timeout=120,
            )
            print("created", DOCS / f"{name}.pdf")


if __name__ == "__main__":
    main()
