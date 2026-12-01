#!/usr/bin/env python3
"""
为开源 AmapNlpBackend.apk 替换个人高德 Android Key 并用个人证书重新签名（JAR v1）。

日常推荐直接双击同目录下的：高德Key一键生成与安装.bat
或命令行运行向导：
  python make_my_amap_apk.py --wizard
"""
import argparse
import base64
import hashlib
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

OLD_SHARED_KEY = "bf3bbfc5a7c0bec368e1e0f3128b5147"
TEMPLATE_NAMES = ("AmapNlpBackend_v0.9.1_template.apk", "AmapNlpBackend.apk")
TEMPLATE_URL = "https://github.com/Adrian-Xie/max2-arrow10-fix/releases/download/v1.2/AmapNlpBackend_v0.9.1_template.apk"


def find_openssl():
    for cand in (
        shutil.which("openssl"),
        r"C:\Program Files\Git\usr\bin\openssl.exe",
        r"C:\Program Files (x86)\Git\usr\bin\openssl.exe",
    ):
        if cand and os.path.isfile(cand):
            return cand
    raise FileNotFoundError("未找到 openssl，请安装 Git for Windows 或确保 openssl 在 PATH 中")


def find_adb():
    for cand in (
        shutil.which("adb"),
        r"C:\Program Files\coloros-assist\adb.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Android\Sdk\platform-tools\adb.exe"),
    ):
        if cand and os.path.isfile(cand):
            return cand
    return None


def get_sha1(cert_pem):
    openssl = find_openssl()
    out = subprocess.check_output(
        [openssl, "x509", "-in", cert_pem, "-noout", "-fingerprint", "-sha1"],
        text=True,
    )
    return out.strip().split("=", 1)[1].strip()


def copy_to_clipboard(text):
    if os.name != "nt":
        return False
    try:
        subprocess.run(["clip"], input=text.encode("utf-8"), check=True)
        return True
    except Exception:
        return False


