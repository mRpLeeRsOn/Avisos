# avisos-clientes

Herramienta en Python para enviar avisos por **SMS y email a clientes que
te dieron su permiso**, una vez o de forma repetida cada cierto tiempo.
Pensada para Linux Mint, sin dependencias externas: solo Python 3.10+.

> Python por sí solo no puede mandar SMS: necesitas un proveedor. Este
> proyecto usa la API de [Twilio](https://www.twilio.com) para SMS (cada
> mensaje cuesta unos centavos) y SMTP para email.

## Seguridad y permiso

- Solo reciben mensajes los clientes con `consentimiento_sms` o
  `consentimiento_email` en `si` en tu CSV, y nunca los marcados con
  `baja=si`.
- Todo envío empieza como **simulación**: no se manda nada hasta que
  agregas `--confirmar-envio-real`.
- Cada SMS lleva al final "Responde BAJA para no recibir más avisos".
  Si un cliente responde BAJA, marca su fila con `baja=si`.
- Tus credenciales van en un archivo `.env` que **nunca** se sube a
  GitHub (ya está en `.gitignore`). Tu lista real de clientes tampoco:
  guarda tu CSV como `clientes.csv` en la raíz, también ignorado.

## Instalación en Linux Mint

```bash
git clone https://github.com/mRpLeeRsOn/Avisos.git
cd Avisos
chmod +x install.sh
./install.sh
source .venv/bin/activate
```

## Configuración

```bash
cp .env.example .env
```

Edita `.env` con tus datos:

- **Twilio**: crea una cuenta, compra o verifica un número emisor y copia
  tu Account SID, Auth Token y el número `TWILIO_FROM_NUMBER`
  (o un `TWILIO_MESSAGING_SERVICE_SID`). Ojo: para enviar SMS a México
  desde un número de otro país, Twilio puede pedir registro adicional.
- **Email**: datos SMTP de tu proveedor. Con Gmail usa una
  *contraseña de aplicación*, no tu contraseña normal.

## Tus clientes

Copia `examples/clientes.csv` como `clientes.csv` y complétalo:

```csv
nombre,telefono,email,consentimiento_sms,consentimiento_email,baja
Ana López,5512345678,ana@ejemplo.com,si,si,no
```

El teléfono puede ir a 10 dígitos (se asume México, +52) o ya en
formato internacional `+52...`.

## Uso

Validar tu lista sin enviar nada:

```bash
avisos-clientes validar --clientes clientes.csv
```

Simular un envío por SMS (no manda nada, solo muestra qué saldría):

```bash
avisos-clientes enviar --clientes clientes.csv --canal sms \
  --texto "Hola {nombre}, te recordamos tu cita de mañana."
```

Enviar de verdad, agregando la confirmación:

```bash
avisos-clientes enviar --clientes clientes.csv --canal sms \
  --texto "Hola {nombre}, te recordamos tu cita de mañana." \
  --confirmar-envio-real
```

Email, con asunto personalizado:

```bash
avisos-clientes enviar --clientes clientes.csv --canal email \
  --asunto "Recordatorio para {nombre}" \
  --mensaje examples/mensaje.txt --confirmar-envio-real
```

Repetir el aviso, por ejemplo 3 veces cada 24 horas:

```bash
avisos-clientes enviar --clientes clientes.csv --canal ambos \
  --mensaje examples/mensaje.txt \
  --repetir 3 --cada-minutos 1440 --confirmar-envio-real
```

Opciones útiles: `--maximo 50` limita cuántos mensajes salen por ciclo y
`--espera-segundos 2` espacia los envíos para no saturar al proveedor.
Cada envío real queda registrado en `logs/envios.jsonl`.

Para avisos en un horario fijo (por ejemplo, cada lunes a las 9 am) es
mejor programar el comando con `cron` en vez de dejar el proceso
esperando:

```cron
0 9 * * 1 cd /ruta/avisos-clientes && .venv/bin/avisos-clientes enviar --clientes clientes.csv --canal sms --mensaje examples/mensaje.txt --confirmar-envio-real
```

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

## Licencia

MIT. Úsala solo con clientes que te dieron su permiso; enviar mensajes
no solicitados puede violar la ley y hacer que el proveedor te cierre
la cuenta.
