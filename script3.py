# Script 3: respaldar la configuración de varios equipos

from datetime import datetime
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

# Inventario: lista con los datos de cada equipo
# >>> MODIFICAR device_type: cisco_ios, cisco_ios_telnet, hp_comware, hp_procurve o mikrotik_routeros
equipos = [
    {   # Router
        "device_type": "cisco_ios",   # >>> MODIFICAR
        "host": "192.168.1.1",        # >>> MODIFICAR: IP del router
        "username": "admin",
        "password": "class",
    },
    {   # Switch
        "device_type": "cisco_ios",   # >>> MODIFICAR
        "host": "192.168.1.2",        # >>> MODIFICAR: IP del switch
        "username": "admin",
        "password": "class",
    },
]

# Comando que muestra la configuración completa en cada marca
comando_respaldo = {
    "cisco_ios": "show running-config",
    "cisco_ios_telnet": "show running-config",
    "hp_comware": "display current-configuration",
    "hp_procurve": "show running-config",
    "mikrotik_routeros": "/export",
}

fecha = datetime.now().strftime("%Y-%m-%d_%H-%M")   # fecha y hora para el nombre del archivo

# El ciclo "for" repite el bloque de abajo una vez por cada equipo
for equipo in equipos:
    print("Respaldando", equipo["host"], "...")

    # "try" intenta el respaldo; si algo falla, salta al "except" correspondiente
    try:
        conexion = ConnectHandler(**equipo)
        comando = comando_respaldo[equipo["device_type"]]
        configuracion = conexion.send_command(comando, read_timeout=60)   # hasta 60 s de espera
        conexion.disconnect()

        nombre_archivo = "respaldo_" + equipo["host"] + "_" + fecha + ".txt"
        with open(nombre_archivo, "w", encoding="utf-8") as archivo:
            archivo.write(configuracion)
        print("  OK, guardado en", nombre_archivo)

    except NetmikoTimeoutException:
        print("  FALLA: el equipo no responde (revisen IP, cables o SSH)")
    except NetmikoAuthenticationException:
        print("  FALLA: usuario o contraseña incorrectos")
