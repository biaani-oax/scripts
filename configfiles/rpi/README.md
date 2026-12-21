# Raspberry Pi 3B con DietPi

Configuración de primer arranque para una Pi 3B sin pantalla (headless): DietPi, OpenSSH, Tailscale como subnet router y Wake on LAN.

| Archivo | Qué es |
|---|---|
| `dietpi.txt` | Configuración automática del primer arranque (`AUTO_SETUP_AUTOMATED=1`) |
| `dietpi-wifi.txt` | Plantilla de WiFi: slot `[0]` casa, slot `[1]` academia |

## Uso

1. Graba la imagen de DietPi en la microSD (balenaEtcher o Raspberry Pi Imager).
2. Copia estos dos archivos a la partición de arranque (`/boot`) de la SD, reemplazando los que trae.
3. **En la copia de la SD** (no aquí, este repo es público) rellena:

| Archivo | Variable | Qué poner |
|---|---|---|
| `dietpi.txt` | `AUTO_SETUP_GLOBAL_PASSWORD` | Tu contraseña en lugar de `CAMBIAR_ANTES_DE_GRABAR` (sin acentos ni `$"\|\`) |
| `dietpi.txt` | `AUTO_SETUP_SSH_PUBKEY` | Quita el `#` y pega tu llave pública (`~/.ssh/id_ed25519.pub`). Opcional |
| `dietpi.txt` | `AUTO_SETUP_NET_WIFI_ENABLED` | Casa: `1`. Academia (WoL por cable): `0`, con `ETHERNET=1` |
| `dietpi-wifi.txt` | `aWIFI_SSID[n]`, `aWIFI_KEY[n]` | Nombre y clave de cada red |

4. Mete la SD en la Pi y enciéndela. El primer arranque tarda varios minutos (actualiza e instala Tailscale, git, wakeonlan y etherwake).

## Después del primer arranque

- Entra con `ssh root@biaani-rpi` (o por la IP que le dio el router).
- Reserva la IP de la Pi en el router por su MAC. Un subnet router no debería cambiar de IP.
- Si ya entras con tu llave, cambia `SOFTWARE_DISABLE_SSH_PASSWORD_LOGINS=1` con `dietpi-config` o en `/boot/dietpi.txt`.

## Ojo

- Con `ETHERNET=1` y `WIFI=1` gana el WiFi y **el Ethernet se apaga**. Wake on LAN necesita cable.
- DietPi borra la contraseña de `/boot/dietpi.txt` tras el primer arranque, pero la clave del WiFi se queda en la SD.
