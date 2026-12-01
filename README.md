# 小米 Max 2 (oxygen) ArrowOS 10 综合修复包 v1.2

> **GitHub Releases 下载直达**：https://github.com/Adrian-Xie/max2-arrow10-fix/releases/tag/v1.2  
> （本仓库包含完整的 Magisk / TWRP 构建脚本与高德 Key 一键自签工具，成品刷机包请到上方 Releases 下载。）

适用机型：**小米 Max 2 (`oxygen`)**  
适用系统：**ArrowOS Android 10**（同底包类原生 Android 10 亦可参考）

---

## 修复内容

1. **FPC 指纹（含息屏直接解锁，支持汇顶音量键防误伤）**
   - 补齐缺失的 `libbindergx.so`、屏蔽冲突的 Goodix 服务，并为 `irq_enable` 与息屏唤醒节点 `fingerdown_wait` 补齐权限，实测**完全息屏按背面指纹即可直接亮屏解锁**。
   - **自动防误伤**：刷入时自动检测指纹硬件。FPC 批次自动完成修复；若检测到汇顶（Goodix）或不确定批次，屏幕直接提示用**音量键选择**（10 秒不按默认跳过，不破坏原有指纹），不用手动建文件。
2. **LTR579 光线传感器（自动亮度）& 接近传感器（通话熄屏）**
   - 修复 `sensor_def_qcomdev.conf` 里被清零的 `2312` 中断上报标志。
   - **保留本机出厂校准**：不删除原厂 `/persist/sensors/sns.reg`，不覆盖他人文件；脚本核对大小和 `LTR579` 原厂 UUID 一致后，仅原地恢复被清零的 3 个字节。
3. **国内 GPS + microG 框架 + 开箱即用百度定位后端**
   - 替换 `/vendor/etc/gps.conf` 为国内可用配置（中科院授时中心 NTP + 千寻 SUPL + 高通 XTRA）。
   - 内置官方 `microG GmsCore v0.2.27.223616`（含特权权限白名单）以及国内实测可用的 **百度定位后端（`BaiduNlpBackend`）**，室内 Wi-Fi 和户外基站均支持。
   - **透明说明**：内置百度后端用的是开源作者的共享 Key，目前实测正常（0.3 秒出室内定位），但无法保证永久不超限；想长期最稳，可按文末教程免费注册**个人高德 Key（每天 5,000 次免费）**，提供**只有手机**和**有电脑一键脚本**两种方式。

---

## 选哪个版本刷？（优先推荐 Magisk）

| 文件名 | 适用人群 | 特点 |
|---|---|---|
| `Max2_Arrow10_Fix_v1.2_Magisk.zip` | **推荐！已刷 Magisk / Root** | 在 Magisk App 里选“从本地安装”即可。开机脚本会自动把定位组件设成“始终允许”后台定位并加电池白名单，最省心；卸载模块即还原。 |
| `Max2_Arrow10_Fix_v1.2_TWRP.zip` | **不想沾 Root / 怕风控** | 在 TWRP / OrangeFox Recovery 里直接卡刷，不带 Root。首次刷入会自动备份所有改动前的原文件到 `/sdcard/max2_arrow10_backup/`。 |
| `Max2_Arrow10_Fix_v1.2_TWRP_Restore.zip` | TWRP 版配套还原工具 | 不想要了进 Recovery 刷这个包，按自动备份一键退回刷前原状。 |
| `AmapNlpBackend_v0.9.1_template.apk` | 想自己换高德个人 Key 的机友 | 原版开源高德后端模板（内置旧共享 Key 已失效），配合下文手机/电脑教程写入自己的免费 Key 后安装。 |

> 刷入提示：如果刷机界面提示“检测到汇顶 (Goodix) 指纹”，按 **音量下（-）** 或等 10 秒不动就会自动跳过指纹部分；确认是 FPC 批次再按 **音量上（+）**。

---

## 刷完开机怎么点？（3 步直接用）

### 第一步：给定位组件开“始终允许”后台位置权限
> **Magisk 版开机脚本已经自动配好了，直接看第三步！**  
> **TWRP 无 Root 版**请手动点一下：

1. 打开手机 **设置 -> 应用和通知 -> 查看全部应用**。
2. 点右上角三个点 -> 选 **显示系统进程**。
3. 分别找到 **microG Services Core**（或 `microG 服务核心`）和 **Baidu Location**（`BaiduNlpBackend`）：
   - 点进去 -> **权限 -> 位置信息 -> 选“始终允许”**。
4. **TWRP 版额外提醒（Android 10 特性）**：如果重启手机后发现 `microG` 的位置权限又掉回“仅使用期间允许”，用电脑连上手机执行一次下面两行命令即可永久锁死“始终允许”（只需执行一次）：
   ```sh
   adb install -r -g GmsCore.apk
   adb shell pm grant com.google.android.gms android.permission.ACCESS_BACKGROUND_LOCATION
   ```
   （`GmsCore.apk` 从 `TWRP` 卡刷包的 `payload/` 目录解压出来即可。）

