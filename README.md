# 小米 Max 2 (oxygen) ArrowOS 10 综合修复包

适用机型：**小米 Max 2 (`oxygen`)**  
适用系统：**ArrowOS Android 10**（含同底包类原生 Android 10 ROM 亦可参考）

> **GitHub Releases 下载直达**：[https://github.com/Adrian-Xie/max2-arrow10-fix/releases/tag/v1.0](https://github.com/Adrian-Xie/max2-arrow10-fix/releases/tag/v1.0)
> （本仓库包含完整的 Magisk / TWRP 构建脚本与通用配置，成品刷机包请在 Releases 下载，内置官方 `microG GmsCore v0.2.27.223616`。）

本修复包**仅修复底层硬件与定位 Bug**，不包含任何个人高德 API Key，也不包含动画缩放、应用预编译、禁用实体键等个性化修改。

---

## 修复内容清单

1. **FPC 指纹（含息屏按压直接解锁）**
   - 自动检测硬件是否为 FPC 指纹（检测到汇顶 Goodix 指纹正在工作或存在汇顶校准数据时**自动跳过**，避免误伤）。
   - 从本机 `/system/lib64/libbinder.so` 补齐 `libbindergx.so`，解除 `goodix` 服务冲突。
   - 为 `/sys/bus/platform/devices/soc:fingerprint_fpc/irq_enable` 与 `fingerdown_wait` 补齐 `system` 读写权限，恢复常规解锁与**完全息屏直接按指纹解锁**。
2. **LTR579 光线传感器（自动亮度）与接近传感器（通话熄屏）**
   - 修复 `/vendor/etc/sensors/sensor_def_qcomdev.conf` 中被清零的 `2312` 中断上报标志（`0x00 -> 0x80`）。
   - 校验本机 `/persist/sensors/sns.reg` 大小（`25468`）及 `LTR579` 原厂 UUID 匹配后，**仅原地修复被清零的 3 个字节**（不打包他人校准文件、不删除 `sns.reg`，完整保留原厂出厂校准参数、UUID 与 GPIO 38）。
3. **国内 GPS 与 microG 网络定位基础框架**
   - 替换 `/vendor/etc/gps.conf` 为国内可用配置（中科院国家授时中心 NTP `ntp.ntsc.ac.cn`、千寻 SUPL `supl.qxwz.com:7275`、高通 XTRA 星历与系统 CA 证书路径）。
   - 内置官方 `microG GmsCore v0.2.27.223616` 及特权权限白名单 `privapp-permissions-unifiednlp.xml`（包含 `FAKE_PACKAGE_SIGNATURE` 与 `INSTALL_LOCATION_PROVIDER`）。
   - **安全提示**：本包刻意**不包含**任何第三方网络定位后端与个人 API Key，避免共用额度耗尽或泄露个人 Key。

---

## 两个版本怎么选？

| 文件名 | 适用人群 | 特点 |
|---|---|---|
| `Max2_Arrow10_Fix_v1.0_Magisk.zip` | 已刷 **Magisk / Root** 的用户 | 通过 Magisk App 直接刷入，systemless 挂载（仅修复 `sns.reg` 时在 `/data/adb/max2_arrow10_fix_backup/` 保留原件并在卸载模块时自动还原）。 |
| `Max2_Arrow10_Fix_v1.0_TWRP.zip` | **不刷 Magisk / 无 Root** 的用户 | 在 TWRP / OrangeFox Recovery 中刷入，不引入任何 Root 痕迹；首次刷入会自动备份所有原文件到 `/sdcard/max2_arrow10_backup/`。 |
| `Max2_Arrow10_Fix_v1.0_TWRP_Restore.zip` | 使用 TWRP 版的还原工具 | 在 Recovery 中刷入即可按 `/sdcard/max2_arrow10_backup/` 一键恢复刷前原状。 |

---

## 特殊情况控制开关（可选）

如果遇到以下情况，可在刷入前在 `/sdcard/` 创建空文件控制脚本行为：

- **你是汇顶（Goodix）批次或想手动跳过指纹修改**：创建空文件 `/sdcard/max2_fix_skip_fp`。
- **强行跳过 `oxygen` 机型校验**：创建空文件 `/sdcard/max2_fix_force`。

---

## 刷入后补充步骤（网络定位与权限）

1. **安装网络定位后端（推荐自备 Key 的高德后端）**：
   - 下载开源的 `AmapNlpBackend`（高德）或 `BaiduNlpBackend`（百度）定位插件。
   - **强烈建议**：高德公开共享 Key 极易每日超限报错（`ErrCode:7`），建议自己到[高德开放平台](https://lbs.amap.com/)免费注册个人开发者，创建 **Android 平台** Key 后替换进 `AmapNlpBackend.apk` 并自签名安装。
   - **注意**：国内环境请勿勾选境外地址反查插件（如 `Nominatim`），否则同步请求超时可能触发系统看门狗软重启。
2. **授权后台定位权限（关键）**：
   - **Magisk 版**：模块开机脚本会自动给 `com.google.android.gms` 授予后台定位权限并加入电池优化白名单；若后续切换了定位后端，请手动进入 `设置 -> 应用 -> 对应后端` 开启“始终允许”位置权限并关闭电池优化。
   - **TWRP 版（无 Root）**：Android 10 对内置特权应用的后台定位权限有一层安装器豁免限制，若开机后发现 microG 的后台位置权限被系统收回成“仅使用期间允许”，用电脑连上 ADB 执行一次覆盖安装与授权即可永久固定：
     ```sh
     adb install -r -g GmsCore.apk
     adb shell pm grant com.google.android.gms android.permission.ACCESS_BACKGROUND_LOCATION
     ```
   - 然后打开 **microG 设置 -> Location modules**，勾选启用你的定位后端并授予“始终允许”位置权限。

---

## 附：可选的常用体验命令（未打包进模块，按需执行）

如果刷入 ArrowOS 10 后想开启**全面屏左右侧滑返回手势**，或者防止打字误触**关闭屏幕底部三个实体触摸键**，连接电脑 ADB 执行（重启依然保留）：

```sh
# 启用虚拟全面屏手势导航栏（恢复左右侧边滑返回）
adb shell settings put system navigation_bar_show_new 1

# 禁用屏幕下方三个实体触摸键（恢复为 0）
adb shell settings put secure hardware_keys_disable 1
```
