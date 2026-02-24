# Skill Hub

[English](#english) | [简体中文](#中文)

---

<a name="english"></a>
## English

**Skill Hub** is a powerful local management center for AI Skills. It allows you to scan, install, update, remove, and search all skills on your computer, whether they are hosted on GitHub or created locally.

### 🌟 Features

- **🔍 Auto Discovery** - Automatically scans and discovers all `SKILL.md` files across your system
- **🌐 GitHub Integration** - Install skills directly from GitHub repositories (supports `user/repo` or full URLs)
- **🔄 Update Management** - Check and update GitHub-based skills individually or in bulk
- **📦 Backup & Restore** - Export and import your skill registry for easy backup or migration
- **🛡️ Validation** - Verify `SKILL.md` file formats and diagnose environment issues
- **📦 Packaging** - Distribute skills easily via `.skill` files (tar.gz format)
- **🧰 Diagnostics** - Check Python and Git environment
- **Zero Dependencies** - Built with Python standard library only

### 🚀 Installation

1. **Download or clone** this repository
2. **Place in skills directory**: `~/.claude/skills/` (or your configured skills path)
3. **Restart** your AI environment

### 💻 Usage

#### Basic Commands

```bash
# Scan all default directories for skills
/skill-hub scan

# List all registered skills
/skill-hub list

# Search for a skill
/skill-hub search <keyword>

# View skill details
/skill-hub info <skill-name>

# View configuration
/skill-hub config
```

#### GitHub Skills Management

```bash
# Install from GitHub (supports various URL formats)
/skill-hub install https://github.com/user/repo
/skill-hub install user/repo
/skill-hub install user/repo --target ~/skills/

# Check for updates
/skill-hub check

# Update a specific skill
/skill-hub update <skill-name>

# Update all GitHub skills
/skill-hub update --all
```

#### Management Operations

```bash
# Remove a skill (with confirmation)
/skill-hub remove <skill-name>

# Force remove without confirmation
/skill-hub remove <skill-name> --force

# Add directory to scan paths
/skill-hub add-path <directory>

# Clean invalid/broken entries
/skill-hub clean --force

# Run environment diagnostics
/skill-hub doctor
```

#### Backup & Distribution

```bash
# Export skills list
/skill-hub export --output ~/backup/skills.json

# Import skills list
/skill-hub import ~/backup/skills.json --replace

# Validate a SKILL.md file
/skill-hub validate --file ~/skills/my-skill/SKILL.md

# Pack a skill into .skill file
/skill-hub pack <skill-name> --output my-skill.skill

# Unpack a .skill file
/skill-hub unpack my-skill.skill --output ~/skills/
```

### 📋 Requirements

- **Python 3.6+**
- **Git** (required for GitHub operations)

### 📄 License

MIT License

---

<a name="中文"></a>
## 简体中文

**Skill Hub** 是一个强大的本地 AI 技能管理中心。它允许你扫描、安装、更新、卸载和搜索电脑上的所有技能，无论是托管在 GitHub 上还是本地创建的，均可统一管理。

### 🌟 功能特性

- **🔍 自动发现** - 自动扫描并发现系统上所有的 `SKILL.md` 文件
- **🌐 GitHub 集成** - 直接从 GitHub 仓库安装技能（支持 `user/repo` 或完整 URL）
- **🔄 更新管理** - 单独或批量检查并更新 GitHub 技能
- **📦 备份与恢复** - 导出和导入技能注册表，便于备份或迁移
- **🛡️ 格式验证** - 验证 `SKILL.md` 文件格式并诊断环境问题
- **📦 打包分发** - 通过 `.skill` 文件 (tar.gz 格式) 轻松分发技能
- **🧰 环境诊断** - 检查 Python 和 Git 环境
- **零依赖** - 仅使用 Python 标准库构建

### 🚀 安装

1. **下载或克隆** 此仓库
2. **放置到技能目录**：`~/.claude/skills/`（或你配置的技能路径）
3. **重启** AI 环境

### 💻 使用方式

#### 基础命令

```bash
# 扫描所有默认目录中的技能
/skill-hub scan

# 列出所有已注册的技能
/skill-hub list

# 搜索技能
/skill-hub search <keyword>

# 查看技能详情
/skill-hub info <skill-name>

# 查看配置
/skill-hub config
```

#### GitHub 技能管理

```bash
# 从 GitHub 安装（支持多种 URL 格式）
/skill-hub install https://github.com/user/repo
/skill-hub install user/repo
/skill-hub install user/repo --target ~/skills/

# 检查更新
/skill-hub check

# 更新指定技能
/skill-hub update <skill-name>

# 更新所有 GitHub 技能
/skill-hub update --all
```

#### 管理操作

```bash
# 删除技能（含确认提示）
/skill-hub remove <skill-name>

# 强制删除（不提示确认）
/skill-hub remove <skill-name> --force

# 添加目录到扫描路径
/skill-hub add-path <directory>

# 清理无效/损坏的条目
/skill-hub clean --force

# 运行环境诊断
/skill-hub doctor
```

#### 备份与分发

```bash
# 导出技能列表
/skill-hub export --output ~/backup/skills.json

# 导入技能列表
/skill-hub import ~/backup/skills.json --replace

# 验证 SKILL.md 文件
/skill-hub validate --file ~/skills/my-skill/SKILL.md

# 将技能打包为 .skill 文件
/skill-hub pack <skill-name> --output my-skill.skill

# 解包 .skill 文件
/skill-hub unpack my-skill.skill --output ~/skills/
```

### 📋 环境要求

- **Python 3.6+**
- **Git**（GitHub 操作必需）

### 📄 许可证

MIT License
