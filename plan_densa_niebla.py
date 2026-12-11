# -*- coding: utf-8 -*-
"""
plan_densa_niebla.py  -  Plan de red de Cafe Especial Densa Niebla (fuente unica).

Todos los scripts importan este archivo: si cambia una IP, se cambia AQUI y los
scripts generan la configuracion nueva. Debe estar en la misma carpeta que ellos.
Genera configuracion para las sucursales BUGA y BOGOTA (Manizales no se automatiza).
"""
import ipaddress as ip

# ----- Servicios de Manizales que usan las sucursales -----
DNS = "10.18.0.100"        # DNS y NTP (VLAN 40, Manizales)
NTP = "10.18.0.100"
SYSLOG = "10.18.0.102"     # monitoreo y syslog
NVR = "10.18.0.82"         # NVR de camaras
TI_RED = "10.18.0.96/29"   # VLAN 40 (TI / Datacenter)
EMPRESA_V4 = "10.18.0.0/24"
EMPRESA_V6 = "2026:CAFE::/59"
V6 = "2026:CAFE:0:"        # prefijo IPv6 base; despues va el id de subred

# ----- Sucursales -----
# vlan: nombre, red, id de subred IPv6 (hex), primera direccion del DHCP (posicion) o None
SEDES = {
    "buga": {
        "hostname": "R-BUGA", "switch": "SW-BUGA", "bloque": "10.18.0.128/26",
        "wan": {"ip": "200.24.16.6", "mascara": "255.255.255.252", "isp": "200.24.16.5",
                "v6": "2026:CAFE:0:1D::1/127", "v6_isp": "2026:CAFE:0:1D::"},
        "vlans": {
            10: {"nombre": "ADMIN",     "red": "10.18.0.168/29", "v6": "8", "dhcp": 3},
            20: {"nombre": "VENTAS",    "red": "10.18.0.160/29", "v6": "9", "dhcp": 4},
            30: {"nombre": "BODEGA",    "red": "10.18.0.144/28", "v6": "A", "dhcp": 4},
            60: {"nombre": "CAMARAS",   "red": "10.18.0.176/29", "v6": "B", "dhcp": None},
            70: {"nombre": "INVITADOS", "red": "10.18.0.128/28", "v6": "C", "dhcp": 2},
            99: {"nombre": "GESTION",   "red": "10.18.0.184/29", "v6": "D", "dhcp": None},
        },
        # puertos del switch por VLAN (modo completo / Packet Tracer) y seguridad por puerto
        "puertos": {20: "f0/1-4", 10: "f0/5-6", 30: "f0/7-9", 60: "f0/10-12", 70: "f0/13-14", 99: "f0/15"},
        "libres": "f0/16-24",
    },
    "bogota": {
        "hostname": "R-BOGOTA", "switch": "SW-BOGOTA", "bloque": "10.18.0.192/26",
        "wan": {"ip": "200.24.16.10", "mascara": "255.255.255.252", "isp": "200.24.16.9",
                "v6": "2026:CAFE:0:1E::1/127", "v6_isp": "2026:CAFE:0:1E::"},
        "vlans": {
            10: {"nombre": "ADMIN",     "red": "10.18.0.224/29", "v6": "10", "dhcp": 3},
            20: {"nombre": "VENTAS",    "red": "10.18.0.208/28", "v6": "11", "dhcp": 4},
            60: {"nombre": "CAMARAS",   "red": "10.18.0.232/29", "v6": "12", "dhcp": None},
            70: {"nombre": "INVITADOS", "red": "10.18.0.192/28", "v6": "13", "dhcp": 2},
            99: {"nombre": "GESTION",   "red": "10.18.0.240/29", "v6": "14", "dhcp": None},
        },
        "puertos": {20: "f0/1-4", 10: "f0/5-6", 60: "f0/7-8", 70: "f0/9-10", 99: "f0/11"},
        "libres": "f0/12-24",
    },
}
SEGURIDAD_PUERTO = (10, 20, 30, 60)   # VLAN cuyos puertos llevan port-security


