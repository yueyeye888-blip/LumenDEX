# LumenDEX 加密备份

本仓库用于链上监控服务的灾备。所有归档内容使用 AES-256-GCM 在原机加密，按最多 24 MiB 分卷。仓库保存密文和恢复工具，恢复密钥单独保管。

| 目录 | 备份内容 |
| --- | --- |
| `backups/release-20261203` | 12 月 3 日发布到服务器的应用更新 ZIP（含多节点 RPC 故障转移池、全局限流与 429 冷却、Multicall3 批量余额查询、共享区块头/totalSupply 缓存、前端错误状态修复与 RPC 健康面板，线上版本 `E43C24FC7C526ACB422529A3`）。 |
| `backups/release-20261202` | 12 月 2 日发布到服务器的应用更新 ZIP。用于恢复该次更新的发布文件。运行时配置和实时数据库需使用服务器快照。 |
| `backups/server-20261202` | 同日从运行中服务器获取的应用、运行配置、数据库和任务定义快照。 |
| `backups/prior-releases-20261202` | 服务器上的六个未启用历史版本目录，保留原有目录层级与文件内容。 |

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


## 从服务器快照恢复

在独立恢复主机的受限目录解密快照。已存在的文件请另存，确保输出路径是新的。

```sh
python3 restore_backup.py backups/server-20261202 --verify-only
python3 restore_backup.py backups/server-20261202 --output restored-server.zip
```

归档中的清单记录恢复需要的原始路径、任务定义和数据库校验信息。先按清单检查文件，再把运行文件和配置放入恢复环境。在独立目录打开数据库副本，运行 `PRAGMA integrity_check;` 并对照清单核对记录数。确认配置文件和私密资产仅授权运行账户可读。检查任务定义中的运行身份、执行路径和参数，在切换时按恢复环境的身份授权导入。

试恢复期间先隔离定时任务、数据采集和外部推送。正式接管前确认原实例已经按维护计划退出，避免两个实例同时采集和发送通知。此快照用于恢复监控服务；操作系统、网络和域名配置需要由目标环境提供。

## 恢复历史版本目录

```sh
python3 restore_backup.py backups/prior-releases-20261202 --verify-only
python3 restore_backup.py backups/prior-releases-20261202 --output restored-prior-releases.zip
```

将历史归档解压至独立暂存目录，以便查阅过往版本或准备回滚。当前运行服务的状态、配置和数据库位于上表的服务器快照中。
