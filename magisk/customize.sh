SKIPUNZIP=0

ui_print "- 检查机型环境..."
DEV_PROP="$(getprop ro.product.device)"
PROD_PROP="$(getprop ro.build.product)"
VND_PROP="$(getprop ro.product.vendor.device)"
IS_OXYGEN=0
for p in "$DEV_PROP" "$PROD_PROP" "$VND_PROP"; do
  case "$p" in
    *oxygen*) IS_OXYGEN=1 ;;
  esac
done

if [ "$IS_OXYGEN" -ne 1 ] && [ ! -f /sdcard/max2_fix_force ]; then
  abort "! 检测到非小米 Max 2 (oxygen) 设备 ($DEV_PROP)，已中止安装。如确认强刷请创建 /sdcard/max2_fix_force"
fi

choose_volume_key() {
  if ! command -v getevent >/dev/null 2>&1; then
    return 1
  fi
  _evdir="/tmp"
  [ -d "$_evdir" ] && [ -w "$_evdir" ] || _evdir="/data/local/tmp"
  [ -d "$_evdir" ] && [ -w "$_evdir" ] || _evdir="$MODPATH"
  _evtmp="$_evdir/max2_vol_$$"
  rm -f "$_evtmp"
  getevent -lq > "$_evtmp" 2>/dev/null &
  _gpid=$!
  _step=1
  _limit=10
  if sleep 0.2 2>/dev/null; then
    _step="0.2"
    _limit=50
  fi
  _cnt=0
  _res=1
  while [ "$_cnt" -lt "$_limit" ]; do
    if grep -qE "KEY_VOLUMEUP.*DOWN" "$_evtmp" 2>/dev/null; then
      _res=0
      break
    fi
    if grep -qE "KEY_VOLUMEDOWN.*DOWN" "$_evtmp" 2>/dev/null; then
      _res=1
      break
    fi
    sleep "$_step"
    _cnt=$((_cnt + 1))
  done
  kill "$_gpid" 2>/dev/null || true
  wait "$_gpid" 2>/dev/null || true
  rm -f "$_evtmp"
  return "$_res"
}

read_hex_at() {
  dd if="$1" bs=1 skip="$2" count="$3" 2>/dev/null | od -tx1 | sed 's/^[^ ]*//' | tr -d ' \t\r\n'
}

patch_sns_reg() {
  _reg="$1"
  _sz="$(wc -c < "$_reg" | tr -d ' \t\r\n')"
  if [ "$_sz" != "25468" ]; then
    ui_print "! sns.reg 大小不匹配 (${_sz} != 25468)，跳过修改以保护出厂校准"
    return 1
  fi
  _u1="$(read_hex_at "$_reg" 6048 16)"
  _u2="$(read_hex_at "$_reg" 6916 16)"
  if [ "$_u1" != "506d412e3af94264a9fca55ee80f8627" ] || [ "$_u2" != "506d412e3af94264a9fca55ee80f8627" ]; then
    ui_print "! sns.reg 中未检测到预期 LTR579 UUID，跳过修改以防误伤其他批次"
    return 1
  fi
  mkdir -p /data/adb/max2_arrow10_fix_backup
  if [ ! -f /data/adb/max2_arrow10_fix_backup/sns.reg.orig ]; then
    cp -p "$_reg" /data/adb/max2_arrow10_fix_backup/sns.reg.orig
    ui_print "- 已备份原始 sns.reg 到 /data/adb/max2_arrow10_fix_backup/sns.reg.orig"
  fi
  printf '\003' | dd of="$_reg" bs=1 seek=4888 count=1 conv=notrunc 2>/dev/null
  printf '\200' | dd of="$_reg" bs=1 seek=6088 count=1 conv=notrunc 2>/dev/null
  printf '\200' | dd of="$_reg" bs=1 seek=6950 count=1 conv=notrunc 2>/dev/null
  sync
  ui_print "- 已修复 sns.reg 中 LTR579 中断上报标志 (0x00 -> 0x80)"
  return 0
}

# ---------------------------------------------------------------------------
# 1. FPC vs Goodix Fingerprint auto-detection + Volume Key prompt
# ---------------------------------------------------------------------------
ui_print "- 检测指纹传感器硬件..."
ENABLE_FPC_FIX=0
APPLY_FPC=0
GOODIX_DETECTED=0

if pidof android.hardware.biometrics.fingerprint@2.1-service.goodix >/dev/null 2>&1 && dumpsys fingerprint 2>/dev/null | grep -q '"id":'; then
  GOODIX_DETECTED=1
