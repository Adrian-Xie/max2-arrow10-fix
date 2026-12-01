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

# Grant microG runtime + background location permissions & battery whitelist
if pm path com.google.android.gms >/dev/null 2>&1; then
  pm grant com.google.android.gms android.permission.ACCESS_FINE_LOCATION 2>/dev/null
  pm grant com.google.android.gms android.permission.ACCESS_COARSE_LOCATION 2>/dev/null
  pm grant com.google.android.gms android.permission.ACCESS_BACKGROUND_LOCATION 2>/dev/null
  dumpsys deviceidle whitelist +com.google.android.gms >/dev/null 2>&1
fi
