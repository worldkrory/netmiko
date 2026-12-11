# Script 2: enviar comandos de configuración al router

from netmiko import ConnectHandler

equipo = {
    # >>> MODIFICAR: cisco_ios, hp_comware o mikrotik_routeros
    "device_type": "cisco_ios",
    "host": "192.168.1.1",       # >>> MODIFICAR: IP del router de su grupo
    "username": "admin",
    "password": "class",
}

# Comandos de configuración de cada marca. Se envían en orden, como si
# los escribieran uno por uno en la consola.
# >>> MODIFICAR: en 10.1.1.1 cambien el segundo número por su grupo
configuracion = {
    "cisco_ios": [
        "interface loopback 0",
        "description Creada con Netmiko",
        "ip address 10.1.1.1 255.255.255.255",
        "interface g0/0",
        "description Enlace a SW1 - configurado con Netmiko",
    ],
    "hp_comware": [
        "interface LoopBack 0",
        "description Creada con Netmiko",
        "ip address 10.1.1.1 32",
        "quit",
        "interface GigabitEthernet 0/0",
        "description Enlace a SW1 - configurado con Netmiko",
    ],
    "mikrotik_routeros": [
        '/interface bridge add name=loopback0 comment="Creada con Netmiko"',
        "/ip address add address=10.1.1.1/32 interface=loopback0",
        '/interface ethernet set ether2 comment="Enlace a SW1 - Netmiko"',
    ],
}

# Comando para verificar el resultado en cada marca
verificacion = {
    "cisco_ios": "show ip interface brief",
    "hp_comware": "display ip interface brief",
    "mikrotik_routeros": "/ip address print",
}

tipo = equipo["device_type"]
conexion = ConnectHandler(**equipo)
print("Conectado a", conexion.find_prompt())

# send_config_set() entra al modo de configuración, envía la lista y sale
print(conexion.send_config_set(configuracion[tipo]))

print("Verificación:")
print(conexion.send_command(verificacion[tipo]))

# Guardar la configuración (MikroTik guarda solo)
if tipo != "mikrotik_routeros":
    conexion.save_config()
    print("Configuración guardada.")

conexion.disconnect()