def vlans(sede):
    """Lista de VLAN de la sede con todos los datos calculados (red, gateway, mascara...)."""
    out = []
    for v, d in sorted(SEDES[sede]["vlans"].items()):
        n = ip.ip_network(d["red"])
        out.append({
            "vlan": v, "nombre": d["nombre"], "red": n, "gw": n.network_address + 1,
            "mascara": str(n.netmask), "wild": str(n.hostmask),
            "v6_gw": f"{V6}{d['v6']}::1/64", "v6_red": f"{V6}{d['v6']}::/64",
            "dhcp": d["dhcp"],
            "pool_ini": (n.network_address + d["dhcp"]) if d["dhcp"] else None,
            "pool_fin": list(n.hosts())[-1],
        })
    return out


def vlan(sede, numero):
    return [x for x in vlans(sede) if x["vlan"] == numero][0]


def ip_gestion_router(sede):
    return str(vlan(sede, 99)["gw"])


def ip_gestion_switch(sede):
    return str(vlan(sede, 99)["red"].network_address + 2)


def host_equipo(sede, modo, grupo, equipo="router"):
    """IP a la que se conecta Netmiko. Laboratorio: 192.168.G.1 (router) o .2 (switch)."""
    if modo == "laboratorio":
        return f"192.168.{grupo}.{1 if equipo == 'router' else 2}"
    return ip_gestion_router(sede) if equipo == "router" else ip_gestion_switch(sede)


