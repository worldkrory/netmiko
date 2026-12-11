# Script 1: conectarse a un equipo y ejecutar un comando de consulta

from netmiko import ConnectHandler   # función de Netmiko que abre la conexión SSH

# Datos del equipo. Cada dato tiene un nombre (izquierda) y un valor (derecha)
equipo = {
    # >>> MODIFICAR: cisco_ios, cisco_ios_telnet, hp_comware, hp_procurve o mikrotik_routeros
    "device_type": "cisco_ios",
    "host": "192.168.1.1",       # >>> MODIFICAR: IP del router (.1) o del switch (.2)
    "username": "admin",
    "password": "class",
}

# Comando de consulta de cada marca. El script elige solo el que corresponde
comandos = {
    "cisco_ios": "show ip interface brief",
    "cisco_ios_telnet": "show ip interface brief",
    "hp_comware": "display ip interface brief",
    "hp_procurve": "show ip",
    "mikrotik_routeros": "/ip address print",
}
comando = comandos[equipo["device_type"]]

print("Conectando a", equipo["host"], "...")
conexion = ConnectHandler(**equipo)              # abre la sesión SSH
print("Conectado. Prompt:", conexion.find_prompt())

salida = conexion.send_command(comando)          # envía el comando y espera la respuesta
print(salida)

conexion.disconnect()                            # cierra la sesión
print("Sesión cerrada.")
