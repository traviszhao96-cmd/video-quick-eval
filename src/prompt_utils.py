"""
提示词与转录文本辅助函数
"""
from pathlib import Path
from typing import List, Optional


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = PROJECT_ROOT / "prompts"


def list_available_prompts() -> List[str]:
    """列出所有可用提示词。"""
    prompts: List[str] = []
    if not PROMPTS_DIR.exists():
        return prompts

    for file in PROMPTS_DIR.glob("*.md"):
        if file.name == "README.md":
            continue
        try:
            content = file.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if content:
            prompts.append(file.stem)

    return sorted(prompts)


def load_prompt(prompt_name: str = "evaluation") -> Optional[str]:
    """加载提示词模板。"""
    prompt_file = PROMPTS_DIR / f"{prompt_name}.md"
    if not prompt_file.exists():
        return None

    content = prompt_file.read_text(encoding="utf-8").strip()
    if not content:
        return None

    if "{transcript_text}" not in content:
        content += "\n\n{transcript_text}"

    return content


def build_prompt(prompt_name: str, transcript_text: str) -> Optional[str]:
    """将转录文本填充到提示词模板中。"""
    prompt_template = load_prompt(prompt_name)
    if not prompt_template:
        return None
    return prompt_template.format(transcript_text=transcript_text)


def extract_transcript_text(content: str) -> str:
    """从 markdown 文件中提取 `## 原始转写` 对应的正文。"""
    lines = content.splitlines()
    transcript_start = False
    transcript_lines = []

    for line in lines:
        if line.strip() == "## 原始转写":
            transcript_start = True
            continue

        if transcript_start:
            if line.startswith("## "):
                break
            transcript_lines.append(line)

    transcript_text = "\n".join(transcript_lines).strip()
    return transcript_text or content
