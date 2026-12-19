"""Envío real: SMS con la API de Twilio y email con SMTP.

Sin dependencias externas: solo la biblioteca estándar de Python.
Las credenciales se leen de variables de entorno (archivo .env).
"""

from __future__ import annotations

import base64
import json
import os
import smtplib
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage

from .core import requerido


def enviar_sms_twilio(telefono: str, mensaje: str) -> str:
    """Envía un SMS y devuelve el SID que asigna Twilio."""
    sid_cuenta = requerido("TWILIO_ACCOUNT_SID")
    token = requerido("TWILIO_AUTH_TOKEN")
    datos = {"To": telefono, "Body": mensaje}
    servicio = os.environ.get("TWILIO_MESSAGING_SERVICE_SID", "").strip()
    if servicio:
        datos["MessagingServiceSid"] = servicio
    else:
        datos["From"] = requerido("TWILIO_FROM_NUMBER")

    url = (
        "https://api.twilio.com/2010-04-01/Accounts/"
        f"{urllib.parse.quote(sid_cuenta)}/Messages.json"
    )
    peticion = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(datos).encode("utf-8"),
        method="POST",
    )
    credenciales = base64.b64encode(f"{sid_cuenta}:{token}".encode()).decode()
    peticion.add_header("Authorization", f"Basic {credenciales}")
    try:
        with urllib.request.urlopen(peticion, timeout=20) as respuesta:
            cuerpo = json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"Twilio rechazó el SMS ({error.code}): {detalle}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"No se pudo contactar a Twilio: {error.reason}") from error
    return str(cuerpo.get("sid", ""))


def enviar_email_smtp(email: str, asunto: str, mensaje: str) -> str:
    """Envía un email por SMTP y devuelve el destino confirmado."""
    host = requerido("SMTP_HOST")
    puerto = int(os.environ.get("SMTP_PORT", "587"))
    usuario = os.environ.get("SMTP_USERNAME", "").strip()
    contrasena = os.environ.get("SMTP_PASSWORD", "")
    remitente = requerido("EMAIL_FROM")
    usar_tls = os.environ.get("SMTP_TLS", "true").strip().lower() in {
        "1",
        "si",
        "sí",
        "yes",
        "true",
    }

    correo = EmailMessage()
    correo["From"] = remitente
    correo["To"] = email
    correo["Subject"] = asunto
    correo.set_content(mensaje)

    with smtplib.SMTP(host, puerto, timeout=20) as servidor:
        if usar_tls:
            servidor.starttls()
        if usuario:
            servidor.login(usuario, contrasena)
        servidor.send_message(correo)
    return email