# ======================================================================
#  ROUTER CISCO
# ======================================================================
def router_cisco(sede, modo="laboratorio"):
    s = SEDES[sede]; V = {x["vlan"]: x for x in vlans(sede)}
    nombre = sede.upper()
    lan = "GigabitEthernet0/0" if modo == "laboratorio" else "GigabitEthernet0/1"
    wan = s["wan"]; bloque = ip.ip_network(s["bloque"])
    gest = V[99]
    c = ["ip routing", "ipv6 unicast-routing"]

    if modo == "completo":
        c += ["service password-encryption", "no ip http server", "no ip http secure-server",
              f"logging host {SYSLOG}", f"ntp server {NTP}",
              "interface GigabitEthernet0/0", "description WAN hacia el ISP",
              f"ip address {wan['ip']} {wan['mascara']}", f"ipv6 address {wan['v6']}",
              "ip nat outside", "no shutdown",
              "interface GigabitEthernet0/1", "description Troncal hacia SW (router-on-a-stick)", "no shutdown"]

    # subinterfaces por VLAN
    for x in vlans(sede):
        c += [f"interface {lan}.{x['vlan']}", f"description {x['nombre']} - VLAN {x['vlan']}",
              f"encapsulation dot1Q {x['vlan']}", f"ip address {x['gw']} {x['mascara']}",
              f"ipv6 address {x['v6_gw']}"]
        if modo == "completo":
            c.append("ip nat inside")

    # DHCP por VLAN
    for x in vlans(sede):
        if x["dhcp"]:
            ultimo_excluido = x["red"].network_address + x["dhcp"] - 1
            excl = f"ip dhcp excluded-address {x['gw']}"
            if int(ultimo_excluido) > int(x["gw"]):
                excl += f" {ultimo_excluido}"
            c += [excl, f"ip dhcp pool {x['nombre']}-{x['vlan']}",
                  f"network {x['red'].network_address} {x['mascara']}",
                  f"default-router {x['gw']}", f"dns-server {DNS}"]

    # ACL de invitados y camaras (seguras tambien en el laboratorio)
    inv = V[70]
    c += [f"ip access-list extended {nombre}-GUEST-IN",
          "permit udp any eq bootpc any eq bootps",
          f"deny ip {inv['red'].network_address} {inv['wild']} 10.0.0.0 0.255.255.255 log",
          f"deny ip {inv['red'].network_address} {inv['wild']} 172.16.0.0 0.15.255.255 log",
          f"deny ip {inv['red'].network_address} {inv['wild']} 192.168.0.0 0.0.255.255 log",
          "permit udp any any eq 53", "permit tcp any any eq 80", "permit tcp any any eq 443",
          "deny ip any any log",
          f"interface {lan}.70", f"ip access-group {nombre}-GUEST-IN in"]
    cam = V[60]
    c += [f"ip access-list extended {nombre}-CAM-IN",
          f"permit ip {cam['red'].network_address} {cam['wild']} {cam['red'].network_address} {cam['wild']}",
          f"permit ip {cam['red'].network_address} {cam['wild']} host {NVR}",
          "deny ip any any log",
          f"interface {lan}.60", f"ip access-group {nombre}-CAM-IN in"]
    c += [f"ipv6 access-list {nombre}-GUEST-IN6", "permit icmp any any nd-ns", "permit icmp any any nd-na",
          f"deny ipv6 any {EMPRESA_V6} log", "permit ipv6 any any",
          f"interface {lan}.70", f"ipv6 traffic-filter {nombre}-GUEST-IN6 in"]

    if modo == "completo":
        ti = ip.ip_network(TI_RED)
        c += ["ip access-list extended NAT-LIST",
              f"deny ip {EMPRESA_V4.split('/')[0]} 0.0.0.255 {EMPRESA_V4.split('/')[0]} 0.0.0.255",
              f"permit ip {bloque.network_address} {bloque.hostmask} any",
              "ip nat inside source list NAT-LIST interface GigabitEthernet0/0 overload",
              f"ip route 0.0.0.0 0.0.0.0 {wan['isp']}", f"ipv6 route ::/0 {wan['v6_isp']}",
              f"ip access-list extended {nombre}-WAN-IN",
              f"permit ip {ti.network_address} {ti.hostmask} {bloque.network_address} {bloque.hostmask}",
              "permit tcp any any established", "permit icmp any any echo-reply", "permit icmp any any unreachable",
              "deny ip 172.16.0.0 0.15.255.255 any log", "deny ip 192.168.0.0 0.0.255.255 any log",
              "deny ip 127.0.0.0 0.255.255.255 any log", "deny ip any any log",
              "interface GigabitEthernet0/0", f"ip access-group {nombre}-WAN-IN in",
              f"ipv6 access-list {nombre}-WAN-IN6", "permit tcp any any established",
              "permit icmp any any echo-reply", "permit icmp any any packet-too-big",
              "permit icmp any any nd-ns", "permit icmp any any nd-na", "deny ipv6 any any log",
              "interface GigabitEthernet0/0", f"ipv6 traffic-filter {nombre}-WAN-IN6 in",
              "ip access-list standard MGMT-ACL", f"permit {ti.network_address} {ti.hostmask}",
              f"permit {gest['red'].network_address} {gest['wild']}", "deny any log",
              "line vty 0 4", "transport input ssh", "login local", "access-class MGMT-ACL in",
              "exec-timeout 5 0"]
    c.append(f"hostname {s['hostname']}")   # el hostname va al final para no confundir a Netmiko
    return c


# ======================================================================
#  ROUTER HP COMWARE y MIKROTIK (solo VLAN + IP + DHCP; seguridad solo en Cisco)
# ======================================================================
def router_comware(sede, modo="laboratorio"):
    s = SEDES[sede]; lan = "GigabitEthernet 0/0"
    c = ["dhcp enable"]
    for x in vlans(sede):
        c += [f"interface {lan}.{x['vlan']}", f"description {x['nombre']}", f"vlan-type dot1q vid {x['vlan']}",
              f"ip address {x['gw']} {x['mascara']}"]
        if x["dhcp"]:
            c.append("dhcp select server global-pool")
        c.append("quit")
    for x in vlans(sede):
        if x["dhcp"]:
            c += [f"dhcp server forbidden-ip {x['gw']} {x['red'].network_address + x['dhcp'] - 1}",
                  f"dhcp server ip-pool {x['nombre']}-{x['vlan']}",
                  f"network {x['red'].network_address} mask {x['mascara']}",
                  f"gateway-list {x['gw']}", f"dns-list {DNS}", "quit"]
    c.append(f"sysname {s['hostname']}")
    return c


