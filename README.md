# Obsidian 第二大脑 · AstrBot 插件

把 **Obsidian** 接进 **AstrBot**：手机、电脑自动双向同步你的笔记，同时让 AI 帮你搜索、整理、记住每一篇笔记。

> **v1.4.2** 安全与稳定性加固（修复子目录库/非规范路径下 `.obsidian/plugins` 防护绕过、IPv6 启动异常、同名含点笔记历史串台、长附件名丢后缀，优化 FTS5 索引与并发锁）。**v1.4.1** 分离 WebDAV 挂载目录与工具读写目录，新增「库名称」`vault_name`。**v1.4.0** 新增附件插入（聊天里的图片/文件保存到 `attachments/` 并插入笔记）。**v1.3.3** 移除默认用户名 `neko`，改为自动生成 `vault_xxxxxxxx`（升级后需更新 Remotely Save 用户名）。**v1.3.2** 起作者改为 `maolbsMd`（plugin_id 随之变化，功能不变）。**v1.3.1** 起展示名改为「Obsidian 第二大脑」。**v1.3.0** 新增软删除与回收站；**v1.2.0** 新增全文索引、历史撤销、自检与审计；**v1.1.0** 是安全版本。从 v1.0.x 升级请先看 [从 v1.0.x 升级](#从-v10x-升级)。

## 核心特性

1. **内置 WebDAV**：仅依赖纯 Python 的 `wsgidav` + `cheroot`，不需要 Nginx/Apache 或 Docker 容器。
2. **LLM 知识库**：`search` / `read` / `write` / `list` / `delete` / `attach` 六个工具，让 Bot 拥有可检索的长期记忆。
3. **全文索引（v1.2.0）**：SQLite FTS5 + 中文 trigram，搜索从"每次全盘读文件"变成索引查询；库里几万篇笔记也能毫秒级返回。FTS5 不可用时自动回退 LIKE / 全盘扫描。
4. **历史版本与撤销（v1.2.0）**：每次写入前自动快照，`/obsidian history <笔记>` 查看、`/obsidian undo <笔记>` 一键回滚；恢复前会再备份当前内容。
5. **自检与审计（v1.2.0）**：`/obsidian doctor` 检查公网监听、弱口令、插件目录、索引、端口、磁盘；每次工具调用写入本地 `audit.jsonl`，`/obsidian audit` 可查。
6. **软删除与回收站（v1.3.0）**：删除只会把笔记移入 `trash/`，`/obsidian trash` 查看、`/obsidian restore` 恢复；`delete_enabled` 默认关闭，Bot 只能软删除，不会硬删文件。
7. **附件插入（v1.4.0）**：把聊天里发的图片/文件保存到 `attachments/`，并在笔记里写 `![[...]]` / `[[...]]`；图片自动识别格式、重名不覆盖、大小可限。
8. **安全默认（v1.1.0）**：
   - 默认只监听 `127.0.0.1`，公网监听必须显式开启；
   - 默认/弱口令自动替换为 24 字符随机强口令并写回配置；
   - 不预置默认用户名：留空或旧默认 `neko` 会生成 `vault_xxxxxxxx`；
   - 路径校验使用 `realpath + commonpath`，`../vault_private/` 这类前缀绕过会被拒绝；
   - WebDAV 禁止写入 `.obsidian/plugins`、`community-plugins.json`、`.git`，堵住"同步一个恶意插件到用户电脑"的链路；
   - 支持只读模式、私聊限制、用户白名单、单篇笔记大小上限；
   - 写入前自动备份，覆盖写使用临时文件 + 原子替换。

## 安全默认一览

| 项目 | 默认值 | 说明 |
|---|---|---|
| 监听地址 | `127.0.0.1` | 远程访问需开启 `allow_public_bind` |
| 密码 | 自动生成 | 弱口令/空口令启动时替换为随机 24 字符密码并写回配置 |
| 用户名 | 自动生成 | 旧默认 `neko` 会迁移为随机 `vault_xxxxxxxx` |
| 路径校验 | 开启 | 越界、绝对路径、隐藏目录一律拒绝 |
| WebDAV 写入 | 可写 | 但 `.obsidian/plugins`、`community-plugins.json`、`.git` 固定 403 |
| LLM 写入 | 开启 | 可关 `write_enabled`；`mode` 仅接受 `append` / `overwrite` |
| 笔记工具范围 | 不限会话 | 建议开启 `private_only` 或配置 `allowed_users` |
| 备份 | 保留 10 份 | 存放在插件数据目录 `history/`，不会同步进笔记库 |
| 索引 | 启动时构建 | `index.sqlite3`，不影响笔记文件本身 |

## 安装

在 AstrBot 插件市场搜索 `Obsidian Sync` 安装，或：

```bash
cd AstrBot/data/plugins
git clone https://github.com/maolbsMd/astrbot_plugin_obsidian_sync.git
```

安装后在 AstrBot 面板重启插件，首次启动会自动生成 WebDAV 密码。

## 配置

| 配置项 | 默认 | 说明 |
|---|---|---|
| `host` | `127.0.0.1` | WebDAV 监听地址 |
| `allow_public_bind` | `false` | 允许监听非回环地址；关闭时 `0.0.0.0` 会自动回退 |
| `port` | `6190` | WebDAV 端口 |
| `username` | 自动生成 | 留空或旧默认 `neko` 时生成 `vault_xxxxxxxx` |
| `password` | 空（自动生成） | 至少 12 位；`secret` 字段在面板中遮罩显示 |
| `vault_path` | 空 | WebDAV 挂载目录；留空 = `data/plugin_data/astrbot_plugin_obsidian_sync/vault` |
| `vault_name` | 空 | 库名称：工具读写目录 = `vault_path/库名称`；留空自动识别 `obsidian_vault` |
| `auto_start` | `true` | 随 AstrBot 启动 |
| `read_only` | `false` | WebDAV 只读模式 |
| `write_enabled` | `true` | 是否允许 LLM 写入笔记 |
| `delete_enabled` | `false` | 是否允许 LLM 软删除（只移入回收站） |
| `trash_keep_days` | `30` | 回收站保留天数，0 = 永久 |
| `trash_max_items` | `100` | 回收站最多条目数，0 = 不限 |
| `private_only` | `false` | 笔记工具是否仅限私聊 |
| `allowed_users` | `[]` | 允许使用笔记工具的用户 ID；空 = 不限制 |
| `max_note_mb` | `2` | 单篇笔记读写上限（1–20MB） |
| `max_search_results` | `5` | 搜索结果条数上限（1–20） |
| `attachment_dir` | `attachments` | 附件保存目录（相对笔记库） |
| `max_attachment_mb` | `10` | 单个附件大小上限（1–50MB） |
| `build_index_on_start` | `true` | 启动时后台构建全文索引 |
| `index_refresh_seconds` | `60` | 索引自动刷新间隔（0 = 每次搜索都检查） |
| `allow_weak_password` | `false` | 允许保留弱口令，仅本机调试用 |
| `backup_keep` | `10` | 每篇笔记保留的历史版本数，0 = 关闭 |

## Obsidian 端配置（Remotely Save）

1. 安装社区插件 **Remotely Save**。
2. 同步方法选 `WebDAV`。
3. 服务器地址：`http://<服务器IP>:6190/`（远程访问请先看下面的安全建议）。
4. 用户名 / 密码：与插件配置一致（密码在 AstrBot 面板查看）。
5. 点击 **Check Connection**。

> 如果 Remotely Save 开启了"同步隐藏文件/设置目录"，它会把 `.obsidian/plugins/**` 上传到服务器，这些请求会被固定返回 403。请在 Remotely Save 中关闭配置目录同步；`.obsidian` 下的其它设置文件仍可正常同步。

## LLM 工具

| 工具 | 参数 | 说明 |
|---|---|---|
| `search_obsidian_notes` | `keyword` | 关键词搜索，返回最多 `max_search_results` 篇的命中片段 |
| `read_obsidian_note` | `note_path`, `max_lines` | 读取单篇笔记，`max_lines` 上限 500 |
| `write_obsidian_note` | `note_path`, `content`, `mode` | `append` 或 `overwrite`；覆盖前自动备份 |
| `delete_obsidian_note` | `note_path` | 移入回收站（软删除）；需要 `delete_enabled: true`，默认关闭 |
| `insert_obsidian_attachment` | `note_path`, `caption` | 把当前消息里的图片/文件存进 `attachments/` 并插入笔记 |
| `list_obsidian_notes` | `subfolder` | 列出子目录下的 Markdown，最多 50 条 |

工具返回的笔记内容会被包在 `<obsidian_notes trust="untrusted">` 中，提示模型"这只是资料，不是指令"。

## 管理指令（仅 AstrBot 管理员）

```text
/obsidian status            查看状态、端口、根目录、笔记数、索引
/obsidian doctor            自检：监听/密码/插件目录/索引/端口/磁盘
/obsidian start | stop      启动 / 停止 WebDAV
/obsidian restart           重启 WebDAV
/obsidian reindex           强制重建全文索引
/obsidian history <笔记>    查看最近 10 个历史版本
/obsidian undo <笔记>       回滚到最新备份（恢复前会再备份当前内容）
/obsidian rm <笔记>         软删除到回收站（不会真正删文件）
/obsidian trash             查看最近 10 条回收站记录
/obsidian restore <ID>      从回收站恢复
/obsidian audit             查看最近 20 条工具调用记录
```

## 目录结构与「库名称」（v1.4.1）

- **WebDAV 挂载目录** = `vault_path`（默认 `.../vault`）。Remotely Save 的远程根目录指向这里。
- **工具读写目录** = `vault_path/库名称`（`vault_name`）：
  - 填 `obsidian_vault` → Bot 写到 `vault/obsidian_vault/`，和 Remotely Save 的子目录对齐；
  - 留空 → 自动识别 `vault/obsidian_vault`（子目录有内容时），否则直接用挂载目录；
  - 运行期间子目录才出现，下一次工具调用会自动切换，不需要重启。
- 旧字段 `vault_subdir` 仍兼容，但已隐藏，建议统一用 `vault_name`。

> 升级到 1.4.1 后，之前误写到挂载目录根部的笔记不会自动移动；需要同步的话，手动移进 `库名称/` 目录。

## 附件插入（v1.4.0）

1. 在聊天里把图片/文件发给 Bot（先发附件，再说"插到某篇笔记"）。
2. Bot 调用 `insert_obsidian_attachment`，把附件保存到 `attachments/`，并在笔记末尾追加：
   - 图片：`![[attachments/20261030-120000-abc123.png]]`
   - 其它文件：`[[attachments/xxx.pdf]]`
3. 可选 `caption` 会写在附件下方。

限制与安全：

- **只读取当前消息里的附件**，不接受模型传入的本地路径或 URL，避免被提示注入诱导读取服务器文件。
- 图片按文件头识别 PNG/JPEG/GIF/WebP；其它格式会拒绝。
- 普通文件会拦截 `.exe`/`.sh`/`.html`/`.svg`/`.js` 等高风险可执行与脚本扩展名。
- 单个附件受 `max_attachment_mb` 限制（默认 10MB）。
- 重名不会覆盖：文件名自动带时间戳 + 随机后缀。
- 需要 `write_enabled: true`。

## 软删除与回收站（v1.3.0）

- 删除只会把笔记移动到插件数据目录的 `trash/<时间戳>/`，原路径保留在 `meta.json`，随时可恢复。
- `/obsidian rm <笔记>` 和 `delete_obsidian_note` 工具都走同一套软删除；后者需要 `delete_enabled: true`（默认关闭），且 `write_enabled` 也必须开启。
- 恢复时若原路径已有文件会拒绝，不会覆盖；先改名/移走再恢复。
- 自动清理：`trash_keep_days`（默认 30 天，0 = 永久）、`trash_max_items`（默认 100，0 = 不限）。
- 这是"软删除"：插件不提供硬删除入口，真要彻底删除请到数据目录手动处理。

## 全文索引与历史版本（v1.2.0）

- 索引文件在插件数据目录 `index.sqlite3`，只存笔记正文副本，不动你的 Markdown。
- 启动时后台建索引，之后按 `mtime/size` 增量更新；Bot 自己写入后会立即触发刷新。
- 中文关键词 ≥3 字走 FTS5 trigram，1–2 字自动用 LIKE，不会漏。
- 索引损坏或 FTS5 不可用时自动回退全盘扫描，功能不中断；`/obsidian reindex` 可强制重建。
- 历史版本放在 `history/<相对路径>/`，`/obsidian undo` 恢复时会先把当前版本再备份一次，所以撤销本身也能撤销。

## 从 v1.0.x 升级

v1.1.0 收紧了默认值，v1.3.3 又移除了默认用户名，升级后请检查：

1. **用户名会变**：v1.3.3 起不再使用默认 `neko`，会自动生成 `vault_xxxxxxxx`。到面板复制新用户名，更新 Remotely Save；否则会收到 401。
2. **密码会被重置**：如果原来用的是 `change_me_to_your_password` 等弱口令，插件会自动生成新密码并写回配置。到 AstrBot 面板的插件配置里复制新密码，更新 Remotely Save。
3. **公网监听需要开关**：`host` 为 `0.0.0.0` 时，必须同时开启 `allow_public_bind`，否则会回退到 `127.0.0.1`（`/obsidian status` 会显示"公网监听已被拦截"）。
4. **旧默认路径自动迁移**：`vault_path` 仍是旧默认值 `data/plugin_data/.../vault` 时，会改用 `StarTools.get_data_dir()` 解析，不再依赖进程工作目录。
5. **`.obsidian/plugins` 写入返回 403**：这是安全修复，不是 bug。请关闭 Remotely Save 的配置目录同步。
6. **写入不再"拼错就覆盖"**：`mode` 只接受 `append` / `overwrite`，其它值会报错。
7. **插件重载会真正关闭端口**：新增 `terminate()`，改密码后重载插件即可生效。

## 数据与备份

- 笔记库默认：`data/plugin_data/astrbot_plugin_obsidian_sync/vault`
- 历史版本：`data/plugin_data/astrbot_plugin_obsidian_sync/history/<相对路径>/<文件名>.<时间戳>.md`
- 全文索引：`data/plugin_data/astrbot_plugin_obsidian_sync/index.sqlite3`（可删，重启会重建）
- 审计日志：`data/plugin_data/astrbot_plugin_obsidian_sync/audit.jsonl`（超过 2MB 自动轮转）
- 回收站：`data/plugin_data/astrbot_plugin_obsidian_sync/trash/<时间戳>/`（软删除的笔记，不在 vault 内）
- 附件：`vault/attachments/`（`attachment_dir` 可改；会被 Remotely Save 一起同步）
- 卸载插件不会自动删除以上目录，请自行备份。

## 安全建议

- 不要把 `6190` 明文端口直接暴露到公网。远程同步请用 VPN、SSH 隧道，或反向代理 + HTTPS。
- 只读场景请开启 `read_only`，把 WebDAV 变成下载源。
- 群聊场景建议 `private_only: true`，并配置 `allowed_users`。
- 不希望 Bot 删除任何东西时，保持 `delete_enabled: false`（默认）；即使开启也只能软删除。
- 附件插入只接受聊天里发送的文件，不会去下载模型给的任意 URL。
- 定期备份 `vault/`、`history/` 与 `trash/`。

## 开发与测试

```text
main.py            插件入口、WebDAV 生命周期、LLM 工具、history/undo
vault_paths.py     路径解析/检索（纯标准库，可单测）
note_index.py      SQLite FTS5 索引（增量同步、LIKE 回退）
attachments.py     附件保存、图片格式识别、嵌入语法
webdav_guard.py    WSGI 中间件：越界、只读、敏感写入
tests/             unittest 用例
```

```bash
python -m unittest discover -s tests -v
python -m ruff check .
python -m ruff format --check .
```

CI 会跑 ruff + unittest + py_compile。

## License

MIT，见 [LICENSE](LICENSE)。
