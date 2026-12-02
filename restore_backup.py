"""Restore one encrypted LumenDEX backup. Requires Python 3 and cryptography."""
import argparse
import base64
import ctypes as c
import getpass
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

SERVICE = b"LumenDEX encrypted backup recovery"
ACCOUNT = b"yueyeye888-blip/LumenDEX"
CHUNK = 1024 * 1024


class KeychainMissing(Exception):
    pass


def security_lib():
    return c.CDLL("/System/Library/Frameworks/Security.framework/Security")


def keychain_key():
    lib = security_lib()
    size, ptr = c.c_uint32(), c.c_void_p()
    lib.SecKeychainFindGenericPassword.argtypes = [c.c_void_p, c.c_uint32, c.c_char_p, c.c_uint32, c.c_char_p, c.POINTER(c.c_uint32), c.POINTER(c.c_void_p), c.c_void_p]
    lib.SecKeychainFindGenericPassword.restype = c.c_int32
    status = lib.SecKeychainFindGenericPassword(None, len(SERVICE), SERVICE, len(ACCOUNT), ACCOUNT, c.byref(size), c.byref(ptr), None)
    if status == -25300:
        raise KeychainMissing("钥匙串中没有此恢复密钥")
    if status != 0:
        raise RuntimeError(f"钥匙串读取失败（{status}）")
    try:
        return base64.b64decode(c.string_at(ptr, size.value), validate=True)
    finally:
        lib.SecKeychainItemFreeContent(None, ptr)


def decrypt_stream(manifest, key, open_part, out=None):
    if manifest["format"] != 1 or manifest["cipher"] != "AES-256-GCM" or len(key) != 32:
        raise ValueError("格式或密钥长度无效")
    backup_id = manifest["id"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", backup_id):
        raise ValueError("无效的备份标识")
    nonce, tag = bytes.fromhex(manifest["nonce"]), bytes.fromhex(manifest["tag"])
    decryptor = Cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
    decryptor.authenticate_additional_data(("LumenDEX vault v1/" + backup_id).encode())
    content_digest = hashlib.sha256()
    byte_count = 0
    for i, part in enumerate(manifest["parts"], 1):
        filename = f"payload.{i:04d}"
        if part["file"] != filename:
            raise ValueError("备份分卷顺序错误")
        digest = hashlib.sha256()
        size = 0
        with open_part(filename) as f:
            for block in iter(lambda: f.read(CHUNK), b""):
                digest.update(block)
                size += len(block)
                clear = decryptor.update(block)
                byte_count += len(clear)
                content_digest.update(clear)
                if out is not None:
                    out.write(clear)
        if size != part["bytes"] or digest.hexdigest() != part["sha256"]:
            raise ValueError("分卷校验失败 " + filename)
    decryptor.finalize()
    return byte_count, content_digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="恢复或校验 LumenDEX 加密备份")
    parser.add_argument("backup", type=Path, help="含 manifest.json 的备份目录")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path, help="输出到新的 ZIP 文件")
    action.add_argument("--verify-only", action="store_true", help="仅校验，不生成解密文件")
    parser.add_argument("--prompt-key", action="store_true", help="手动输入 Base64 恢复密钥")
    args = parser.parse_args()
    if args.prompt_key or sys.platform != "darwin":
        key = base64.b64decode(getpass.getpass("Base64 恢复密钥（输入不可见）: ").strip(), validate=True)
    else:
        key = keychain_key()
    manifest = json.loads((args.backup / "manifest.json").read_text(encoding="utf8"))
    def open_part(name):
        return (args.backup / name).open("rb")
    if args.output:
        target = args.output.absolute()
        if target.exists():
            parser.error("输出已存在，请指定新路径")
        fd, partial = tempfile.mkstemp(dir=target.parent, prefix=".lumendex-restore-")
        try:
            with os.fdopen(fd, "wb") as f:
                count, digest = decrypt_stream(manifest, key, open_part, f)
                f.flush()
                os.fsync(f.fileno())
            os.link(partial, target)
        finally:
            os.unlink(partial)
    else:
        count, digest = decrypt_stream(manifest, key, open_part)
    print(f"校验通过，{count} 字节，SHA-256 {digest}")


if __name__ == "__main__":
    main()
