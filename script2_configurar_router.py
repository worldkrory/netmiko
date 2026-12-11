# -*- coding: utf-8 -*-
# Script 2: configurar el ROUTER de la sucursal con el plan de Densa Niebla
import plan_densa_niebla as plan

# >>> MODIFICAR (solo estas lineas)
SEDE = "buga"             # "buga" (sucursal automatizada) o "bogota"
MODO = "laboratorio"      # "laboratorio": solo VLAN, IP y DHCP en el router de la guia (no corta el SSH)
                          # "completo": agrega WAN, NAT, rutas, ACL y blindaje (equipo con 2 interfaces)
MARCA = "cisco_ios"       # cisco_ios, cisco_ios_telnet, hp_comware o mikrotik_routeros
GRUPO = 1                 # numero de su grupo (solo modo laboratorio)
USUARIO = "admin"
CLAVE = "class"
SIMULAR = True            # True = solo genera el archivo .cfg y NO se conecta. Cambien a False en el laboratorio

# 1) Generar la configuracion a partir del plan
comandos = plan.generar_router(SEDE, MODO, MARCA)
archivo = plan.guardar_archivo(f"router_{SEDE}_{MODO}_{MARCA}.cfg", comandos)
print(f"Se generaron {len(comandos)} comandos. Archivo: {archivo}")

if SIMULAR:
    print("\n--- MODO SIMULACION: no se envio nada al equipo ---")
    print("\n".join(comandos))
    raise SystemExit

# 2) Conectar y enviar
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

equipo = {"device_type": MARCA, "host": plan.host_equipo(SEDE, MODO, GRUPO, "router"),
          "username": USUARIO, "password": CLAVE}
print("\nSe enviara la configuracion a", equipo["host"], f"({SEDE}, modo {MODO})")
if input("Escriba SI para continuar: ").strip().upper() != "SI":
    raise SystemExit("Cancelado por el usuario.")

try:
    conexion = ConnectHandler(**equipo)
    print("Conectado a", conexion.find_prompt())
    salida = conexion.send_config_set(comandos, read_timeout=120)
    print(salida)
    if MARCA.startswith("cisco"):
        conexion.set_base_prompt()          # el hostname cambio: se actualiza el prompt
    errores = plan.errores_en_salida(salida)
    if errores:
        print("\nATENCION: el equipo rechazo estas lineas (revisen version o modelo):")
        for e in errores:
            print("  ", e)
    else:
        print("\nSin errores reportados por el equipo.")
    if MARCA != "mikrotik_routeros":
        conexion.save_config()
        print("Configuracion guardada.")
    conexion.disconnect()
except NetmikoTimeoutException:
    print("FALLA: el equipo no responde (revisen IP, cable, SSH o SIMULAR/MODO).")
except NetmikoAuthenticationException:
    print("FALLA: usuario o clave incorrectos.")