def router_mikrotik(sede, modo="laboratorio"):
    s = SEDES[sede]; c = []
    for x in vlans(sede):
        n = x["red"]; pre = n.prefixlen; v = x["vlan"]
        c += [f"/interface vlan add name=vlan{v} vlan-id={v} interface=ether2 comment=\"{x['nombre']}\"",
              f"/ip address add address={x['gw']}/{pre} interface=vlan{v}"]
        if x["dhcp"]:
            c += [f"/ip pool add name=pool-{x['nombre'].lower()} ranges={x['pool_ini']}-{x['pool_fin']}",
                  f"/ip dhcp-server add name=dhcp-{x['nombre'].lower()} interface=vlan{v} address-pool=pool-{x['nombre'].lower()} disabled=no",
                  f"/ip dhcp-server network add address={n} gateway={x['gw']} dns-server={DNS}"]
    c.append(f"/system identity set name={s['hostname']}")
    return c


def generar_router(sede, modo, marca):
    if marca.startswith("cisco_ios"):
        return router_cisco(sede, modo)
    if marca == "hp_comware":
        return router_comware(sede, modo)
    if marca == "mikrotik_routeros":
        return router_mikrotik(sede, modo)
    raise ValueError("Marca no soportada: " + marca)


# ======================================================================
#  SWITCH CISCO
# ======================================================================
def switch_cisco(sede, modo="laboratorio"):
    s = SEDES[sede]; V = vlans(sede)
    lista = ",".join(str(x["vlan"]) for x in V)
    c = []
    for x in V:
        c += [f"vlan {x['vlan']}", f"name {x['nombre']}"]
    c += ["vlan 998", "name PARKING", "vlan 999", "name NATIVA", "ip dhcp snooping"]
    dhcp_vlans = ",".join(str(x["vlan"]) for x in V if x["dhcp"])
    if modo == "laboratorio":
        # F0/1 = PC, F0/24 = router: no se tocan VLAN ni troncal para no perder la gestion
        c += [f"ip dhcp snooping vlan {dhcp_vlans}",
              "interface f0/24", "ip dhcp snooping trust",
              "interface f0/1", "switchport mode access", "switchport nonegotiate",
              "switchport port-security", "switchport port-security maximum 2",
              "switchport port-security mac-address sticky", "switchport port-security violation restrict",
              "spanning-tree portfast", "spanning-tree bpduguard enable",
              "interface range f0/2-23", "switchport mode access", "switchport access vlan 998", "shutdown"]
    else:
        g = vlan(sede, 99)
        c += [f"ip dhcp snooping vlan {dhcp_vlans}",
              "interface vlan 99", f"ip address {ip_gestion_switch(sede)} {g['mascara']}", "no shutdown",
              f"ip default-gateway {g['gw']}",
              "interface g0/1", "description Troncal hacia el router", "switchport mode trunk",
              "switchport trunk native vlan 999", f"switchport trunk allowed vlan {lista}",
              "ip dhcp snooping trust"]
        for v, rango in s["puertos"].items():
            c += [f"interface range {rango}", f"description VLAN {v}", "switchport mode access",
                  f"switchport access vlan {v}", "switchport nonegotiate"]
            if v in SEGURIDAD_PUERTO:
                c += ["switchport port-security", f"switchport port-security maximum {1 if v == 60 else 2}",
                      "switchport port-security mac-address sticky", "switchport port-security violation restrict"]
            c += ["spanning-tree portfast", "spanning-tree bpduguard enable"]
            if v in (10, 20, 30, 70):
                c.append("ip dhcp snooping limit rate 15")
        c += [f"interface range {s['libres']}", "description SIN USO", "switchport mode access",
              "switchport access vlan 998", "shutdown"]
    c.append(f"hostname {s['switch']}")
    return c


# ======================================================================
#  Utilidades comunes
# ======================================================================
def errores_en_salida(texto):
    """Devuelve las lineas de la salida que parecen errores del equipo."""
    claves = ("% Invalid", "% Incomplete", "% Ambiguous", "Invalid input", "Unrecognized command",
              "Error:", "failure:", "% Unknown", "syntax error")
    return [l.strip() for l in texto.splitlines() if any(k.lower() in l.lower() for k in claves)]


def guardar_archivo(nombre, lineas, carpeta="salida"):
    import os
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    return ruta
