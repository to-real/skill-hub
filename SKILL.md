---
name: skill-hub
description: 本地技能管理中心 - 扫描、安装、更新、卸载、搜索你电脑上所有的 Skills。支持 GitHub 技能和本地创建的技能。

# 技能元数据
tags: [manager, skills, utility]
version: 0.3.0

# 调用方式
argument-hint: "<command> [args]"

# 执行环境
allowed-tools: Read, Bash, Glob, Write
---

# Skill Hub - 本地技能管理器

## 功能概述

Skill Hub 帮助你管理电脑上所有的 AI Skills，无论它们存储在哪里。

### 核心功能

- **扫描发现** - 自动扫描所有 SKILL.md 文件，发现本地技能
- **分类管理** - 区分 GitHub 技能和本地创建的技能
- **更新检查** - 检查 GitHub 技能是否有更新
- **批量操作** - 批量更新、批量删除
- **备份恢复** - 导出/导入技能列表
- **格式验证** - 验证 SKILL.md 格式
- **环境诊断** - 检查 Python、Git 环境
- **打包分发** - 打包为 .skill 文件 (tar.gz 格式)

---

## 使用方式

### 基础命令

```bash
# 扫描本地所有 Skills
/skill-hub scan

# 列出已注册的 Skills
/skill-hub list

# 搜索 Skills
/skill-hub search <keyword>

# 查看 Skill 详情
/skill-hub info <skill-name>

# 查看配置
/skill-hub config
```

### GitHub 技能管理

```bash
# 从 GitHub 安装 Skill（支持多种 URL 格式）
/skill-hub install https://github.com/user/repo
/skill-hub install user/repo
/skill-hub install https://github.com/user/repo --target ~/skills/

# 检查 GitHub Skills 更新
/skill-hub check

# 更新指定 Skill
/skill-hub update <skill-name>

# 更新所有 GitHub Skills
/skill-hub update --all
/skill-hub update -a
```

### 管理操作

```bash
# 删除 Skill（会提示确认）
/skill-hub remove <skill-name>

# 强制删除（不提示确认）
/skill-hub remove <skill-name> --force
/skill-hub remove <skill-name> -f

# 添加扫描路径
/skill-hub add-path <directory>

# 清理无效/损坏的技能条目
/skill-hub clean
/skill-hub clean --force    # 强制清理，不确认

# 环境诊断
/skill-hub doctor
```

### 备份与恢复

```bash
# 导出技能列表备份
/skill-hub export
/skill-hub export --output ~/backup/skills.json

# 导入技能列表
/skill-hub import ~/backup/skills.json
/skill-hub import ~/backup/skills.json --replace      # 替换已存在的条目
/skill-hub import ~/backup/skills.json --import-paths # 同时导入扫描路径配置
```

### 验证

```bash
# 验证所有已注册的 Skills
/skill-hub validate

# 验证指定的 SKILL.md 文件
/skill-hub validate --file ~/skills/my-skill/SKILL.md
```

### 打包与分发

```bash
# 打包技能为 .skill 文件
/skill-hub pack <skill-name>
/skill-hub pack <skill-name> --output my-skill.skill

# 解包 .skill 文件
/skill-hub unpack my-skill.skill
/skill-hub unpack my-skill.skill --output ~/skills/
/skill-hub unpack my-skill.skill --force    # 强制覆盖已存在的目录
```

### 扫描选项

```bash
# 扫描指定路径
/skill-hub scan --path ~/Documents/skills

# 深度扫描（递归所有子目录）
/skill-hub scan --deep

# 显示详细信息
/skill-hub scan -v

# 扫描但不更新索引
/skill-hub scan --no-index
```

---

## 数据说明

### 索引文件位置

`~/.claude/skills/skill-hub/data/index.json`

### 备份文件位置

默认导出到: `~/.claude/skills/skill-hub/data/skills_backup_TIMESTAMP.json`

### 扫描路径（默认）

**Windows 平台:**
- `C:/` - C 盘全盘扫描
- `D:/` - D 盘全盘扫描
- `E:/` - E 盘全盘扫描
- `~/` - 用户主目录

**非 Windows 平台:**
- `~/.claude/skills/` - Claude Code 用户技能目录
- `~/skills/` - 自定义技能目录
- `~/` - 用户主目录

可通过 `add-path` 添加更多路径

---

## 技能来源

- **GitHub Skills** - 从 GitHub 仓库克隆的技能，可追踪更新
- **Local Skills** - 本地创建的技能，无远程更新

---

## 实现说明

此 Skill 通过调用 `scripts/hub.py` 实现。请确保 Python 3.8+ 已安装。

## .skill 文件格式

`.skill` 文件是 tar.gz 格式的归档文件，包含技能的所有文件：

- `SKILL.md` - 技能定义文件（必需）
- 其他资源文件（可选）

这种格式便于技能的分发和共享。

## 设计参考

本设计参考了 [Khazix-Skills](https://github.com/KKKKhazix/Khazix-Skills) 的实现：

- **github_url** - GitHub 仓库 URL，用于追踪更新
- **github_hash** - 当前版本的 commit hash，用于检测更新
- 通过 `git ls-remote` 检查远程是否有新版本
- 更新后自动刷新 SKILL.md 中的 hash 值

## GitHub 元数据格式

安装的 Skill 会在 SKILL.md frontmatter 中自动注入：

```yaml
---
name: skill-name
description: ...
github_url: https://github.com/user/repo.git
github_hash: abc123def456...
---
```

这样 Skill Manager 就可以：
1. 检测该 Skill 是否来自 GitHub
2. 通过对比本地和远程 hash 检测更新
3. 更新后刷新 hash 记录
