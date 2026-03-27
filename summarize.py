#!/usr/bin/env python3
"""
使用配置中的 LLM 对转录文本进行总结
"""

import json
import sys
from pathlib import Path

from openai import OpenAI

from src.domain_terms import normalize_metaphysics_text
from src.prompt_utils import build_prompt, extract_transcript_text, load_prompt


def run_prompt(client: OpenAI, llm_config: dict, prompt_name: str, transcript_text: str) -> str:
    """调用指定提示词生成文本。"""
    prompt = build_prompt(prompt_name, transcript_text)
    if not prompt:
        raise RuntimeError(f"提示词不存在或为空: {prompt_name}")

    response = client.chat.completions.create(
        model=llm_config.get("model"),
        messages=[
            {
                "role": "system",
                "content": (
                    "你是一名擅长课程整理、命理术语校正与方法论归纳的专业助手。"
                    "如果内容涉及紫微斗数、飞星四化、论命流程，必须优先保证术语准确，"
                    "并把判断步骤写清楚。若输入中包含处理报告、净化版文稿等标签，只提取正文内容理解。"
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=llm_config.get("temperature", 0.2),
        max_tokens=min(llm_config.get("max_tokens", 12000), 15000),
    )
    return response.choices[0].message.content


# 读取配置
config_path = Path(__file__).parent / "config.json"
with open(config_path, "r", encoding="utf-8") as f:
    config = json.load(f)

llm_config = config["llm"]
api_key = llm_config.get("api_key")
base_url = llm_config.get("base_url")
summary_config = config.get("summary", {})
prompt_name = summary_config.get("prompt_name", "summary")
use_format_first = summary_config.get("use_format_first", True)

if not api_key or api_key == "your-api-key-here":
    print("错误：API 密钥未配置")
    sys.exit(1)

# 读取原始转录文件
output_dir = Path("output")
# 选择包含“转载”的最新原始文件（即当前视频）
raw_files = list(output_dir.glob("*转载*_raw.md"))
if not raw_files:
    # 回退到任何原始文件
    raw_files = list(output_dir.glob("*_raw.md"))
if not raw_files:
    print("未找到原始转录文件")
    sys.exit(1)
# 按修改时间取最新的
raw_file = max(raw_files, key=lambda f: f.stat().st_mtime)

if not raw_file:
    print("未找到原始转录文件")
    sys.exit(1)

print(f"正在处理文件: {raw_file.name}")

with open(raw_file, "r", encoding="utf-8") as f:
    content = f.read()

transcript_text = normalize_metaphysics_text(extract_transcript_text(content))

print(f"转录文本长度: {len(transcript_text)} 字符")

client = OpenAI(api_key=api_key, base_url=base_url)

try:
    prepared_text = transcript_text
    if use_format_first and load_prompt("format"):
        print("先使用 format 提示词净化原始转录...")
        prepared_text = normalize_metaphysics_text(run_prompt(client, llm_config, "format", transcript_text))

    print(f"使用提示词生成总结: {prompt_name}")
    summary = normalize_metaphysics_text(run_prompt(client, llm_config, prompt_name, prepared_text))
except Exception as e:
    print(f"调用 LLM 时出错: {e}")
    sys.exit(1)

# 输出总结
summary_file = raw_file.with_name(raw_file.name.replace("_raw.md", "_summary.md"))
with open(summary_file, "w", encoding="utf-8") as f:
    f.write(f"# 视频总结\n\n")
    f.write(f"**来源**: {raw_file.name}\n\n")
    f.write(f"**预处理**: {'format -> ' if use_format_first and load_prompt('format') else ''}{prompt_name}\n\n")
    f.write(f"**总结**:\n\n{summary}\n")

print(f"总结已保存至: {summary_file}")
print("\n" + "="*60 + "\n")
print(summary)
