# 小米 Max 2 (oxygen) ArrowOS 10 综合修复包 v1.1

> **GitHub Releases 下载直达**：https://github.com/Adrian-Xie/max2-arrow10-fix/releases/tag/v1.1  
> （仓库源码包含 Magisk / TWRP 全部构建脚本，成品卡刷包请到上方 Releases 下载。）

适用机型：**小米 Max 2 (`oxygen`)**  
适用系统：**ArrowOS Android 10**（同底包类原生 Android 10 亦可参考）

本修复包**只修底层硬件和定位 Bug**，不塞动画缩放、预编译、改 DPI 之类个人偏好修改；从 `v1.1` 开始已经内置 **Apple 官方免费 Wi-Fi 定位后端**，**免 API Key、不是别人共享的额度、开箱点几下就能直接定位**。

---

## 修复内容

1. **FPC 指纹（含息屏直接解锁，支持汇顶音量键识别）**
   - 补齐 `libbindergx.so`、屏蔽冲突的 Goodix 服务，并为 `irq_enable` 与 `fingerdown_wait` 补齐权限，实测**完全息屏直接按背面指纹即可亮屏解锁**。
   - **自动防误伤**：刷入时自动检测指纹硬件。如果是 FPC 批次就直接修好；如果检测到汇顶（Goodix）或不确定批次，会**直接弹出音量键确认（10 秒不按自动跳过）**，不需要再手动建任何空文件！
2. **LTR579 光线传感器（自动亮度）& 接近传感器（通话熄屏）**
   - 修复 `sensor_def_qcomdev.conf` 里被清零的 `2312` 中断标志。
   - **保护本机校准**：不删除原厂 `/persist/sensors/sns.reg`，不覆盖他人文件；脚本先校验大小和 `LTR579` 原厂 UUID，匹配后**仅原地恢复被清零的 3 个字节**，完整保留你自己的出厂校准。
3. **国内 GPS + microG 框架 + 官方免费 Wi-Fi 定位（开箱即用）**
   - 内置国内可用 `gps.conf`（中科院授时中心 NTP + 千寻 SUPL + 高通 XTRA）。
   - 内置官方 `microG GmsCore v0.2.27.223616` 及特权权限白名单。
   - 内置 **Apple 官方 Wi-Fi 定位后端**（直连 `iphone-services.apple.com`，国内实测可直连，**免填 Key、官方免费无共享限额**）。

---

## 选哪个包刷？

| 文件名 | 适用谁 | 说明 |
|---|---|---|
| `Max2_Arrow10_Fix_v1.1_Magisk.zip` | **已经刷了 Magisk / Root** | 在 Magisk App 里选“从本地安装”直接刷入，重启生效。开机脚本会自动帮 microG 和 Apple 定位后端开好权限和电池白名单。 |
| `Max2_Arrow10_Fix_v1.1_TWRP.zip` | **不刷 Magisk / 怕风控** | 在 TWRP / OrangeFox Recovery 里直接卡刷，不带 Root。首次刷入会自动备份原文件到 `/sdcard/max2_arrow10_backup/`。 |
| `Max2_Arrow10_Fix_v1.1_TWRP_Restore.zip` | TWRP 版的还原工具 | 不想要了进 Recovery 刷这个包，按备份一键退回原样。 |

---

## 刷完开机怎么点？（保姆级 3 分钟搞定）

### 第一步：给定位软件“始终允许”位置权限（Magisk 版已自动开好，可跳过看第二步）

> TWRP 无 Root 版机友务必做一下这步，不然退到桌面后天气/手环可能拿不到后台定位：

1. 在桌面或应用抽屉里长按 **microG 设置（microG Settings）** -> 点 **应用信息（App info）** -> **权限（Permissions）** -> **位置信息（Location）** -> 选 **始终允许（Allow all the time）**。
2. 同理打开桌面或设置里的 **Apple Wi-Fi**（如果桌面看不到图标，进 `设置 -> 应用和通知 -> 查看全部应用 -> 右上角三个点 -> 显示系统进程 -> 搜索 Apple Wi-Fi`）-> **权限 -> 位置信息 -> 始终允许**。
3. **补充提醒（Android 10 特性）**：如果用 TWRP 无 Root 版重启手机后发现 microG 的位置权限自己又掉回“仅使用期间允许”，用电脑连上手机执行下面两行 ADB 命令即可永久锁死“始终允许”（只需要执行一次）：
   ```sh
   adb install -r -g GmsCore.apk
   adb shell pm grant com.google.android.gms android.permission.ACCESS_BACKGROUND_LOCATION
   ```
   （`GmsCore.apk` 就是从安装包里解压出来的原版 APK，电脑上一搜即有。）

