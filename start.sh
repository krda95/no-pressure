#!/bin/sh
set -eu
cd "$(dirname "$0")"

if [ ! -f .env ]; then
    cp .env.example .env
    printf '%s\n' 'Utworzono .env. Wpisz OPENAI_API_KEY i ponownie uruchom ./start.sh.'
    exit 1
fi

# Detect on the host: a Docker container sees its own virtual network.
if [ -z "${LAN_IP:-}" ]; then
    case "$(uname -s)" in
        Darwin)
            interface=$(/sbin/route -n get default 2>/dev/null | awk '/interface:/ {print $2; exit}')
            LAN_IP=$(/usr/sbin/ipconfig getifaddr "${interface:-en0}" 2>/dev/null || true)
            if [ -z "$LAN_IP" ]; then
                LAN_IP=$(/usr/sbin/ipconfig getifaddr en0 2>/dev/null || /usr/sbin/ipconfig getifaddr en1 2>/dev/null || true)
            fi
            ;;
        Linux)
            LAN_IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i=="src") {print $(i+1); exit}}')
            ;;
    esac
fi

if [ -z "${LAN_IP:-}" ]; then
    printf '%s\n' 'Nie wykryto adresu IP sieci lokalnej. Uruchom: LAN_IP=192.168.1.10 ./start.sh (wpisz IP komputera).' >&2
    exit 1
fi
export LAN_IP
printf 'Adres IP do zaproszeń: %s\n' "$LAN_IP"
exec docker compose up --build "$@"
