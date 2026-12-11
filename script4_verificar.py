# -*- coding: utf-8 -*-
# Script 4: verificar que el router tiene lo que dice el plan (PASA / FALLA por cada punto)
import ipaddress as ip
import re
from netmiko import ConnectHandler
import plan_densa_niebla as plan

# >>> MODIFICAR (solo estas lineas)
SEDE = "buga"
MODO = "laboratorio"      # "laboratorio" o "completo"
MARCA = "cisco_ios"       # cisco_ios, cisco_ios_telnet, hp_comware o mikrotik_routeros
GRUPO = 1
USUARIO = "admin"
CLAVE = "class"

COMANDO_IP = {"cisco_ios": "show ip interface brief", "cisco_ios_telnet": "show ip interface brief",
              "hp_comware": "display ip interface brief", "mikrotik_routeros": "/ip address print"}

equipo = {"device_type": MARCA, "host": plan.host_equipo(SEDE, MODO, GRUPO, "router"),
          "username": USUARIO, "password": CLAVE}
conexion = ConnectHandler(**equipo)
print("Conectado a", conexion.find_prompt(), "\n")

salida_ip = conexion.send_command(COMANDO_IP[MARCA])
es_cisco = MARCA.startswith("cisco")
if es_cisco:
    salida_v6 = conexion.send_command("show ipv6 interface brief")
    salida_dhcp = conexion.send_command("show ip dhcp pool")
    salida_acl = conexion.send_command("show access-lists")
    salida_nat = conexion.send_command("show running-config | include ip nat")

resultados = []   # (descripcion, True/False)

def comprobar(descripcion, condicion):
    resultados.append((descripcion, bool(condicion)))

# direcciones IPv6 que aparecen en la salida (se comparan como direcciones, no como texto)
v6_encontradas = set()
if es_cisco:
    for t in re.findall(r"[0-9A-Fa-f:]{4,}", salida_v6):
        try:
            v6_encontradas.add(ip.ip_address(t))
        except ValueError:
            pass

for x in plan.vlans(SEDE):
    comprobar(f"VLAN {x['vlan']} {x['nombre']}: IPv4 {x['gw']}/{x['red'].prefixlen}", str(x["gw"]) in salida_ip)
    if es_cisco:
        v6 = ip.ip_interface(x["v6_gw"]).ip
        comprobar(f"VLAN {x['vlan']} {x['nombre']}: IPv6 {v6}", v6 in v6_encontradas)
        if x["dhcp"]:
            comprobar(f"VLAN {x['vlan']}: pool DHCP {x['nombre']}-{x['vlan']}", f"{x['nombre']}-{x['vlan']}" in salida_dhcp)

if es_cisco:
    nombre = SEDE.upper()
    comprobar(f"ACL {nombre}-GUEST-IN (invitados)", f"{nombre}-GUEST-IN" in salida_acl)
    comprobar(f"ACL {nombre}-CAM-IN (camaras)", f"{nombre}-CAM-IN" in salida_acl)
    if MODO == "completo":
        comprobar(f"ACL {nombre}-WAN-IN (entrada WAN)", f"{nombre}-WAN-IN" in salida_acl)
        comprobar("NAT con sobrecarga (overload)", "overload" in salida_nat)
        comprobar("WAN configurada", plan.SEDES[SEDE]["wan"]["ip"] in salida_ip)

print(f"{'PUNTO VERIFICADO':<58}RESULTADO")
print("-" * 70)
for d, ok in resultados:
    print(f"{d:<58}{'PASA' if ok else 'FALLA'}")
pasan = sum(1 for _, ok in resultados if ok)
print("-" * 70)
print(f"{pasan} de {len(resultados)} puntos correctos")
conexion.disconnect()