### 第二步：把定位组件加入电池白名单（防杀后台）

1. 打开手机 **设置 -> 应用和通知 -> 高级 -> 特殊应用权限 -> 电池优化**。
2. 点顶部的 **“未优化”** 切换成 **“所有应用”**。
3. 找到下面两个应用，点进去选 **“不优化”**：
   - `microG Services Core`（或中文 `microG 服务核心`）
   - `Apple Wi-Fi`（`Apple Wi-Fi Location`）

### 第三步：在 microG 里打个勾启用定位（最核心！）

1. 打开手机里的 **microG 设置（microG Settings）**。
2. 点 **UnifiedNlp 设置**（或 **Location / 位置**）-> **配置位置后端（Configure location backends）**。
3. 勾选 **Apple Wi-Fi**（**不要勾选 Nominatim 地址反查**，境外服务国内超时会卡死甚至触发系统 60 秒软重启！）。
4. 退回 **microG 设置** 首页，点 **自我检查（Self-Check）**，确认 **UnifiedNlp 已注册** 且 **位置权限** 全部打勾 ✅。
5. 确保手机的 **位置信息（Location）** 和 **WLAN 随时扫描** 是开着的（`设置 -> 位置信息 -> WLAN 扫描` 打开），稍等几秒打开天气软件就能直接秒定位！

---

## 日常后台防杀与流畅度设置（手环 / 微信必看）

Max 2 是 4GB 内存 + eMMC 闪存，如果想让**华为手环天气同步、微信消息收发**一直稳，同时平时不卡：

1. **必须保活（不要限制后台 + 电池选“不优化”）**：
   - **微信**、**华为运动健康**（连手环用）、**天气**、**输入法**、**microG Services Core**、**Apple Wi-Fi**。
   - **额外提醒（华为手环用户）**：如果手环还是偶尔断连或同步失败，去 `设置 -> 应用和通知 -> 华为运动健康 -> 权限` 把位置设为“始终允许”、通知使用权打开，并在最近任务界面把华为运动健康**下拉加锁**。
2. **建议限制后台（减少无端耗电和抢内存）**：
   - 打开 `设置 -> 应用和通知 -> 见不到常驻需要收推送的软件（比如拼多多、淘宝、支付宝、抖音、快手、酷安等） -> 高级 -> 电池 -> 后台限制 -> 点“限制”`。
   - 限制后不影响正常打开使用，只是退到后台不会偷偷互相唤醒拖慢系统。
3. **保持至少 10GB 剩余存储空间**：
   - 老机器 eMMC 闪存一旦用到 85% 以上会明显卡顿，平时定期清一清微信和视频软件缓存即可。

---

## 进阶可选：免费加上高德基站定位（户外无 Wi-Fi 也能秒定位）

自带的 **Apple Wi-Fi** 在家里/办公室/商场连着或附近有 Wi-Fi 时非常准，但走到没有 Wi-Fi 的纯户外马路上，只有高德/百度后端支持**移动基站定位**。

开源高德后端 `AmapNlpBackend` 里原作者预留的共享 Key 早就超限失效了（报错 `ErrCode:7`），所以我们没有把它硬塞进卡刷包。如果你经常在纯户外只用流量定位，可以自己去[高德开放平台](https://lbs.amap.com/)免费注册一个个人 Key（**个人每天 5,000 次免费定位，完全够个人用**），再用本仓库自带的工具 1 分钟生成专属 APK：

```sh
# 1. 下载开源原版 AmapNlpBackend.apk（v0.9.1）放到 tools 目录
# 2. 生成你的个人签名证书并查看 SHA1：
python tools/make_my_amap_apk.py --gen-cert

# 3. 去高德控制台创建 Android 平台应用，填上输出的包名和 SHA1，拿到 32 位 Key 后执行：
python tools/make_my_amap_apk.py --apk AmapNlpBackend.apk --key 你的32位高德Key --out AmapNlpBackend_mine.apk
```
装好 `AmapNlpBackend_mine.apk` 后，同样给“始终允许”位置 + 电池不优化，再在 `microG 设置 -> 位置后端` 里把高德后端一起勾上即可。

---

## 附：可选的常用体验命令（未打进包，按需执行）

刷完 ArrowOS 10 后如果想打开**全面屏左右侧滑返回手势**，或**屏蔽屏幕下方三个实体触摸键防止打字误触**，连电脑 ADB 执行即可（重启后保留）：

```sh
# 启用全面屏侧边滑动返回手势
adb shell settings put system navigation_bar_show_new 1

# 屏蔽底部三个实体触摸键（改回 0 即恢复）
adb shell settings put secure hardware_keys_disable 1
```
