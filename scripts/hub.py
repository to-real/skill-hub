#!/usr/bin/env python3
"""
Skill Hub - 本地技能管理器
单文件实现，零依赖（仅使用标准库）
"""

import os
import sys
import json
import glob
import argparse
import shutil
from pathlib import Path
from datetime import datetime
import re
import subprocess
import urllib.request
import urllib.error

# === 配置 ===

# Windows 平台默认扫描所有驱动器
if sys.platform == "win32":
    DEFAULT_SCAN_PATHS = [
        "C:/",
        "D:/",
        "E:/",
        "~/",
    ]
else:
    DEFAULT_SCAN_PATHS = [
        "~/.claude/skills/",
        "~/skills/",
        "~/",
    ]

INDEX_FILE = "~/.claude/skills/skill-hub/data/index.json"
INDEX_FILE = os.path.expanduser(INDEX_FILE)


# === YAML Frontmatter 解析 ===

def extract_frontmatter(content):
    """提取 YAML frontmatter"""
    match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not match:
        return {}

    frontmatter = {}
    for line in match.group(1).split('\n'):
        if ':' in line:
            key, value = line.split(':', 1)
            frontmatter[key.strip()] = value.strip()

    return frontmatter


# === 扫描功能 ===

def find_skill_files(scan_paths):
    """扫描所有 SKILL.md 文件"""
    found = []

    for base_path in scan_paths:
        base_path = os.path.expanduser(base_path)

        if not os.path.exists(base_path):
            continue

        # 递归查找所有 SKILL.md
        pattern = os.path.join(base_path, "**/SKILL.md")
        for sk_md_path in glob.glob(pattern, recursive=True):
            found.append(sk_md_path)

    return found


