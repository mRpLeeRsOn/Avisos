"""Núcleo: clientes con consentimiento, plantillas y configuración."""

from __future__ import annotations

import csv
import os
import re
from dataclasses import dataclass
from pathlib import Path
from string import Formatter

VERDADERO = {"1", "si", "sí", "yes", "true", "y"}
TELEFONO_RE = re.compile(r"^\+[1-9]\d{7,14}$")


@dataclass(frozen=True)
class Cliente:
    nombre: str
    telefono: str = ""
    email: str = ""
    consentimiento_sms: bool = False
    consentimiento_email: bool = False
    baja: bool = False

    def puede_recibir(self, canal: str) -> bool:
        if self.baja:
            return False
        if canal == "sms":
            return self.consentimiento_sms and bool(self.telefono)
        if canal == "email":
            return self.consentimiento_email and bool(self.email)
        raise ValueError(f"Canal no válido: {canal}")


def _es_verdadero(valor: str | None) -> bool:
    return (valor or "").strip().lower() in VERDADERO


def normalizar_telefono(valor: str) -> str:
    """Devuelve el teléfono en formato E.164. Un número mexicano de
    10 dígitos se convierte a +52...; cualquier otro debe venir ya
    con código de país."""
    limpio = re.sub(r"[\s\-()]", "", (valor or "").strip())
    if not limpio:
        return ""
    if re.fullmatch(r"\d{10}", limpio):
        limpio = "+52" + limpio
    elif re.fullmatch(r"52\d{10}", limpio):
        limpio = "+" + limpio
    if not TELEFONO_RE.fullmatch(limpio):
        raise ValueError(f"Teléfono no válido (usa formato +52...): {valor!r}")
    return limpio


def cargar_clientes(ruta: str | Path) -> list[Cliente]:
    ruta = Path(ruta)
    with ruta.open(newline="", encoding="utf-8-sig") as archivo:
        filas = list(csv.DictReader(archivo))
    clientes: list[Cliente] = []
    for numero, fila in enumerate(filas, start=2):
        nombre = (fila.get("nombre") or "").strip()
        if not nombre:
            continue
        try:
            telefono = normalizar_telefono(fila.get("telefono") or "")
        except ValueError as error:
            raise ValueError(f"{ruta}, línea {numero}: {error}") from error
        clientes.append(
            Cliente(
                nombre=nombre,
                telefono=telefono,
                email=(fila.get("email") or "").strip(),
                consentimiento_sms=_es_verdadero(fila.get("consentimiento_sms")),
                consentimiento_email=_es_verdadero(fila.get("consentimiento_email")),
                baja=_es_verdadero(fila.get("baja")),
            )
        )
    return clientes


def renderizar(plantilla: str, cliente: Cliente) -> str:
    """Sustituye {nombre}, {telefono} y {email}. Un marcador desconocido
    es un error, para no enviar mensajes a medias."""
    valores = {
        "nombre": cliente.nombre,
        "telefono": cliente.telefono,
        "email": cliente.email,
    }
    marcadores = {
        nombre
        for _, nombre, _, _ in Formatter().parse(plantilla)
        if nombre is not None
    }
    desconocidos = marcadores - valores.keys()
    if desconocidos:
        raise ValueError(
            "Marcadores no válidos en el mensaje: "
            + ", ".join(sorted(desconocidos))
            + ". Usa {nombre}, {telefono} o {email}."
        )
    return plantilla.format(**valores)


def cargar_env(ruta: str | Path = ".env") -> dict[str, str]:
    """Lee un archivo .env sencillo sin sobrescribir variables ya
    presentes en el entorno."""
    ruta = Path(ruta)
    valores: dict[str, str] = {}
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            valores[clave.strip()] = valor.strip().strip('"').strip("'")
    for clave, valor in valores.items():
        os.environ.setdefault(clave, valor)
    return valores


def requerido(nombre: str) -> str:
    valor = os.environ.get(nombre, "").strip()
    if not valor:
        raise ValueError(
            f"Falta la variable {nombre}. Cópiala de .env.example a .env "
            "y complétala; nunca subas tu .env a GitHub."
        )
    return valor


def enmascarar(destino: str) -> str:
    if "@" in destino:
        usuario, dominio = destino.split("@", 1)
        return f"{usuario[:2]}***@{dominio}"
    if len(destino) > 6:
        return destino[:4] + "***" + destino[-2:]
    return "***"
