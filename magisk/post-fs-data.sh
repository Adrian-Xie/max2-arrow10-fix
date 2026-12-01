#!/system/bin/sh
MODDIR="${0%/*}"
[ -f "$MODDIR/config.sh" ] && . "$MODDIR/config.sh"

if [ "$ENABLE_FPC_FIX" = "1" ]; then
  FPC_DIR="/sys/bus/platform/devices/soc:fingerprint_fpc"
  if [ -d "$FPC_DIR" ]; then
    for n in irq wakeup_enable hw_reset device_prepare vendor; do
      if [ -e "$FPC_DIR/$n" ]; then
        chown system:system "$FPC_DIR/$n"
        chmod 0700 "$FPC_DIR/$n"
      fi
    done
    for n in irq_enable fingerdown_wait; do
      if [ -e "$FPC_DIR/$n" ]; then
        chown system:system "$FPC_DIR/$n"
        chmod 0660 "$FPC_DIR/$n"
      fi
    done
  fi
fi

# Re-verify sns.reg LTR579 DRI flags in case ROM reset them
read_hex_at() {
  dd if="$1" bs=1 skip="$2" count="$3" 2>/dev/null | od -tx1 | sed 's/^[^ ]*//' | tr -d ' \t\r\n'
}

SNS_REG=""
for cand in /mnt/vendor/persist/sensors/sns.reg /persist/sensors/sns.reg; do
  if [ -f "$cand" ]; then
    SNS_REG="$cand"
    break
  fi
done

if [ -n "$SNS_REG" ]; then
  _sz="$(wc -c < "$SNS_REG" | tr -d ' \t\r\n')"
  if [ "$_sz" = "25468" ]; then
    _u1="$(read_hex_at "$SNS_REG" 6048 16)"
    _u2="$(read_hex_at "$SNS_REG" 6916 16)"
    if [ "$_u1" = "506d412e3af94264a9fca55ee80f8627" ] && [ "$_u2" = "506d412e3af94264a9fca55ee80f8627" ]; then
      _f1="$(read_hex_at "$SNS_REG" 6088 1)"
      _f2="$(read_hex_at "$SNS_REG" 6950 1)"
      if [ "$_f1" != "80" ] || [ "$_f2" != "80" ]; then
        printf '\003' | dd of="$SNS_REG" bs=1 seek=4888 count=1 conv=notrunc 2>/dev/null
        printf '\200' | dd of="$SNS_REG" bs=1 seek=6088 count=1 conv=notrunc 2>/dev/null
        printf '\200' | dd of="$SNS_REG" bs=1 seek=6950 count=1 conv=notrunc 2>/dev/null
        sync
      fi
    fi
  fi
fi
