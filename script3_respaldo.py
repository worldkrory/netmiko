# -*- coding: utf-8 -*-
# Script 3: respaldar la configuracion del router y el switch de la sucursal
import os
from datetime import datetime
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException
import plan_densa_niebla as plan

# >>> MODIFICAR (solo estas lineas)
SEDE = "buga"
MODO = "laboratorio"      # "laboratorio" o "completo"
GRUPO = 1
USUARIO = "admin"
CLAVE = "class"
MARCA_ROUTER = "cisco_ios"    # cisco_ios, cisco_ios_telnet, hp_comware o mikrotik_routeros
MARCA_SWITCH = "cisco_ios"    # cisco_ios, cisco_ios_telnet, hp_comware, hp_procurve o mikrotik_routeros

equipos = [
    {"device_type": MARCA_ROUTER, "host": plan.host_equipo(SEDE, MODO, GRUPO, "router"),
     "username": USUARIO, "password": CLAVE},
    {"device_type": MARCA_SWITCH, "host": plan.host_equipo(SEDE, MODO, GRUPO, "switch"),
     "username": USUARIO, "password": CLAVE},
]

comando_respaldo = {
    "cisco_ios": "show running-config",
    "cisco_ios_telnet": "show running-config",
    "hp_comware": "display current-configuration",
    "hp_procurve": "show running-config",
    "mikrotik_routeros": "/export",
}

fecha = datetime.now().strftime("%Y-%m-%d_%H-%M")
os.makedirs("respaldos", exist_ok=True)

for equipo in equipos:
    print("Respaldando", equipo["host"], "...")
    try:
        conexion = ConnectHandler(**equipo)
        comando = comando_respaldo[equipo["device_type"]]
        configuracion = conexion.send_command(comando, read_timeout=60)
        conexion.disconnect()
        nombre = os.path.join("respaldos", f"respaldo_{SEDE}_{equipo['host']}_{fecha}.txt")
        with open(nombre, "w", encoding="utf-8") as archivo:
            archivo.write(configuracion)
        print("  OK, guardado en", nombre)
    except NetmikoTimeoutException:
        print("  FALLA: el equipo no responde (revisen IP, cables o SSH)")
    except NetmikoAuthenticationException:
        print("  FALLA: usuario o clave incorrectos")
