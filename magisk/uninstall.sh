#!/system/bin/sh
ORIG="/data/adb/max2_arrow10_fix_backup/sns.reg.orig"
if [ -f "$ORIG" ]; then
  for cand in /mnt/vendor/persist/sensors/sns.reg /persist/sensors/sns.reg; do
    if [ -f "$cand" ]; then
      cat "$ORIG" > "$cand"
      sync
      break
    fi
  done
  rm -rf /data/adb/max2_arrow10_fix_backup
fi