### 第二步：把定位组件移出电池优化（防退到后台被杀）
> **Magisk 版也已自动加好白名单，TWRP 版请点一下：**

1. 打开手机 **设置 -> 应用和通知 -> 高级 -> 特殊应用权限 -> 电池优化**。
2. 点顶部的 **“未优化”** 切换成 **“所有应用”**。
3. 找到 **microG Services Core** 和 **Baidu Location**，点进去都选 **“不优化”**。

### 第三步：在 microG 里勾上定位

1. 在桌面或设置里打开 **microG 设置（microG Settings）**。
2. 点 **UnifiedNlp 设置**（或 **位置 / Location**）-> **配置位置后端（Configure location backends）**。
3. 勾选 **Baidu**。
   - **切记不要勾选**境外地址反查（如 `Nominatim`），国内连不上超时会卡死甚至触发系统软重启。
4. 返回 **microG 设置** 首页，点 **自我检查（Self-Check）**，确认定位相关选项全部打勾。
5. 确保手机下拉栏的 **位置信息** 以及 `设置 -> 位置信息 -> WLAN 扫描` 处于开启状态，打开天气或地图软件几秒内就能定位成功。

---

## 进阶：如何免费换成自己的高德个人 Key？（每天 5000 次免费，最稳）

如果以后内置百度共享 Key 出现波动，或者你想要完全属于自己的稳定额度，可以去高德开放平台免费注册个人开发者（实名后每天送 5,000 次定位，个人根本用不完）。下面分**只有手机**和**有电脑**两种方式：

### 方式一：只有手机（用 MT 管理器或免费 NP 管理器）

1. 在 Releases 页面下载 `AmapNlpBackend_v0.9.1_template.apk` 到手机。
2. 打开 **MT 管理器**（或全免费的 **NP 管理器**），找到这个 APK：
   - 点它 -> **功能 -> APK 签名**，用软件自带密钥签一次，生成带 `_sign` 的新 APK。
   - 点签好后的新 APK -> **查看签名 / 属性**，把里面那一串 **SHA1**（类似 `98:41:3E:...`）复制下来。
3. 手机浏览器打开高德开放平台 https://console.amap.com/ ：
   - 免费注册登录并完成个人实名 -> **应用管理 -> 我的应用 -> 创建新应用 -> 添加 Key**。
   - 服务平台选 **Android 平台**。
   - PackageName（包名）填：`com.gitlab.fasheng.nlp.amap`
   - 发布版安全码 SHA1：粘贴刚才复制的那串 SHA1 -> 提交拿到 **32 位 Key**。
4. 回到 MT / NP 管理器，点开刚才签过名的 APK -> **查看** -> 点 `AndroidManifest.xml` -> 选 **反编译**：
   - 搜索旧 Key `bf3bbfc5a7c0bec368e1e0f3128b5147`，替换成你刚拿到的 **32 位个人 Key**。
   - 点保存（勾选 **自动签名**，用第 2 步同一把密钥签名），退出后直接安装。
5. 给装好的 **AMap** 开“始终允许”位置权限 + 电池“不优化”，再到 **microG 设置 -> 位置后端** 里勾选 **AMap**（可取消勾选 Baidu）即可。

### 方式二：有电脑（双击一键向导脚本）

> 需要电脑装有 Python 3 与 Git（或 OpenSSL）；如果电脑没装这些环境，直接按上面“方式一：只有手机”一样 3 分钟搞定。

1. 把本仓库下载解压到电脑（可直接点击页面右上角 `Code -> Download ZIP`）。
2. 进入 `tools/` 文件夹，直接**双击运行 `高德Key一键生成与安装.bat`**。
3. 窗口会自动为你生成一把专属签名证书、算出 SHA1，并把**要打开的高德申请网址、包名、SHA1**直接显示在屏幕上（同时自动复制到剪贴板）。
4. 去高德控制台按提示填好拿到 **32 位 Key**，粘贴回黑框按回车，脚本会自动读取（或自动下载）模板并生成 `AmapNlpBackend_个人专属.apk`。
5. 如果此时电脑插着数据线连着手机（已开 USB 调试且电脑有 `adb`），脚本会**自动安装进手机并一次性开好“始终允许”定位与电池白名单**；没连数据线的话，把生成的 `AmapNlpBackend_个人专属.apk` 发到手机点安装，再去 microG 里勾选即可。

---

## 附：可选的常用体验命令（未打进包，按需执行）

ArrowOS 10 自带安卓 10 全面屏左右侧边滑动返回手势，默认因底部实体按键被隐藏。有需要的机友连电脑 ADB 执行即可（重启保留）：

```sh
# 开启全面屏左右侧边滑动返回手势
adb shell settings put system navigation_bar_show_new 1

# 禁用屏幕下方三个实体触摸键防误触（改回 0 恢复）
adb shell settings put secure hardware_keys_disable 1
```
