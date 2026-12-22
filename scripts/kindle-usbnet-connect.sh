#!/bin/bash
# Connessione al Kindle via USB networking dopo aver attivato USBNet
# Uso: ./kindle-usbnet-connect.sh

set -e

KINDLE_IP="192.168.15.244"
PC_IP="192.168.15.201"

echo "Cerco l'interfaccia USB ethernet (Kindle)..."

# Wait for the USB ethernet interface to appear
for i in $(seq 1 30); do
    # Look for a new interface (usually usb0 or enp*u* on modern kernels)
    IFACE=$(ip -o link show | grep -v "lo:\|enp60s0:\|wlo1:\|virbr0:" | grep "state UP\|state UNKNOWN" | awk -F': ' '{print $2}' | head -1)
    if [ -n "$IFACE" ]; then
        echo "Trovata interfaccia: $IFACE"
        break
    fi
    echo "  attendo... ($i/30)"
    sleep 1
done

if [ -z "$IFACE" ]; then
    echo "Interfaccia USB non trovata. Verifica:"
    echo "  1. Hai espulso il Kindle dal PC?"
    echo "  2. Hai aperto il libro SpiderCat sul Kindle?"
    echo "  3. Il cavo USB è collegato?"
    echo ""
    echo "Interfacce disponibili:"
    ip -o link show | grep -v "lo:" | awk -F': ' '{print "  " $2}'
    exit 1
fi

echo "Configuro $IFACE con IP $PC_IP..."
sudo ip addr flush dev "$IFACE" 2>/dev/null || true
sudo ip addr add "$PC_IP/24" dev "$IFACE"
sudo ip link set "$IFACE" up

echo "Attendo che il Kindle risponda..."
for i in $(seq 1 15); do
    if ping -c1 -W1 "$KINDLE_IP" >/dev/null 2>&1; then
        echo "Kindle raggiungibile!"
        echo ""
        echo "Connessione telnet a $KINDLE_IP..."
        exec telnet "$KINDLE_IP"
    fi
    sleep 1
done

echo "Kindle non risponde su $KINDLE_IP"
echo "Prova manualmente: telnet $KINDLE_IP"
exit 1
