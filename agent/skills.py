from __future__ import annotations

import os

import yaml


class SkillsLoader:
    """技能加载器，负责发现、解析和加载 SKILL.md 技能文件。"""

    _SUMMARY_HEADER = (
        "你有以下技能可用。当你需要使用某项技能时，"
        "请先用 read_file 工具读取对应的 SKILL.md 文件获取详细指南。\n\n"
        "可用技能：\n"
    )

    def __init__(self, skills_dir: str = "skills") -> None:
        self.skills_dir = skills_dir

    @staticmethod
    def _parse_frontmatter(content: str) -> tuple[dict, str]:
        """解析 SKILL.md 的 YAML frontmatter，返回 (metadata, 正文)。"""
        if not content.startswith("---\n"):
            return {}, content

        end = content.find("\n---", 4)
        if end == -1:
            return {}, content

        yaml_content = content[4:end]
        body = content[end + 4 :]
        if body.startswith("\n"):
            body = body[1:]

        metadata = yaml.safe_load(yaml_content) or {}
        if not isinstance(metadata, dict):
            metadata = {}

        return metadata, body

    def _iter_skill_files(self) -> list[tuple[str, str]]:
        """遍历 skills_dir 下各子目录中的 SKILL.md，返回 (相对路径, 绝对路径)。"""
        if not os.path.isdir(self.skills_dir):
            return []

        results: list[tuple[str, str]] = []

        for entry in sorted(os.listdir(self.skills_dir)):
            skill_dir = os.path.join(self.skills_dir, entry)
            if not os.path.isdir(skill_dir):
                continue

            skill_path = os.path.join(skill_dir, "SKILL.md")
            if os.path.isfile(skill_path):
                rel_path = f"{entry}/SKILL.md"
                results.append((rel_path, skill_path))

        return results

    def _read_skill_metadata(self, rel_path: str, skill_path: str) -> dict | None:
        """读取单个技能文件的 metadata。"""
        try:
            with open(skill_path, "r", encoding="utf-8") as file:
                content = file.read()
        except OSError:
            return None

        metadata, _ = self._parse_frontmatter(content)
        entry = rel_path.split("/")[0]

        return {
            "name": metadata.get("name") or entry,
            "description": metadata.get("description") or "",
            "path": rel_path,
        }

    def build_skills_summary(self) -> str:
        """构建技能目录摘要，供 System Prompt 使用。"""
        skill_files = self._iter_skill_files()
        if not skill_files:
            return ""

        lines: list[str] = []
        for rel_path, skill_path in skill_files:
            info = self._read_skill_metadata(rel_path, skill_path)
            if info is None:
                continue
            lines.append(
                f"- {info['name']} ({info['path']})：{info['description']}"
            )

        if not lines:
            return ""

        return self._SUMMARY_HEADER + "\n".join(lines)

    def load_skill(self, name: str) -> str | None:
        """按名称加载技能正文（不含 frontmatter）。"""
        skill_path = os.path.join(self.skills_dir, name, "SKILL.md")
        if not os.path.isfile(skill_path):
            return None

        try:
            with open(skill_path, "r", encoding="utf-8") as file:
                content = file.read()
        except OSError:
            return None

        _, body = self._parse_frontmatter(content)
        return body

    def list_skills(self) -> list[dict]:
        """返回所有已发现技能的列表，用于调试和管理。"""
        skills: list[dict] = []

        for rel_path, skill_path in self._iter_skill_files():
            info = self._read_skill_metadata(rel_path, skill_path)
            if info is not None:
                skills.append(info)

        return skills