def parse_skill(sk_md_path):
    """解析 Skill 信息"""
    try:
        with open(sk_md_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return {
            "valid": False,
            "error": f"读取失败: {e}",
            "path": os.path.dirname(sk_md_path)
        }

    frontmatter = extract_frontmatter(content)
    skill_dir = os.path.dirname(sk_md_path)
    skill_name = os.path.basename(skill_dir)

    # 从 frontmatter 获取 name
    if "name" in frontmatter:
        skill_name = frontmatter["name"]

    # 判断来源
    github_url = frontmatter.get("github_url", "")
    source = "github" if github_url else "local"

    return {
        "name": skill_name,
        "path": skill_dir,
        "sk_md_path": sk_md_path,
        "description": frontmatter.get("description", ""),
        "github_url": github_url,
        "github_hash": frontmatter.get("github_hash", ""),
        "version": frontmatter.get("version", ""),
        "tags": frontmatter.get("tags", ""),
        "source": source,
        "valid": bool(frontmatter.get("name") and frontmatter.get("description"))
    }


def scan_skills(scan_paths=None, deep=False):
    """扫描所有 Skills"""
    if scan_paths is None:
        scan_paths = DEFAULT_SCAN_PATHS

    sk_md_files = find_skill_files(scan_paths)
    skills = [parse_skill(f) for f in sk_md_files]

    return skills


# === 索引管理 ===

def load_index():
    """加载索引"""
    if os.path.exists(INDEX_FILE):
        try:
            with open(INDEX_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass

    return {
        "scan_paths": DEFAULT_SCAN_PATHS,
        "skills": {},
        "last_scan": None
    }


def save_index(index):
    """保存索引"""
    os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)
    with open(INDEX_FILE, 'w', encoding='utf-8') as f:
        json.dump(index, f, indent=2, ensure_ascii=False)


def update_index(skills):
    """更新索引"""
    index = load_index()

    for skill in skills:
        if not skill.get("valid"):
            continue

        name = skill["name"]
        if name not in index["skills"]:
            index["skills"][name] = {
                "name": name,
                "path": skill["path"],
                "source": skill["source"],
                "registered_at": datetime.now().isoformat(),
                "last_seen": datetime.now().isoformat()
            }

        # 更新 GitHub 信息
        if skill["github_url"]:
            index["skills"][name]["github_url"] = skill["github_url"]
        if skill["github_hash"]:
            index["skills"][name]["github_hash"] = skill["github_hash"]

        index["skills"][name]["last_seen"] = datetime.now().isoformat()

    index["last_scan"] = datetime.now().isoformat()
    save_index(index)

    return index


# === GitHub 操作 ===

def get_github_commit_hash(repo_url):
    """获取 GitHub 仓库最新 commit hash"""
    # 提取 owner/repo
    match = re.search(r'github\.com/([^/]+)/([^/?]+)', repo_url)
    if not match:
        return None

    owner, repo = match.groups()
    repo = repo.replace('.git', '')

    try:
        result = subprocess.run(
            ['git', 'ls-remote', f'https://github.com/{owner}/{repo}.git', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            return result.stdout.split()[0]
    except:
        pass

    return None


def check_updates(skills):
    """检查 GitHub Skills 更新"""
    github_skills = [s for s in skills if s.get("github_url")]

    print(f"检查 {len(github_skills)} 个 GitHub Skills 的更新...\n")

    for skill in github_skills:
        remote_hash = get_github_commit_hash(skill["github_url"])
        local_hash = skill.get("github_hash", "")

        if remote_hash:
            if local_hash and remote_hash != local_hash:
                print(f"  [有更新] {skill['name']}")
                print(f"    本地: {local_hash[:8]}  远程: {remote_hash[:8]}")
            elif not local_hash:
                print(f"  [未知] {skill['name']} (无本地 hash)")
            else:
                print(f"  [已是最新] {skill['name']}")
        else:
            print(f"  [检查失败] {skill['name']}")


# === 输出格式化 ===

def print_skills(skills, show_all=False):
    """打印技能列表"""
    if not skills:
        print("未找到任何 Skills")
        return

    # 分类
    github_skills = [s for s in skills if s.get("source") == "github" and s.get("valid")]
    local_skills = [s for s in skills if s.get("source") == "local" and s.get("valid")]
    invalid = [s for s in skills if not s.get("valid")]

    print(f"\n{'='*60}")
    print(f"扫描结果: 共 {len(skills)} 个 Skills")
    print(f"{'='*60}\n")

    if github_skills:
        print(f"[GitHub] GitHub Skills ({len(github_skills)})")
        print("-" * 60)
        for s in github_skills:
            hash_short = s.get("github_hash", "")[:8] if s.get("github_hash") else "N/A"
            print(f"  [OK] {s['name']:<30} {hash_short}")
            if show_all and s.get("description"):
                print(f"    {s['description'][:60]}...")
        print()

    if local_skills:
        print(f"[Local] 本地 Skills ({len(local_skills)})")
        print("-" * 60)
        for s in local_skills:
            print(f"  [OK] {s['name']:<30} {s['path']}")
        print()

    if invalid:
        print(f"[!] 无效的 Skills ({len(invalid)})")
        print("-" * 60)
        for s in invalid:
            print(f"  [X] {s.get('path', 'unknown')}")
            if s.get("error"):
                print(f"    错误: {s['error']}")
        print()


def print_skill_info(skill):
    """打印技能详情"""
    print(f"\n{'='*60}")
    print(f"Skill: {skill.get('name', 'N/A')}")
    print(f"{'='*60}\n")
    print(f"描述:     {skill.get('description', 'N/A')}")
    print(f"路径:     {skill.get('path', 'N/A')}")
    print(f"来源:     {skill.get('source', 'N/A')}")
    print(f"版本:     {skill.get('version', 'N/A')}")

    if skill.get('github_url'):
        print(f"GitHub:   {skill['github_url']}")
        print(f"Hash:     {skill.get('github_hash', 'N/A')[:8] if skill.get('github_hash') else 'N/A'}")


# === 命令处理 ===

def cmd_scan(args):
    """扫描命令"""
    scan_paths = args.path if args.path else None

    if args.deep:
        # 深度扫描，递归所有子目录
        if scan_paths:
            scan_paths = [scan_paths]
    else:
        scan_paths = scan_paths or DEFAULT_SCAN_PATHS

    skills = scan_skills(scan_paths)

    # 更新索引
    if not args.no_index:
        update_index(skills)

    print_skills(skills, show_all=args.verbose)

    return skills


def cmd_list(args):
    """列表命令"""
    index = load_index()

    if not index.get("skills"):
        print("索引为空，请先运行: /skill-hub scan")
        return

    skills = list(index["skills"].values())

    print(f"\n已注册的 Skills ({len(skills)}):\n")
    print("-" * 60)

    for skill in skills:
        source_mark = "[GitHub]" if skill.get("github_url") else "[Local]"
        print(f"  {source_mark} {skill['name']:<30}")

    print()


def cmd_check(args):
    """检查更新"""
    index = load_index()

    # 从文件系统重新扫描，获取最新 hash
    scan_paths = index.get("scan_paths", DEFAULT_SCAN_PATHS)
    skills = scan_skills(scan_paths)

    check_updates(skills)


def cmd_info(args):
    """查看详情"""
    scan_paths = DEFAULT_SCAN_PATHS
    skills = scan_skills(scan_paths)

    for skill in skills:
        if skill.get("name") == args.name:
            print_skill_info(skill)
            return

    print(f"未找到 Skill: {args.name}")


def cmd_search(args):
    """搜索"""
    scan_paths = DEFAULT_SCAN_PATHS
    skills = scan_skills(scan_paths)

    keyword = args.keyword.lower()
    results = []

    for skill in skills:
        if not skill.get("valid"):
            continue

        # 搜索 name, description, tags
        if (keyword in skill.get("name", "").lower() or
            keyword in skill.get("description", "").lower() or
            keyword in skill.get("tags", "").lower()):
            results.append(skill)

    if results:
        print(f"\n找到 {len(results)} 个匹配 '{args.keyword}' 的 Skills:\n")
        for r in results:
            print(f"  [OK] {r['name']:<30}")
            print(f"    {r.get('description', 'N/A')[:70]}")
    else:
        print(f"\n未找到匹配 '{args.keyword}' 的 Skills")


def cmd_config(args):
    """查看配置"""
    index = load_index()

    print(f"\n{'='*60}")
    print(f"Skill Hub 配置")
    print(f"{'='*60}\n")

    print(f"索引文件: {INDEX_FILE}")
    print(f"\n默认扫描路径 (代码中):")
    for p in DEFAULT_SCAN_PATHS:
        print(f"  - {p}")

    print(f"\n索引中的扫描路径:")
    index_paths = index.get("scan_paths", [])
    if index_paths:
        for p in index_paths:
            print(f"  - {p}")
    else:
        print(f"  (使用默认路径)")

    print(f"\n最后扫描: {index.get('last_scan', '从未')}")
    print(f"已注册 Skills: {len(index.get('skills', {}))} 个")


# === P0 功能：install, update, remove, add-path ===

def parse_github_url(url):
    """解析 GitHub URL，返回 (owner, repo, clone_url)"""
    # 支持多种格式
    # https://github.com/owner/repo
    # https://github.com/owner/repo.git
    # git@github.com:owner/repo.git
    # owner/repo

    patterns = [
        r'github\.com/([^/]+)/([^/?]+)',  # HTTPS
        r':([^/]+)/([^/.]+)',             # SSH
        r'^([^/]+)/([^/]+)$'              # owner/repo 简写
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            owner, repo = match.groups()
            repo = repo.replace('.git', '')
            clone_url = f'https://github.com/{owner}/{repo}.git'
            return owner, repo, clone_url

    return None, None, None


def get_skill_name_from_repo(clone_url, target_dir):
    """从克隆的仓库中获取技能名称"""
    sk_md = os.path.join(target_dir, "SKILL.md")
    if os.path.exists(sk_md):
        with open(sk_md, 'r', encoding='utf-8') as f:
            content = f.read()
        frontmatter = extract_frontmatter(content)
        return frontmatter.get("name", os.path.basename(target_dir))
    return os.path.basename(target_dir)


def inject_github_metadata(sk_md_path, github_url, github_hash):
    """向 SKILL.md 注入 GitHub 元数据"""
    try:
        with open(sk_md_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查是否已有 github_url
        if 'github_url:' in content:
            return False

        # 在 frontmatter 后面添加
        lines = content.split('\n')
        insert_pos = 0

        # 找到 frontmatter 结束位置
        for i, line in enumerate(lines):
            if line.strip() == '---' and i > 0:
                insert_pos = i
                break

        # 插入 GitHub 信息
        github_lines = [
            f"github_url: {github_url}",
            f"github_hash: {github_hash}",
            ""
        ]

        new_lines = lines[:insert_pos] + github_lines + lines[insert_pos:]
        new_content = '\n'.join(new_lines)

        with open(sk_md_path, 'w', encoding='utf-8') as f:
            f.write(new_content)

        return True
    except:
        return False


def cmd_install(args):
    """从 GitHub 安装技能"""
    url = args.url
    target_dir = args.target if args.target else os.path.expanduser("~/.claude/skills/")

    owner, repo, clone_url = parse_github_url(url)
    if not owner or not repo:
        print(f"错误: 无效的 GitHub URL: {url}")
        return

    skill_dir = os.path.join(target_dir, repo)
    print(f"正在从 GitHub 安装 {owner}/{repo}...")
    print(f"目标目录: {skill_dir}")

    # 检查是否已存在
    if os.path.exists(skill_dir):
        response = input(f"目录已存在，是否覆盖？(y/N): ").strip().lower()
        if response != 'y':
            print("已取消")
            return
        shutil.rmtree(skill_dir)

    # 克隆仓库
    try:
        subprocess.run(
            ['git', 'clone', clone_url, skill_dir],
            check=True,
            capture_output=True
        )
        print(f"[OK] 克隆成功")
    except subprocess.CalledProcessError as e:
        print(f"[X] 克隆失败: {e}")
        return
    except FileNotFoundError:
        print("[X] 未找到 git 命令，请确保已安装 Git")
        return

    # 获取当前 commit hash
    try:
        result = subprocess.run(
            ['git', 'rev-parse', 'HEAD'],
            cwd=skill_dir,
            capture_output=True,
            text=True,
            check=True
        )
        commit_hash = result.stdout.strip()
    except:
        commit_hash = ""

    # 注入 GitHub 元数据到 SKILL.md
    sk_md = os.path.join(skill_dir, "SKILL.md")
    if os.path.exists(sk_md):
        if inject_github_metadata(sk_md, clone_url, commit_hash):
            print(f"[OK] 已注入 GitHub 元数据")

    # 获取技能名称
    skill_name = get_skill_name_from_repo(clone_url, skill_dir)
    print(f"\n安装成功!")
    print(f"  技能名称: {skill_name}")
    print(f"  本地路径: {skill_dir}")

    # 更新索引
    skills = scan_skills([target_dir])
    update_index(skills)


def get_skill_from_index_or_scan(skill_name):
    """从索引或扫描中获取技能信息"""
    # 先从索引查找
    index = load_index()
    if skill_name in index.get("skills", {}):
        index_skill = index["skills"][skill_name]
        skill_path = index_skill.get("path")

        # 验证路径是否存在
        if skill_path and os.path.exists(skill_path):
            sk_md = os.path.join(skill_path, "SKILL.md")
            if os.path.exists(sk_md):
                return parse_skill(sk_md)

    # 索引中没有，尝试扫描
    skills = scan_skills(DEFAULT_SCAN_PATHS)
    for s in skills:
        if s.get("name") == skill_name:
            return s

    return None


def update_skill(skill):
    """更新单个技能"""
    skill_path = skill.get("path")
    github_url = skill.get("github_url")

    if not skill_path or not github_url:
        return False

    print(f"更新: {skill['name']}")

    try:
        # git pull
        subprocess.run(
            ['git', 'pull'],
            cwd=skill_path,
            capture_output=True,
            check=True
        )

        # 获取新的 hash
        result = subprocess.run(
            ['git', 'rev-parse', 'HEAD'],
            cwd=skill_path,
            capture_output=True,
            text=True,
            check=True
        )
        new_hash = result.stdout.strip()

        # 更新 SKILL.md 中的 hash
        sk_md = os.path.join(skill_path, "SKILL.md")
        if os.path.exists(sk_md):
            with open(sk_md, 'r', encoding='utf-8') as f:
                content = f.read()
            content = re.sub(
                r'github_hash:.*',
                f'github_hash: {new_hash}',
                content
            )
            with open(sk_md, 'w', encoding='utf-8') as f:
                f.write(content)

        print(f"  [OK] 更新成功 (hash: {new_hash[:8]})")
        return True

    except subprocess.CalledProcessError as e:
        print(f"  [X] 更新失败: {e}")
    except Exception as e:
        print(f"  [X] 错误: {e}")

    return False


def cmd_update(args):
    """更新技能"""
    if args.all:
        # 更新所有 GitHub 技能
        # 先从索引获取所有 GitHub 技能
        index = load_index()
        index_github_skills = []

        for name, skill_data in index.get("skills", {}).items():
            if skill_data.get("github_url"):
                skill_path = skill_data.get("path")
                if skill_path and os.path.exists(skill_path):
                    sk_md = os.path.join(skill_path, "SKILL.md")
                    if os.path.exists(sk_md):
                        skill = parse_skill(sk_md)
                        if skill.get("source") == "github":
                            index_github_skills.append(skill)

        # 合并扫描结果（获取新发现的）
        skills = scan_skills(DEFAULT_SCAN_PATHS)
        scanned_github_skills = [s for s in skills if s.get("source") == "github" and s.get("valid")]

        # 去重（以索引为准）
        seen = set(s["name"] for s in index_github_skills)
        for s in scanned_github_skills:
            if s["name"] not in seen:
                index_github_skills.append(s)

        if not index_github_skills:
            print("没有找到可更新的 GitHub Skills")
            return

        print(f"将更新 {len(index_github_skills)} 个 GitHub Skills\n")

        for skill in index_github_skills:
            update_skill(skill)

    else:
        # 更新指定技能
        skill_name = args.name
        skill = get_skill_from_index_or_scan(skill_name)

        if not skill:
            print(f"未找到 Skill: {skill_name}")
            return

        if skill.get("source") != "github":
            print(f"'{skill_name}' 是本地技能，无法更新")
            return

        update_skill(skill)


def cmd_remove(args):
    """删除技能"""
    skill_name = args.name

    # 先从索引查找
    index = load_index()
    skill = None
    skill_path = None

    if skill_name in index.get("skills", {}):
        skill_path = index["skills"][skill_name].get("path")
        skill = {"name": skill_name, "path": skill_path}

        # 验证路径是否存在
        if skill_path and os.path.exists(skill_path):
            sk_md = os.path.join(skill_path, "SKILL.md")
            if os.path.exists(sk_md):
                skill = parse_skill(sk_md)

    if not skill:
        print(f"未找到 Skill: {skill_name}")
        return

    skill_path = skill.get("path")

    print(f"将删除 Skill: {skill_name}")
    print(f"路径: {skill_path}")

    if not args.force:
        response = input("确认删除？(y/N): ").strip().lower()
        if response != 'y':
            print("已取消")
            return

    try:
        if os.path.exists(skill_path):
            shutil.rmtree(skill_path)
            print(f"  [OK] 已删除: {skill_path}")
        else:
            print(f"  [!] 路径不存在，仅从索引中移除: {skill_path}")

        # 从索引中移除
        if skill_name in index.get("skills", {}):
            del index["skills"][skill_name]
            save_index(index)
            print(f"  [OK] 已从索引中移除")

    except Exception as e:
        print(f"  [!] 删除失败: {e}")


def cmd_add_path(args):
    """添加扫描路径"""
    path = args.path

    # 展开路径
    expanded_path = os.path.expanduser(path)

    # 检查路径是否存在
    if not os.path.exists(expanded_path):
        print(f"警告: 路径不存在: {expanded_path}")
        response = input("是否仍要添加？(y/N): ").strip().lower()
        if response != 'y':
            return

    # 更新索引
    index = load_index()

    if "scan_paths" not in index:
        index["scan_paths"] = DEFAULT_SCAN_PATHS.copy()

    # 检查是否已存在
    if path in index["scan_paths"]:
        print(f"路径已存在: {path}")
        return

    index["scan_paths"].append(path)
    save_index(index)

    print(f"[OK] 已添加扫描路径: {path}")
    print(f"\n当前扫描路径:")
    for p in index["scan_paths"]:
        print(f"  - {p}")


# === P1 功能：export, import, validate ===

def cmd_export(args):
    """导出技能列表备份"""
    index = load_index()

    # 确定输出文件
    if args.output:
        output_file = os.path.expanduser(args.output)
    else:
        # 默认导出到 data 目录，使用时间戳
        backup_dir = os.path.dirname(INDEX_FILE)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(backup_dir, f"skills_backup_{timestamp}.json")

    # 准备导出数据
    export_data = {
        "version": "1.0",
        "exported_at": datetime.now().isoformat(),
        "scan_paths": index.get("scan_paths", DEFAULT_SCAN_PATHS),
        "skills": {}
    }

    # 导出技能信息
    for name, skill_data in index.get("skills", {}).items():
        export_data["skills"][name] = {
            "name": skill_data.get("name"),
            "path": skill_data.get("path"),
            "source": skill_data.get("source", "local"),
            "github_url": skill_data.get("github_url", ""),
            "registered_at": skill_data.get("registered_at", ""),
        }

    # 写入文件
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        print(f"[OK] 导出成功: {output_file}")
        print(f"  共导出 {len(export_data['skills'])} 个技能")
    except Exception as e:
        print(f"[X] 导出失败: {e}")


def cmd_import(args):
    """导入技能列表"""
    input_file = os.path.expanduser(args.file)

    # 检查文件是否存在
    if not os.path.exists(input_file):
        print(f"[X] 文件不存在: {input_file}")
        return

    # 读取导入文件
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            import_data = json.load(f)
    except Exception as e:
        print(f"[X] 读取文件失败: {e}")
        return

    # 验证格式
    if "skills" not in import_data:
        print(f"[X] 无效的备份文件格式")
        return

    # 加载当前索引
    index = load_index()

    imported_count = 0
    skipped_count = 0

    print(f"\n导入来自: {import_data.get('exported_at', '未知')}")
    print(f"备份中的技能数: {len(import_data['skills'])}\n")

    # 导入技能
    for name, skill_data in import_data["skills"].items():
        if name in index["skills"]:
            if args.replace:
                # 替换现有条目
                index["skills"][name] = {
                    **skill_data,
                    "last_seen": datetime.now().isoformat(),
                    "imported_at": datetime.now().isoformat(),
                }
                imported_count += 1
                print(f"  [替换] {name}")
            else:
                skipped_count += 1
                print(f"  [跳过] {name} (已存在)")
        else:
            # 检查路径是否仍然存在
            skill_path = skill_data.get("path")
            if skill_path and os.path.exists(skill_path):
                index["skills"][name] = {
                    **skill_data,
                    "last_seen": datetime.now().isoformat(),
                    "imported_at": datetime.now().isoformat(),
                }
                imported_count += 1
                print(f"  [导入] {name}")
            else:
                skipped_count += 1
                print(f"  [跳过] {name} (路径不存在)")

    # 导入扫描路径
    if args.import_paths and "scan_paths" in import_data:
        index["scan_paths"] = import_data["scan_paths"]
        print(f"\n[OK] 已导入扫描路径配置")

    # 保存索引
    index["last_scan"] = datetime.now().isoformat()
    save_index(index)

    print(f"\n[OK] 导入完成")
    print(f"  导入: {imported_count} 个")
    print(f"  跳过: {skipped_count} 个")


def validate_skill_sk_md(sk_md_path):
    """验证 SKILL.md 格式"""
    issues = []

    if not os.path.exists(sk_md_path):
        return {"valid": False, "issues": ["文件不存在"]}

    try:
        with open(sk_md_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return {"valid": False, "issues": [f"读取失败: {e}"]}

    # 检查 frontmatter
    frontmatter = extract_frontmatter(content)
    if not frontmatter:
        issues.append("缺少 YAML frontmatter (需要 --- 包围的 YAML 块)")

    # 检查必需字段
    required_fields = ["name", "description"]
    for field in required_fields:
        if field not in frontmatter:
            issues.append(f"缺少必需字段: {field}")

    # 检查可选但推荐的字段
    recommended_fields = ["tags", "version"]
    for field in recommended_fields:
        if field not in frontmatter:
            issues.append(f"缺少推荐字段: {field}")

    # 检查 GitHub 技能的元数据
    if frontmatter.get("github_url"):
        if not frontmatter.get("github_hash"):
            issues.append("GitHub 技能建议包含 github_hash 字段")

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "frontmatter": frontmatter
    }


def cmd_validate(args):
    """验证 SKILL.md 格式"""
    if args.file:
        # 验证单个文件
        result = validate_skill_sk_md(args.file)
        print(f"\n验证: {args.file}")
        print("-" * 60)

        if result["valid"]:
            print("[OK] 格式正确")
        else:
            print(f"[!] 发现 {len(result['issues'])} 个问题:")
            for issue in result["issues"]:
                print(f"  - {issue}")

        # 显示解析到的信息
        if result.get("frontmatter"):
            fm = result["frontmatter"]
            print(f"\n解析到的信息:")
            print(f"  name: {fm.get('name', 'N/A')}")
            print(f"  description: {fm.get('description', 'N/A')[:50]}...")
            print(f"  tags: {fm.get('tags', 'N/A')}")
            print(f"  version: {fm.get('version', 'N/A')}")

    else:
        # 验证所有已注册的技能
        index = load_index()
        skills = index.get("skills", {})

        if not skills:
            print("没有已注册的技能，请先运行: /skill-hub scan")
            return

        print(f"\n验证 {len(skills)} 个已注册的 Skills...\n")

        valid_count = 0
        invalid_count = 0
        all_issues = []

        for name, skill_data in skills.items():
            skill_path = skill_data.get("path")
            if not skill_path:
                all_issues.append((name, ["路径信息缺失"]))
                invalid_count += 1
                continue

            sk_md = os.path.join(skill_path, "SKILL.md")
            result = validate_skill_sk_md(sk_md)

            if result["valid"]:
                valid_count += 1
                print(f"  [OK] {name}")
            else:
                invalid_count += 1
                print(f"  [!] {name}")
                for issue in result["issues"]:
                    print(f"      - {issue}")
                all_issues.append((name, result["issues"]))

        # 总结
        print(f"\n{'='*60}")
        print(f"验证完成:")
        print(f"  有效: {valid_count} 个")
        print(f"  无效: {invalid_count} 个")

        if args.fix and invalid_count > 0:
            print(f"\n[!] 自动修复功能尚未实现")


# === P1 功能：clean, doctor, pack, unpack ===

def cmd_clean(args):
    """清理无效/损坏的技能条目"""
    index = load_index()
    skills = index.get("skills", {})

    if not skills:
        print("没有已注册的技能")
        return

    print(f"\n检查 {len(skills)} 个已注册的 Skills...\n")

    to_remove = []
    missing_count = 0
    invalid_count = 0

    for name, skill_data in skills.items():
        skill_path = skill_data.get("path")

        if not skill_path:
            to_remove.append(name)
            print(f"  [!] {name} - 路径信息缺失")
            continue

        if not os.path.exists(skill_path):
            to_remove.append(name)
            missing_count += 1
            print(f"  [!] {name} - 路径不存在: {skill_path}")
            continue

        # 检查 SKILL.md 是否存在
        sk_md = os.path.join(skill_path, "SKILL.md")
        if not os.path.exists(sk_md):
            to_remove.append(name)
            invalid_count += 1
            print(f"  [!] {name} - SKILL.md 不存在")
            continue

        # 只检查必需字段，不检查推荐字段
        try:
            with open(sk_md, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            to_remove.append(name)
            invalid_count += 1
            print(f"  [!] {name} - 读取失败: {e}")
            continue

        frontmatter = extract_frontmatter(content)
        if not frontmatter:
            to_remove.append(name)
            invalid_count += 1
            print(f"  [!] {name} - 缺少 YAML frontmatter")
            continue

        # 检查必需字段
        required_fields = ["name", "description"]
        missing_required = [f for f in required_fields if f not in frontmatter]
        if missing_required:
            to_remove.append(name)
            invalid_count += 1
            print(f"  [!] {name} - 缺少必需字段: {', '.join(missing_required)}")
            continue

    # 总结
    print(f"\n{'='*60}")
    print(f"检查完成:")
    print(f"  路径不存在: {missing_count} 个")
    print(f"  格式无效: {invalid_count} 个")
    print(f"  需要清理: {len(to_remove)} 个")

    if to_remove:
        if not args.force:
            response = input(f"\n确认清理 {len(to_remove)} 个无效条目？(y/N): ").strip().lower()
            if response != 'y':
                print("已取消")
                return

        for name in to_remove:
            del index["skills"][name]

        save_index(index)
        print(f"\n[OK] 已清理 {len(to_remove)} 个无效条目")
    else:
        print("\n[OK] 所有技能条目均有效")


def cmd_doctor(args):
    """诊断工具 - 检查运行环境"""
    print(f"\n{'='*60}")
    print(f"Skill Hub 环境诊断")
    print(f"{'='*60}\n")

    issues = []

    # 检查 Python 版本
    py_version = sys.version_info
    print(f"Python 版本: {py_version.major}.{py_version.minor}.{py_version.micro}")
    if py_version.major < 3 or (py_version.major == 3 and py_version.minor < 8):
        issues.append("Python 版本过低 (需要 3.8+)")
        print(f"  [!] 版本过低")
    else:
        print(f"  [OK] 版本符合要求")

    # 检查 Git
    print(f"\nGit:")
    try:
        result = subprocess.run(
            ['git', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"  [OK] {result.stdout.strip()}")
        else:
            issues.append("Git 不可用")
            print(f"  [!] Git 不可用")
    except FileNotFoundError:
        issues.append("未找到 Git 命令")
        print(f"  [!] 未找到 Git 命令")
    except Exception as e:
        issues.append(f"Git 检查失败: {e}")
        print(f"  [!] 检查失败: {e}")

    # 检查索引文件
    print(f"\n索引文件:")
    if os.path.exists(INDEX_FILE):
        print(f"  [OK] {INDEX_FILE}")
        try:
            with open(INDEX_FILE, 'r', encoding='utf-8') as f:
                index = json.load(f)
            skills_count = len(index.get("skills", {}))
            print(f"  [OK] 已注册 {skills_count} 个技能")
        except Exception as e:
            issues.append(f"索引文件损坏: {e}")
            print(f"  [!] 索引文件损坏: {e}")
    else:
        print(f"  [!] 索引文件不存在")
        print(f"      提示: 运行 /skill-hub scan 创建索引")

    # 检查扫描路径
    print(f"\n扫描路径:")
    for path in DEFAULT_SCAN_PATHS:
        expanded = os.path.expanduser(path)
        if os.path.exists(expanded):
            print(f"  [OK] {path}")
        else:
            print(f"  [!] {path} (不存在)")

    # 总结
    print(f"\n{'='*60}")
    if issues:
        print(f"发现 {len(issues)} 个问题:")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
    else:
        print("[OK] 所有检查通过！")


def cmd_pack(args):
    """打包技能为 .skill 文件 (tar.gz 格式)"""
    import tarfile

    skill_name = args.name

    # 查找技能
    skill = get_skill_from_index_or_scan(skill_name)
    if not skill:
        print(f"[X] 未找到 Skill: {skill_name}")
        return

    skill_path = skill.get("path")
    if not skill_path or not os.path.exists(skill_path):
        print(f"[X] 技能路径不存在: {skill_path}")
        return

    # 确定输出文件
    if args.output:
        output_file = os.path.expanduser(args.output)
    else:
        output_file = f"{skill_name}.skill"

    print(f"\n打包: {skill_name}")
    print(f"源路径: {skill_path}")
    print(f"输出: {output_file}")

    # 检查 SKILL.md 是否存在
    sk_md = os.path.join(skill_path, "SKILL.md")
    if not os.path.exists(sk_md):
        print(f"[!] 警告: SKILL.md 不存在于技能目录")

    # 创建 tar.gz 归档
    try:
        with tarfile.open(output_file, "w:gz") as tar:
            # 添加技能目录下的所有文件
            for root, dirs, files in os.walk(skill_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    # 计算归档内的相对路径
                    arcname = os.path.relpath(file_path, skill_path)
                    tar.add(file_path, arcname=arcname)

        # 获取文件大小
        file_size = os.path.getsize(output_file)
        if file_size > 1024 * 1024:
            size_str = f"{file_size / 1024 / 1024:.2f} MB"
        else:
            size_str = f"{file_size / 1024:.2f} KB"

        print(f"[OK] 打包成功: {output_file} ({size_str})")

    except Exception as e:
        print(f"[X] 打包失败: {e}")


def cmd_unpack(args):
    """解包 .skill 文件"""
    import tarfile

    skill_file = os.path.expanduser(args.file)

    if not os.path.exists(skill_file):
        print(f"[X] 文件不存在: {skill_file}")
        return

    # 确定输出目录
    if args.output:
        output_dir = os.path.expanduser(args.output)
    else:
        # 从文件名推断技能名
        base_name = os.path.basename(skill_file)
        if base_name.endswith('.skill'):
            base_name = base_name[:-6]
        output_dir = os.path.join(os.getcwd(), base_name)

    print(f"\n解包: {skill_file}")
    print(f"输出目录: {output_dir}")

    # 检查是否是有效的 tar.gz 文件
    try:
        with tarfile.open(skill_file, "r:gz") as tar:
            # 列出内容
            members = tar.getnames()
            print(f"\n包含 {len(members)} 个文件")

            if not args.force:
                if os.path.exists(output_dir):
                    response = input(f"目录已存在，是否覆盖？(y/N): ").strip().lower()
                    if response != 'y':
                        print("已取消")
                        return

            # 创建输出目录
            os.makedirs(output_dir, exist_ok=True)

            # 解压
            tar.extractall(output_dir)

        print(f"[OK] 解包成功: {output_dir}")

        # 检查是否有 SKILL.md
        sk_md = os.path.join(output_dir, "SKILL.md")
        if os.path.exists(sk_md):
            # 解析技能名称
            with open(sk_md, 'r', encoding='utf-8') as f:
                content = f.read()
            frontmatter = extract_frontmatter(content)
            skill_name = frontmatter.get("name", "未知")
            print(f"\n技能名称: {skill_name}")
            print(f"描述: {frontmatter.get('description', 'N/A')[:60]}...")
        else:
            print(f"\n[!] 警告: 未找到 SKILL.md 文件")

    except tarfile.TARError:
        print(f"[X] 无效的 .skill 文件 (不是 tar.gz 格式)")
    except Exception as e:
        print(f"[X] 解包失败: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Skill Hub - 本地技能管理器",
        prog="skill-hub"
    )
    parser.set_defaults(func=None)

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # scan
    scan_parser = subparsers.add_parser("scan", help="扫描本地 Skills")
    scan_parser.add_argument("--path", help="指定扫描路径")
    scan_parser.add_argument("--deep", action="store_true", help="深度扫描")
    scan_parser.add_argument("--no-index", action="store_true", help="不更新索引")
    scan_parser.add_argument("-v", "--verbose", action="store_true", help="详细信息")
    scan_parser.set_defaults(func=cmd_scan)

    # list
    list_parser = subparsers.add_parser("list", help="列出已注册的 Skills")
    list_parser.set_defaults(func=cmd_list)

    # check
    check_parser = subparsers.add_parser("check", help="检查 GitHub Skills 更新")
    check_parser.set_defaults(func=cmd_check)

    # info
    info_parser = subparsers.add_parser("info", help="查看 Skill 详情")
    info_parser.add_argument("name", help="Skill 名称")
    info_parser.set_defaults(func=cmd_info)

    # search
    search_parser = subparsers.add_parser("search", help="搜索 Skills")
    search_parser.add_argument("keyword", help="搜索关键词")
    search_parser.set_defaults(func=cmd_search)

    # config
    config_parser = subparsers.add_parser("config", help="查看配置")
    config_parser.set_defaults(func=cmd_config)

    # install (P0)
    install_parser = subparsers.add_parser("install", help="从 GitHub 安装 Skill")
    install_parser.add_argument("url", help="GitHub 仓库 URL (支持 owner/repo 格式)")
    install_parser.add_argument("--target", "-t", help="安装目标目录")
    install_parser.set_defaults(func=cmd_install)

    # update (P0)
    update_parser = subparsers.add_parser("update", help="更新 GitHub Skills")
    update_parser.add_argument("name", nargs="?", help="Skill 名称 (不指定则更新所有)")
    update_parser.add_argument("--all", "-a", action="store_true", help="更新所有 GitHub Skills")
    update_parser.set_defaults(func=cmd_update)

    # remove (P0)
    remove_parser = subparsers.add_parser("remove", help="删除 Skill")
    remove_parser.add_argument("name", help="Skill 名称")
    remove_parser.add_argument("--force", "-f", action="store_true", help="强制删除，不确认")
    remove_parser.set_defaults(func=cmd_remove)

    # add-path (P0)
    addpath_parser = subparsers.add_parser("add-path", help="添加扫描路径")
    addpath_parser.add_argument("path", help="要添加的路径")
    addpath_parser.set_defaults(func=cmd_add_path)

    # export (P1)
    export_parser = subparsers.add_parser("export", help="导出技能列表备份")
    export_parser.add_argument("--output", "-o", help="输出文件路径 (默认: data/skills_backup_TIMESTAMP.json)")
    export_parser.set_defaults(func=cmd_export)

    # import (P1)
    import_parser = subparsers.add_parser("import", help="导入技能列表")
    import_parser.add_argument("file", help="备份文件路径")
    import_parser.add_argument("--replace", "-r", action="store_true", help="替换已存在的技能条目")
    import_parser.add_argument("--import-paths", action="store_true", help="同时导入扫描路径配置")
    import_parser.set_defaults(func=cmd_import)

    # validate (P1)
    validate_parser = subparsers.add_parser("validate", help="验证 SKILL.md 格式")
    validate_parser.add_argument("--file", "-f", help="验证指定的 SKILL.md 文件")
    validate_parser.add_argument("--fix", action="store_true", help="尝试自动修复 (未实现)")
    validate_parser.set_defaults(func=cmd_validate)

    # clean (P1)
    clean_parser = subparsers.add_parser("clean", help="清理无效/损坏的技能条目")
    clean_parser.add_argument("--force", "-f", action="store_true", help="强制清理，不确认")
    clean_parser.set_defaults(func=cmd_clean)

    # doctor (P1)
    doctor_parser = subparsers.add_parser("doctor", help="诊断运行环境")
    doctor_parser.set_defaults(func=cmd_doctor)

    # pack (P1)
    pack_parser = subparsers.add_parser("pack", help="打包技能为 .skill 文件")
    pack_parser.add_argument("name", help="技能名称")
    pack_parser.add_argument("--output", "-o", help="输出文件路径 (默认: <name>.skill)")
    pack_parser.set_defaults(func=cmd_pack)

    # unpack (P1)
    unpack_parser = subparsers.add_parser("unpack", help="解包 .skill 文件")
    unpack_parser.add_argument("file", help=".skill 文件路径")
    unpack_parser.add_argument("--output", "-o", help="输出目录 (默认: 当前目录/<技能名>)")
    unpack_parser.add_argument("--force", "-f", action="store_true", help="强制覆盖已存在的目录")
    unpack_parser.set_defaults(func=cmd_unpack)

    args = parser.parse_args()

    if not args.func:
        # 没有命令，显示帮助
        # 尝试从 sys.argv 解析 Skill 调用格式
        valid_commands = ["scan", "list", "check", "info", "search", "config",
                         "install", "update", "remove", "add-path",
                         "export", "import", "validate",
                         "clean", "doctor", "pack", "unpack"]
        if len(sys.argv) > 1 and sys.argv[1] in valid_commands:
            args = parser.parse_args()
            if args.func:
                args.func(args)
        else:
            parser.print_help()
        return

    args.func(args)


if __name__ == "__main__":
    main()
