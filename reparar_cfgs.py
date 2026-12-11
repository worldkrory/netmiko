import re, ipaddress, shutil, pathlib, sys
CARPETA = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
NUBE = [("200.24.16.12 255.255.255.252", "54.91.60.0 255.255.255.252"),
        ("200.24.16.12/30", "54.91.60.0/30"),
        ("200.24.16.13", "54.91.60.1"),
        ("200.24.16.14", "54.91.60.2")]

def reparar(t):
    t = re.sub(r"(?<![\d.])10\.181\.(\d+)", r"10.18.1.\1", t)
    t = re.sub(r"(?<![\d.])10\.180\.(\d+)", r"10.18.0.\1", t)
    t = re.sub(r"(?<![\d.])10\.18\.(\d+)(?![\d.])", r"10.18.0.\1", t)
    for a, b in NUBE:
        t = t.replace(a, b)
    return t

for f in sorted(list(CARPETA.glob("*.cfg")) + list(CARPETA.glob("*.py"))):
    if f.name == pathlib.Path(__file__).name:
        continue
    original = f.read_text(encoding="utf-8")
    nuevo = reparar(original)
    if nuevo != original:
        shutil.copy(f, f.with_suffix(f.suffix + ".bak"))
        f.write_text(nuevo, encoding="utf-8")
    malas = []
    for ip in set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", nuevo)):
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            malas.append(ip)
    fuera = [i for i in set(re.findall(r"\b10\.18\.\d+\.\d+\b", nuevo))
             if ipaddress.ip_address(i) not in ipaddress.ip_network("10.18.0.0/23")]
    print(f"{f.name}: {'corregido' if nuevo != original else 'sin cambios'}; IP invalidas: {malas or 'ninguna'}; fuera de 10.18.0.0/23: {fuera or 'ninguna'}")
