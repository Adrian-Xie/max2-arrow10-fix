#!/usr/bin/env python3
"""
为开源 AmapNlpBackend.apk 替换个人高德 Android Key 并用个人证书重新签名（JAR v1）。
使用前请先从 GitLab/开源发布页下载原版 AmapNlpBackend.apk（v0.9.1，内置废弃 Key）。

步骤 1：生成你自己的签名证书并查看 SHA1：
  python make_my_amap_apk.py --gen-cert

步骤 2：去高德开放平台 https://console.amap.com/ 免费注册个人开发者，
  创建“Android 平台”应用，包名填 com.gitlab.fasheng.nlp.amap，SHA1 填步骤 1 输出的值。

步骤 3：把拿到的 32 位高德 Key 写入并签名：
  python make_my_amap_apk.py --apk AmapNlpBackend.apk --key 你的32位高德Key --out AmapNlpBackend_mine.apk
"""
import argparse
import base64
import hashlib
import os
import re
import shutil
import subprocess
import zipfile

OLD_SHARED_KEY = "bf3bbfc5a7c0bec368e1e0f3128b5147"


def find_openssl():
    for cand in (
        shutil.which("openssl"),
        r"C:\Program Files\Git\usr\bin\openssl.exe",
    ):
        if cand and os.path.isfile(cand):
            return cand
    raise FileNotFoundError("未找到 openssl，请安装 Git for Windows 或确保 openssl 在 PATH 中")


def gen_cert(cert_dir):
    os.makedirs(cert_dir, exist_ok=True)
    key_pem = os.path.join(cert_dir, "amap_key.pem")
    cert_pem = os.path.join(cert_dir, "amap_cert.pem")
    if os.path.exists(key_pem) and os.path.exists(cert_pem):
        print(f"证书已存在：{cert_dir}")
    else:
        openssl = find_openssl()
        subprocess.run(
            [
                openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                "-keyout", key_pem, "-out", cert_pem, "-days", "36500",
                "-subj", "/CN=AmapNlpPersonal/O=Personal/C=CN",
            ],
            check=True,
        )
        print(f"已生成个人签名证书：{cert_dir}")
    show_sha1(cert_pem)


def show_sha1(cert_pem):
    openssl = find_openssl()
    out = subprocess.check_output([openssl, "x509", "-in", cert_pem, "-noout", "-fingerprint", "-sha1"], text=True)
    sha1 = out.strip().split("=", 1)[1].strip()
    print("\n=== 请在高德开放平台填写以下两项 ===")
    print("PackageName : com.gitlab.fasheng.nlp.amap")
    print(f"SHA1        : {sha1}")
    print("=====================================\n")


def patch_and_sign(apk_in, new_key, cert_dir, apk_out):
    if not re.fullmatch(r"[0-9a-fA-F]{32}", new_key):
        raise ValueError("高德 Key 必须是 32 位十六进制字符串！")
    key_pem = os.path.join(cert_dir, "amap_key.pem")
    cert_pem = os.path.join(cert_dir, "amap_cert.pem")
    if not (os.path.isfile(key_pem) and os.path.isfile(cert_pem)):
        gen_cert(cert_dir)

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
                    raise RuntimeError("AndroidManifest.xml 中未找到默认高德 Key，请确认使用的是原版 AmapNlpBackend v0.9.1")
                data = data.replace(old_u16, new_u16, 1)
            entries[name] = (info.compress_type, data)

    def sha1_b64(raw):
        return base64.b64encode(hashlib.sha1(raw).digest()).decode("ascii")

    mf_lines = ["Manifest-Version: 1.0", "Created-By: 1.0 (make_my_amap_apk)", ""]
    sf_entries = []
    for name in sorted(entries.keys()):
        _, raw = entries[name]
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
        for name, (ctype, raw) in entries.items():
            # Keep resources.arsc uncompressed if it was stored
            zout.writestr(name, raw, compress_type=zipfile.ZIP_STORED if name == "resources.arsc" else zipfile.ZIP_DEFLATED)
        zout.writestr("META-INF/MANIFEST.MF", mf_bytes, compress_type=zipfile.ZIP_DEFLATED)
        zout.writestr("META-INF/CERT.SF", sf_bytes, compress_type=zipfile.ZIP_DEFLATED)
        zout.writestr("META-INF/CERT.RSA", rsa_der, compress_type=zipfile.ZIP_DEFLATED)

    print(f"成功生成个人高德定位后端：{apk_out}")
    show_sha1(cert_pem)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="为 AmapNlpBackend 写入个人高德 Key 并签名")
    ap.add_argument("--gen-cert", action="store_true", help="生成个人签名证书并打印 SHA1")
    ap.add_argument("--cert-dir", default="./my_amap_cert", help="证书保存目录 (默认 ./my_amap_cert)")
    ap.add_argument("--apk", help="原版 AmapNlpBackend.apk 路径")
    ap.add_argument("--key", help="你的 32 位高德 Android API Key")
    ap.add_argument("--out", default="AmapNlpBackend_mine.apk", help="输出 APK 路径")
    args = ap.parse_args()

    if args.gen_cert:
        gen_cert(args.cert_dir)
    elif args.apk and args.key:
        patch_and_sign(args.apk, args.key, args.cert_dir, args.out)
    else:
        ap.print_help()
