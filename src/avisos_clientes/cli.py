"""Interfaz de línea de comandos.

Por defecto todo es simulación (dry-run): no se envía nada hasta pasar
--confirmar-envio-real. Solo reciben mensajes los clientes con
consentimiento registrado para ese canal y sin baja.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .core import Cliente, cargar_clientes, cargar_env, enmascarar, renderizar
from .senders import enviar_email_smtp, enviar_sms_twilio

CANALES = ("sms", "email", "ambos")


def _canales(canal: str) -> list[str]:
    return ["sms", "email"] if canal == "ambos" else [canal]


def _destino(cliente: Cliente, canal: str) -> str:
    return cliente.telefono if canal == "sms" else cliente.email


def _registrar(ruta: Path, registro: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")


def comando_validar(args: argparse.Namespace) -> int:
    clientes = cargar_clientes(args.clientes)
    print(f"Clientes en el archivo: {len(clientes)}")
    for canal in _canales(args.canal):
        aptos = [c for c in clientes if c.puede_recibir(canal)]
        print(f"  {canal}: {len(aptos)} con consentimiento y sin baja")
    print("Validación correcta. No se envió nada.")
    return 0


def comando_enviar(args: argparse.Namespace) -> int:
    if args.repetir < 1 or args.repetir > 100:
        raise ValueError("--repetir debe estar entre 1 y 100.")
    if args.repetir > 1 and args.cada_minutos < 1:
        raise ValueError("Con --repetir mayor que 1, --cada-minutos debe ser al menos 1.")
    if args.maximo < 1:
        raise ValueError("--maximo debe ser al menos 1.")

    plantilla = (
        Path(args.mensaje).read_text(encoding="utf-8").strip()
        if args.mensaje
        else args.texto
    )
    if not plantilla:
        raise ValueError("Escribe el mensaje con --texto o --mensaje archivo.txt.")

    cargar_env(args.env)
    clientes = cargar_clientes(args.clientes)
    canales = _canales(args.canal)
    envios: list[tuple[Cliente, str]] = []
    for cliente in clientes:
        for canal in canales:
            if cliente.puede_recibir(canal):
                envios.append((cliente, canal))
    envios = envios[: args.maximo]
    if not envios:
        print("Ningún cliente tiene consentimiento para ese canal. No se envió nada.")
        return 0

    real = args.confirmar_envio_real
    modo = "ENVÍO REAL" if real else "SIMULACIÓN (no se envía nada)"
    print(f"{modo}: {len(envios)} mensaje(s) por ciclo, {args.repetir} ciclo(s).")

    registro_ruta = Path(args.registro)
    for ciclo in range(1, args.repetir + 1):
        if ciclo > 1:
            print(f"Esperando {args.cada_minutos} minuto(s) para el ciclo {ciclo}...")
            time.sleep(args.cada_minutos * 60)
        for cliente, canal in envios:
            destino = _destino(cliente, canal)
            texto = renderizar(plantilla, cliente)
            if canal == "sms" and "BAJA" not in texto.upper():
                texto += "\nResponde BAJA para no recibir más avisos."
            if not real:
                print(f"  [simulado] {canal} a {cliente.nombre} ({enmascarar(destino)}): {texto[:80]}")
                continue
            try:
                if canal == "sms":
                    referencia = enviar_sms_twilio(destino, texto)
                else:
                    referencia = enviar_email_smtp(
                        destino, renderizar(args.asunto, cliente), texto
                    )
                estado, detalle = "enviado", referencia
            except Exception as error:  # se registra y se sigue con el resto
                estado, detalle = "error", str(error)
            print(f"  {canal} a {cliente.nombre} ({enmascarar(destino)}): {estado}")
            _registrar(
                registro_ruta,
                {
                    "fecha_utc": datetime.now(timezone.utc).isoformat(),
                    "ciclo": ciclo,
                    "canal": canal,
                    "cliente": cliente.nombre,
                    "destino": destino,
                    "estado": estado,
                    "detalle": detalle,
                },
            )
            if args.espera_segundos > 0:
                time.sleep(args.espera_segundos)
    if not real:
        print("Para enviar de verdad repite el comando agregando --confirmar-envio-real")
    return 0


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="avisos-clientes",
        description="Avisos por SMS y email a clientes que dieron su permiso.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    validar = sub.add_parser("validar", help="Revisa el CSV sin enviar nada")
    validar.add_argument("--clientes", default="examples/clientes.csv")
    validar.add_argument("--canal", choices=CANALES, default="ambos")
    validar.set_defaults(funcion=comando_validar)

    enviar = sub.add_parser("enviar", help="Envía (o simula) los avisos")
    enviar.add_argument("--clientes", default="examples/clientes.csv")
    enviar.add_argument("--canal", choices=CANALES, default="sms")
    grupo = enviar.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--texto", help="Mensaje; admite {nombre}")
    grupo.add_argument("--mensaje", help="Archivo .txt con el mensaje")
    enviar.add_argument("--asunto", default="Aviso para {nombre}")
    enviar.add_argument("--repetir", type=int, default=1, help="Ciclos de envío (1 a 100)")
    enviar.add_argument("--cada-minutos", type=float, default=60)
    enviar.add_argument("--maximo", type=int, default=50, help="Máximo de mensajes por ciclo")
    enviar.add_argument("--espera-segundos", type=float, default=2)
    enviar.add_argument("--env", default=".env")
    enviar.add_argument("--registro", default="logs/envios.jsonl")
    enviar.add_argument(
        "--confirmar-envio-real",
        action="store_true",
        help="Sin esta bandera solo se simula el envío",
    )
    enviar.set_defaults(funcion=comando_enviar)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = crear_parser().parse_args(argv)
    try:
        return args.funcion(args)
    except (ValueError, FileNotFoundError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
