#!/bin/sh
# MetaTrader 5 gibt es für Python nur unter Windows. Auf dem Mac geht hier
# nur der Rückblick über CSV-Dateien und die Probe-Nachricht:
#   python3 -m bengx_bot paar --probe
#   python3 -m bengx_bot paar --gold-csv gold.csv --silber-csv silber.csv
cd "$(dirname "$0")" || exit 1
exec python3 -m bengx_bot paar "$@"
