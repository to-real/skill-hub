# Skill Hub

> 本地技能管理中心 - 扫描、安装、更新、卸载、搜索你电脑上所有的 AI Skills

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)

## About

Skill Hub 是一个专为 [Claude Code](https://github.com/anthropics/claude-code) 设计的本地技能管理工具。它帮助你管理电脑上所有的 AI Skills，无论它们存储在哪里。

### Features

- **扫描发现** - 自动扫描所有 SKILL.md 文件，发现本地技能
- **分类管理** - 区分 GitHub 技能和本地创建的技能
- **更新检查** - 检查 GitHub 技能是否有更新
- **批量操作** - 批量更新、批量删除
- **备份恢复** - 导出/导入技能列表
- **格式验证** - 验证 SKILL.md 格式
- **环境诊断** - 检查 Python、Git 环境
- **打包分发** - 打包为 .skill 文件 (tar.gz 格式)

## Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/to-real/skill-hub.git
   ```

2. Copy to your Claude Code skills directory:
   ```bash
   # Linux/Mac
   cp -r skill-hub ~/.claude/skills/

   # Windows
   xcopy skill-hub C:\Users\YourUsername\.claude\skills\skill-hub /E /I
   ```

3. Restart Claude Code

## Usage

### Basic Commands

```bash
# Scan all Skills on your computer
/skill-hub scan

# List registered Skills
/skill-hub list

# Search Skills
/skill-hub search <keyword>

# View Skill details
/skill-hub info <skill-name>
```

### GitHub Skills Management

```bash
# Install Skill from GitHub
/skill-hub install https://github.com/user/repo
/skill-hub install user/repo

# Check for updates
/skill-hub check

# Update specific Skill
/skill-hub update <skill-name>

# Update all GitHub Skills
/skill-hub update --all
```

### Management Operations

```bash
# Remove Skill (with confirmation)
/skill-hub remove <skill-name>

# Add scan path
/skill-hub add-path <directory>

# Clean invalid/broken entries
/skill-hub clean

# Environment diagnostics
/skill-hub doctor
```

### Backup & Restore

```bash
# Export skills list
/skill-hub export --output ~/backup/skills.json

# Import skills list
/skill-hub import ~/backup/skills.json
```

### Packaging

```bash
# Pack skill as .skill file
/skill-hub pack <skill-name> --output my-skill.skill

# Unpack .skill file
/skill-hub unpack my-skill.skill --output ~/skills/
```

## Data Storage

- **Index file**: `~/.claude/skills/skill-hub/data/index.json`
- **Backup**: `~/.claude/skills/skill-hub/data/skills_backup_TIMESTAMP.json`

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Acknowledgments

Design inspired by [Khazix-Skills](https://github.com/KKKKhazix/Khazix-Skills)