elif { [ -d /mnt/vendor/persist/data/gxfp/0_0 ] && [ -n "$(ls -A /mnt/vendor/persist/data/gxfp/0_0 2>/dev/null)" ]; } || { [ -d /persist/data/gxfp/0_0 ] && [ -n "$(ls -A /persist/data/gxfp/0_0 2>/dev/null)" ]; }; then
  GOODIX_DETECTED=1
fi

if [ "$GOODIX_DETECTED" -eq 1 ]; then
  ui_print "! 检测到汇顶 (Goodix) 指纹特征（或已录入汇顶指纹）！"
  ui_print "  是否仍要强制应用 FPC 指纹修复？（不建议汇顶机友开启）"
  ui_print "  [音量上 +] 强制应用 FPC 修复  |  [音量下 - / 10秒无操作] 跳过指纹修改（推荐）"
  if choose_volume_key; then
    APPLY_FPC=1
    ui_print "- 已选择强制应用 FPC 修复"
  else
    ui_print "- 已跳过指纹修复，完整保留当前汇顶指纹"
  fi
elif [ -e /sys/bus/platform/devices/soc:fingerprint_fpc/irq ]; then
  APPLY_FPC=1
  ui_print "- 确认检测到 FPC 指纹硬件，自动启用 FPC + 息屏解锁修复"
else
  ui_print "! 未能自动确定指纹硬件（可能是汇顶批次）。"
  ui_print "  是否应用 FPC 指纹修复？"
  ui_print "  [音量上 +] 应用 FPC 修复  |  [音量下 - / 10秒无操作] 跳过指纹修改"
  if choose_volume_key; then
    APPLY_FPC=1
    ui_print "- 已选择应用 FPC 修复"
  else
    ui_print "- 已跳过指纹修改"
  fi
fi

if [ "$APPLY_FPC" -eq 1 ]; then
  if [ -f /system/lib64/libbinder.so ]; then
    mkdir -p "$MODPATH/system/vendor/lib64"
    cp -f /system/lib64/libbinder.so "$MODPATH/system/vendor/lib64/libbindergx.so"
    ui_print "  * 已由本机 /system/lib64/libbinder.so 生成 libbindergx.so"
  else
    ui_print "  ! 未找到 /system/lib64/libbinder.so，跳过 libbindergx.so"
  fi
  mkdir -p "$MODPATH/system/vendor/bin/hw"
  cat <<'EOF' > "$MODPATH/system/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service.goodix"
#!/vendor/bin/sh
exec sleep 86400
EOF
  ENABLE_FPC_FIX=1
  ui_print "  * 已屏蔽 Goodix 冲突服务，开机将自动赋予息屏唤醒权限"
fi

echo "ENABLE_FPC_FIX=$ENABLE_FPC_FIX" > "$MODPATH/config.sh"

# ---------------------------------------------------------------------------
# 2. LTR579 Light & Proximity Sensor fix
# ---------------------------------------------------------------------------
ui_print "- 修复 LTR579 光感与接近传感器配置..."
if [ -f /vendor/etc/sensors/sensor_def_qcomdev.conf ]; then
  mkdir -p "$MODPATH/system/vendor/etc/sensors"
  sed 's/2312 0x00 0x00010002/2312 0x80 0x00010003/g' /vendor/etc/sensors/sensor_def_qcomdev.conf > "$MODPATH/system/vendor/etc/sensors/sensor_def_qcomdev.conf"
  ui_print "  * 已挂载修正版 sensor_def_qcomdev.conf (2312 -> 0x80)"
else
  ui_print "  ! 未找到 /vendor/etc/sensors/sensor_def_qcomdev.conf"
fi

SNS_REG=""
for cand in /mnt/vendor/persist/sensors/sns.reg /persist/sensors/sns.reg; do
  if [ -f "$cand" ]; then
    SNS_REG="$cand"
    break
  fi
done
if [ -n "$SNS_REG" ]; then
  patch_sns_reg "$SNS_REG" || true
else
  ui_print "! 未找到 sns.reg，跳过二进制修补"
fi

# ---------------------------------------------------------------------------
# 3. Permissions & Finish
# ---------------------------------------------------------------------------
ui_print "- 挂载国内 GPS 配置、microG 框架及 Apple Wi-Fi 免费定位后端..."
set_perm_recursive "$MODPATH" 0 0 0755 0644
if [ -f "$MODPATH/system/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service.goodix" ]; then
  set_perm "$MODPATH/system/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service.goodix" 0 0 0755
fi
ui_print "- 安装完成！请重启手机，按说明在 microG 里勾选 Apple Wi-Fi 即可定位。"
