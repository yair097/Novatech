from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from incidents.models import Incident

User = get_user_model()

SEED_USERS = [
    {"username": "employee01", "password": "Escudo-Emp01-Lab!2026", "role": "EMPLOYEE"},
    {"username": "employee02", "password": "Escudo-Emp02-Lab!2026", "role": "EMPLOYEE"},
    {"username": "analyst01", "password": "Escudo-Ana01-Lab!2026", "role": "ANALYST"},
    {"username": "admin01", "password": "Escudo-Adm01-Lab!2026", "role": "ADMIN"},
]

SEED_INCIDENTS = [
    {
        "reporter": "employee01",
        "title": "Correo sospechoso de supuesto proveedor",
        "description": "Recibí un mensaje que solicita actualizar datos bancarios de un proveedor mediante un enlace externo.",
        "status": "IN_PROGRESS",
        "severity": "HIGH",
        "internal_notes": "Remitente bloqueado en la pasarela de correo. Pendiente revisar otros buzones del área.",
    },
    {
        "reporter": "employee01",
        "title": "Portátil corporativo extraviado",
        "description": "El portátil asignado no aparece tras una reunión en la sala de juntas del piso 3.",
        "status": "OPEN",
        "severity": "MEDIUM",
        "internal_notes": "Equipo con cifrado de disco activo según inventario. Se solicitó bloqueo remoto.",
    },
    {
        "reporter": "employee01",
        "title": "Ventanas emergentes en el navegador",
        "description": "Al abrir el navegador aparecen ventanas de publicidad que no se cierran.",
        "status": "RESOLVED",
        "severity": "LOW",
        "internal_notes": "Extensión no autorizada retirada. Análisis antimalware sin hallazgos adicionales.",
    },
    {
        "reporter": "employee01",
        "title": "Impresora del piso 2 sin conexión",
        "description": "La impresora compartida no responde desde esta mañana y muestra un error de red.",
        "status": "CLOSED",
        "severity": "LOW",
        "internal_notes": "",
    },
    {
        "reporter": "employee01",
        "title": "Acceso lento a la carpeta compartida de finanzas",
        "description": "Abrir archivos de la carpeta compartida tarda varios minutos desde el lunes.",
        "status": "OPEN",
        "severity": "LOW",
        "internal_notes": "",
    },
    {
        "reporter": "employee02",
        "title": "Solicitud inusual de transferencia urgente",
        "description": "Una llamada que dice venir de gerencia pide realizar una transferencia urgente fuera del procedimiento habitual.",
        "status": "IN_PROGRESS",
        "severity": "CRITICAL",
        "internal_notes": "Se confirmó con gerencia que no hizo la solicitud. Caso coordinado con el área financiera.",
    },
    {
        "reporter": "employee02",
        "title": "Memoria USB encontrada en recepción",
        "description": "Se encontró una memoria USB sin identificar junto al equipo de recepción.",
        "status": "RESOLVED",
        "severity": "MEDIUM",
        "internal_notes": "Dispositivo entregado a soporte sin conectarlo. Analizado en equipo aislado.",
    },
    {
        "reporter": "employee02",
        "title": "Cuenta bloqueada tras varios intentos",
        "description": "Mi cuenta quedó bloqueada aunque no intenté iniciar sesión durante el fin de semana.",
        "status": "OPEN",
        "severity": "HIGH",
        "internal_notes": "Intentos registrados desde un equipo interno. Pendiente identificar el origen.",
    },
    {
        "reporter": "employee02",
        "title": "Antivirus desactualizado",
        "description": "El antivirus del equipo indica que las firmas no se actualizan desde hace dos semanas.",
        "status": "CLOSED",
        "severity": "MEDIUM",
        "internal_notes": "",
    },
    {
        "reporter": "employee02",
        "title": "Pantalla de inicio con mensaje desconocido",
        "description": "Al iniciar el equipo aparece un mensaje en otro idioma antes de la pantalla de acceso.",
        "status": "OPEN",
        "severity": "LOW",
        "internal_notes": "",
    },
]


class Command(BaseCommand):
    help = "Load the laboratory accounts and incidents."

    @transaction.atomic
    def handle(self, *args, **options):
        users = {}
        users_created = 0
        for data in SEED_USERS:
            user = User.objects.filter(username=data["username"]).first()
            if user is None:
                user = User.objects.create_user(
                    username=data["username"],
                    password=data["password"],
                    role=data["role"],
                )
                users_created += 1
            users[data["username"]] = user

        incidents_created = 0
        for data in SEED_INCIDENTS:
            reporter = users[data["reporter"]]
            if Incident.objects.filter(reporter=reporter, title=data["title"]).exists():
                continue
            Incident.objects.create(
                reporter=reporter,
                title=data["title"],
                description=data["description"],
                status=data["status"],
                severity=data["severity"],
                internal_notes=data["internal_notes"],
            )
            incidents_created += 1

        self.stdout.write(
            f"Users created: {users_created}, existing: {len(SEED_USERS) - users_created}. "
            f"Incidents created: {incidents_created}, "
            f"existing: {len(SEED_INCIDENTS) - incidents_created}."
        )
