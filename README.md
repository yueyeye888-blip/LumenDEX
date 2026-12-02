# LumenDEX 加密备份

本仓库用于链上监控服务的灾备。所有归档内容使用 AES-256-GCM 在原机加密，按最多 24 MiB 分卷。仓库保存密文和恢复工具，恢复密钥单独保管。

| 目录 | 备份内容 |
| --- | --- |
| `backups/release-20261202` | 12 月 2 日发布到服务器的应用更新 ZIP。用于恢复该次更新的发布文件。运行时配置和实时数据库需使用服务器快照。 |

## 恢复

1. 下载本仓库，保留目标备份目录下的全部分卷与 `manifest.json`。
2. 准备 Python 3 以及 Python 包 `cryptography`。可在独立虚拟环境运行 `python -m pip install cryptography`。
3. 在制作备份的 Mac 上，使用下列命令校验并恢复发布包。输出路径必须是一个新文件。

```sh
python3 restore_backup.py backups/release-20261202 --verify-only
python3 restore_backup.py backups/release-20261202 --output restored-release.zip
```

在其他电脑上，使用 `--prompt-key` 并在隐藏输入提示下提供 Base64 格式的恢复密钥。原 Mac 的登录钥匙串中可搜索项目名 `LumenDEX encrypted backup recovery`，账户为 `yueyeye888-blip/LumenDEX`。持有人可以通过“钥匙串访问”核对并另行离线保管该密钥。拿到密钥与仓库副本的人可读取备份全部内容。

恢复程序逐卷检查 SHA-256，并在完整的 AES-GCM 认证通过后生成 ZIP。建议在独立、访问受限的目录中恢复，先验证完整性，再根据维护安排切换服务。
