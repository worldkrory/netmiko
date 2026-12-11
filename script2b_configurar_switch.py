# -*- coding: utf-8 -*-
# Script 2B: configurar el SWITCH de la sucursal (solo Cisco): VLAN y seguridad de capa 2
import plan_densa_niebla as plan

# >>> MODIFICAR (solo estas lineas)
SEDE = "buga"             # "buga" o "bogota"
MODO = "completo"      # "laboratorio": VLAN + seguridad sin tocar F0/1 (PC), F0/24 (router) ni la gestion
                          # "completo": agrega troncal, puertos por VLAN y gestion en la VLAN 99
MARCA = "cisco_ios"       # solo cisco_ios o cisco_ios_telnet
GRUPO = 1
USUARIO = "admin"
CLAVE = "class"
SIMULAR = True            # True = solo genera el archivo .cfg

if not MARCA.startswith("cisco"):
    raise SystemExit("Este script solo genera configuracion para switches Cisco.")

comandos = plan.switch_cisco(SEDE, MODO)
archivo = plan.guardar_archivo(f"switch_{SEDE}_{MODO}.cfg", comandos)
print(f"Se generaron {len(comandos)} comandos. Archivo: {archivo}")

if SIMULAR:
    print("\n--- MODO SIMULACION: no se envio nada al equipo ---")
    print("\n".join(comandos))
    raise SystemExit

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

equipo = {"device_type": MARCA, "host": plan.host_equipo(SEDE, MODO, GRUPO, "switch"),
          "username": USUARIO, "password": CLAVE}
print("\nSe enviara la configuracion a", equipo["host"], f"({SEDE}, modo {MODO})")
if input("Escriba SI para continuar: ").strip().upper() != "SI":
    raise SystemExit("Cancelado por el usuario.")

try:
    conexion = ConnectHandler(**equipo)
    print("Conectado a", conexion.find_prompt())
    salida = conexion.send_config_set(comandos, read_timeout=120)
    print(salida)
    conexion.set_base_prompt()
    errores = plan.errores_en_salida(salida)
    print("\nATENCION: lineas rechazadas:" if errores else "\nSin errores reportados por el equipo.")
    for e in errores:
        print("  ", e)
    print(conexion.send_command("show vlan brief"))
    conexion.save_config()
    print("Configuracion guardada.")
    conexion.disconnect()
except NetmikoTimeoutException:
    print("FALLA: el equipo no responde (revisen IP, cable o SSH).")
except NetmikoAuthenticationException:
    print("FALLA: usuario o clave incorrectos.")
