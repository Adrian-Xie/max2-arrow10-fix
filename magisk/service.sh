#!/system/bin/sh
MODDIR="${0%/*}"
[ -f "$MODDIR/config.sh" ] && . "$MODDIR/config.sh"

while [ "$(getprop sys.boot_completed)" != "1" ]; do
  sleep 2
done
sleep 5

if [ "$ENABLE_FPC_FIX" = "1" ]; then
  stop vendor.fps_hal 2>/dev/null
  if ! pidof android.hardware.biometrics.fingerprint@2.1-service.fpc >/dev/null 2>&1; then
    start fps_hal 2>/dev/null
  fi
fi

# Grant microG & Apple Wi-Fi Backend runtime + background location & battery whitelist
for pkg in com.google.android.gms org.microg.nlp.backend.apple; do
  if pm path "$pkg" >/dev/null 2>&1; then
    pm grant "$pkg" android.permission.ACCESS_FINE_LOCATION 2>/dev/null
    pm grant "$pkg" android.permission.ACCESS_COARSE_LOCATION 2>/dev/null
    pm grant "$pkg" android.permission.ACCESS_BACKGROUND_LOCATION 2>/dev/null
    dumpsys deviceidle whitelist +"$pkg" >/dev/null 2>&1
  fi
done
