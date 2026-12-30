#!/bin/sh
# Called by "No Pressure.app": start | stop | open. Progress goes to $SUPPORT/state.
set -u
cd "$(dirname "$0")/.."
# Apps started from the Finder get a minimal PATH without Docker.
export PATH="/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin:/usr/bin:/bin:/usr/sbin:/sbin"
SUPPORT=${NP_SUPPORT:-"$HOME/Library/Application Support/No Pressure"}
LOG="$SUPPORT/start.log"
mkdir -p "$SUPPORT"

port=${PORT:-$(sed -n 's/^PORT=//p' .env 2>/dev/null | tail -1 | tr -d "\"' \r")}
url="http://localhost:${port:-8080}"

state() { printf '%s\n' "$1" >"$SUPPORT/state.tmp" && mv "$SUPPORT/state.tmp" "$SUPPORT/state"; }
fail() { state "error:$1"; rm -f "$SUPPORT/pid"; exit 1; }

start() {
    echo $$ >"$SUPPORT/pid"
    : >"$LOG"
    state starting
    [ -f .env ] || cp .env.example .env
    grep -Eq "^OPENAI_API_KEY=[\"']?[^\"' ]" .env ||
        fail "Brakuje klucza OpenAI. Otwórz plik .env w folderze projektu i wklej klucz po OPENAI_API_KEY=."
    command -v docker >/dev/null || fail "Nie znaleziono Dockera. Zainstaluj Docker Desktop i spróbuj ponownie."
    if ! docker info >/dev/null 2>&1; then
        open -ga Docker 2>>"$LOG" || fail "Nie udało się włączyć Docker Desktop."
        tries=0
        until docker info >/dev/null 2>&1; do
            tries=$((tries + 1))
            [ $tries -lt 90 ] || fail "Docker Desktop nie uruchomił się na czas. Otwórz go ręcznie i spróbuj ponownie."
            sleep 2
        done
    fi
    ./start.sh -d >>"$LOG" 2>&1 || fail "Nie udało się uruchomić gry. $(grep . "$LOG" | tail -1 | cut -c1-200)"
    tries=0
    until curl -sf -m 3 "$url/api/options" >/dev/null; do
        tries=$((tries + 1))
        [ $tries -lt 60 ] || fail "Gra nie odpowiada pod adresem $url."
        sleep 1
    done
    rm -f "$SUPPORT/pid"
    state ready
}

stop() {
    if [ -f "$SUPPORT/pid" ]; then
        pid=$(cat "$SUPPORT/pid")
        # The PID may have been reused since a crash: only stop our own launcher.
        case "$(ps -p "$pid" -o command= 2>/dev/null)" in
            *launcher.sh*) kill "$pid" 2>/dev/null; pkill -P "$pid" 2>/dev/null ;;
        esac
        rm -f "$SUPPORT/pid"
    fi
    state stopped
    docker compose stop -t 3 >>"$LOG" 2>&1
}

case "${1:-}" in
    start) start ;;
    stop) stop ;;
    open) ${NP_BROWSER:-open} "$url" ;;
    *) echo "Użycie: $0 start|stop|open" >&2; exit 2 ;;
esac