def ensure_cert(cert_dir):
    os.makedirs(cert_dir, exist_ok=True)
    key_pem = os.path.join(cert_dir, "amap_key.pem")
    cert_pem = os.path.join(cert_dir, "amap_cert.pem")
    if os.path.exists(key_pem) and os.path.exists(cert_pem):
        print(f"[证书] 已复用现有个人证书：{cert_dir}")
    else:
        openssl = find_openssl()
        subprocess.run(
            [
                openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                "-keyout", key_pem, "-out", cert_pem, "-days", "36500",
                "-subj", "/CN=AmapNlpPersonal/O=Personal/C=CN",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(f"[证书] 已为你生成专属签名证书：{cert_dir}")
    return key_pem, cert_pem, get_sha1(cert_pem)


def find_or_download_template(work_dir):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    search_dirs = [work_dir, script_dir, os.path.dirname(script_dir), os.getcwd()]
    for d in search_dirs:
        for name in TEMPLATE_NAMES:
            cand = os.path.join(d, name)
            if os.path.isfile(cand) and os.path.getsize(cand) > 100000:
                print(f"[模板] 已找到本地模板 APK：{cand}")
                return cand

    dst = os.path.join(script_dir, "AmapNlpBackend_v0.9.1_template.apk")
    print(f"[模板] 本地未找到模板 APK，正在从 GitHub Release 下载...\n  {TEMPLATE_URL}")
    req = urllib.request.Request(TEMPLATE_URL, headers={"User-Agent": "make_my_amap_apk"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(dst, "wb") as f:
        shutil.copyfileobj(resp, f)
    print(f"[模板] 下载完成：{dst}")
    return dst


def patch_and_sign(apk_in, new_key, cert_dir, apk_out):
    if not re.fullmatch(r"[0-9a-fA-F]{32}", new_key):
        raise ValueError("高德 Key 必须是 32 位十六进制字符（不含空格）！")
    key_pem, cert_pem, sha1 = ensure_cert(cert_dir)

    old_u16 = OLD_SHARED_KEY.encode("utf-16le")
    new_u16 = new_key.encode("utf-16le")
    assert len(old_u16) == len(new_u16) == 64

    entries = {}
    with zipfile.ZipFile(apk_in, "r") as zin:
        for info in zin.infolist():
            name = info.filename
            if name.startswith("META-INF/"):
                continue
            data = zin.read(name)
            if name == "AndroidManifest.xml":
                if old_u16 not in data:
                    raise RuntimeError("AndroidManifest.xml 中未找到默认旧 Key，请确认使用的是原版 AmapNlpBackend v0.9.1 模板")
                data = data.replace(old_u16, new_u16, 1)
            entries[name] = data

    def sha1_b64(raw):
        return base64.b64encode(hashlib.sha1(raw).digest()).decode("ascii")

    mf_lines = ["Manifest-Version: 1.0", "Created-By: 1.0 (make_my_amap_apk)", ""]
    sf_entries = []
    for name in sorted(entries.keys()):
        raw = entries[name]
        digest = sha1_b64(raw)
        mf_lines.extend([f"Name: {name}", f"SHA1-Digest: {digest}", ""])
        block = f"Name: {name}\r\nSHA1-Digest: {digest}\r\n\r\n".encode("utf-8")
        sf_entries.append(f"Name: {name}\r\nSHA1-Digest: {sha1_b64(block)}\r\n\r\n")

    mf_bytes = "\r\n".join(mf_lines).encode("utf-8")
    sf_header = (
        "Signature-Version: 1.0\r\n"
        f"SHA1-Digest-Manifest: {sha1_b64(mf_bytes)}\r\n"
        "Created-By: 1.0 (make_my_amap_apk)\r\n\r\n"
    ).encode("utf-8")
    sf_bytes = sf_header + "".join(sf_entries).encode("utf-8")

    openssl = find_openssl()
    rsa_der = subprocess.run(
        [
            openssl, "cms", "-sign", "-binary", "-nosmimecap", "-noattr",
            "-signer", cert_pem, "-inkey", key_pem,
            "-outform", "DER", "-md", "sha1",
        ],
        input=sf_bytes,
        capture_output=True,
        check=True,
    ).stdout

    with zipfile.ZipFile(apk_out, "w") as zout:
        for name, raw in entries.items():
            zout.writestr(name, raw, compress_type=zipfile.ZIP_STORED if name == "resources.arsc" else zipfile.ZIP_DEFLATED)
        zout.writestr("META-INF/MANIFEST.MF", mf_bytes, compress_type=zipfile.ZIP_DEFLATED)
        zout.writestr("META-INF/CERT.SF", sf_bytes, compress_type=zipfile.ZIP_DEFLATED)
        zout.writestr("META-INF/CERT.RSA", rsa_der, compress_type=zipfile.ZIP_DEFLATED)

    print(f"\n[成功] 已生成你的个人高德定位后端：{apk_out}")
    return sha1


def try_adb_install(apk_out):
    adb = find_adb()
    if not adb:
        print("\n[提示] 电脑未检测到 adb，请手动把上面生成的 APK 传到手机点击安装即可。")
        return
    # Check default 5037 first, fallback to 19715 if ColorOS assist is holding device
    port_args = []
    devs = subprocess.run([adb, "devices"], capture_output=True, text=True).stdout
    if "\tdevice" not in devs:
        devs19715 = subprocess.run([adb, "-P", "19715", "devices"], capture_output=True, text=True).stdout
        if "\tdevice" in devs19715:
            port_args = ["-P", "19715"]
            devs = devs19715
    if "\tdevice" not in devs:
        print("\n[提示] 未检测到已开启 USB 调试的手机；请把 APK 传到手机上点击安装。")
        return

    print("\n[ADB] 检测到已连接手机，正在自动安装并授权后台定位...")
    r = subprocess.run([adb] + port_args + ["install", "-r", "-g", apk_out], capture_output=True, text=True)
    if r.returncode != 0:
        # Fallback without -g if Android blocks -g on some ROMs
        r = subprocess.run([adb] + port_args + ["install", "-r", apk_out], capture_output=True, text=True)
    if r.returncode == 0:
        for perm in (
            "android.permission.ACCESS_FINE_LOCATION",
            "android.permission.ACCESS_COARSE_LOCATION",
            "android.permission.ACCESS_BACKGROUND_LOCATION",
        ):
            subprocess.run([adb] + port_args + ["shell", "pm", "grant", "com.gitlab.fasheng.nlp.amap", perm], capture_output=True)
        subprocess.run([adb] + port_args + ["shell", "dumpsys", "deviceidle", "whitelist", "+com.gitlab.fasheng.nlp.amap"], capture_output=True)
        print("[ADB] 安装并授权成功！现在打开手机上的 microG 设置 -> 位置后端，勾选 AMap 即可使用！")
    else:
        print(f"[ADB] 自动安装失败：{r.stderr or r.stdout}")
        print("      请手动把 APK 传到手机上点击安装。")


def run_wizard(cert_dir):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print("============================================================")
    print("   高德个人 Key 定位后端 一键生成与安装向导")
    print("============================================================\n")

    _, _, sha1 = ensure_cert(cert_dir)
    copied = copy_to_clipboard(sha1)

    print("\n【第 1 步】去高德开放平台申请个人免费 Key（每天送 5000 次）")
    print("  1. 浏览器打开：https://console.amap.com/")
    print("  2. 免费注册登录并完成个人实名")
    print("  3. 进入【应用管理】->【我的应用】->【创建新应用】->【添加 Key】")
    print("  4. 按下面内容原样填写：")
    print("     - 服务平台    ：Android 平台")
    print("     - PackageName ：com.gitlab.fasheng.nlp.amap")
    print(f"     - SHA1        ：{sha1}" + ("  (已自动复制到剪贴板)" if copied else ""))
    print("  5. 提交后复制生成的 32 位 Key\n")

    while True:
        user_key = input("【第 2 步】请粘贴你拿到的 32 位高德 Key（直接 Ctrl+V 后按回车）：").strip()
        if re.fullmatch(r"[0-9a-fA-F]{32}", user_key):
            break
        print("  ! 格式不对，高德 Key 必须是 32 位字母数字组合，请重新粘贴。")

    template_apk = find_or_download_template(script_dir)
    out_apk = os.path.join(script_dir, "AmapNlpBackend_个人专属.apk")
    patch_and_sign(template_apk, user_key, cert_dir, out_apk)
    try_adb_install(out_apk)
    print("\n全部步骤已完成！")


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_cert_dir = os.path.join(script_dir, "my_amap_cert")

    ap = argparse.ArgumentParser(description="为 AmapNlpBackend 写入个人高德 Key 并签名")
    ap.add_argument("--wizard", action="store_true", help="启动交互式一键向导")
    ap.add_argument("--gen-cert", action="store_true", help="生成个人签名证书并打印 SHA1")
    ap.add_argument("--cert-dir", default=default_cert_dir, help="证书保存目录")
    ap.add_argument("--apk", help="原版 AmapNlpBackend 模板 APK 路径")
    ap.add_argument("--key", help="你的 32 位高德 Android API Key")
    ap.add_argument("--out", default=os.path.join(script_dir, "AmapNlpBackend_个人专属.apk"), help="输出 APK 路径")
    args = ap.parse_args()

    try:
        if args.wizard or len(sys.argv) == 1:
            run_wizard(args.cert_dir)
        elif args.gen_cert:
            _, _, sha1 = ensure_cert(args.cert_dir)
            print(f"PackageName: com.gitlab.fasheng.nlp.amap\nSHA1: {sha1}")
        elif args.apk and args.key:
            patch_and_sign(args.apk, args.key, args.cert_dir, args.out)
        else:
            ap.print_help()
    except Exception as exc:
        print(f"\n[错误] {exc}")
        sys.exit(1)
