from pathlib import Path
from typing import Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]


REQUIRED_FILES = [
    "README.md",
    ".env.example",
    "requirements.txt",
    "pytest.ini",
    "docker-compose.yml",
    "scripts/week7_smoke_test.py",
    "scripts/docker_compose_check.py",
    "app/main.py",
    "docs/project_pitch.md",
]


REQUIRED_DIRECTORIES = [
    "app/api/routes",
    "app/agents",
    "app/graphs",
    "app/services",
    "app/schemas",
    "tests",
]


def check_paths_exist(
    base_dir: Path,
    relative_paths: Iterable[str],
) -> list[str]:
    """检查一组相对路径是否存在，返回缺失路径列表。"""
    missing_paths: list[str] = []

    for relative_path in relative_paths:
        full_path = base_dir / relative_path

        if full_path.exists():
            print(f"[OK] {relative_path}")
        else:
            print(f"[缺失] {relative_path}")
            missing_paths.append(relative_path)

    return missing_paths


def print_project_chain() -> None:
    """打印 AI-Interview 的核心业务链路，方便面试前快速复习。"""
    print("\nAI-Interview 核心链路：")
    print("1. resume_parse：简历解析")
    print("2. job_match：岗位匹配")
    print("3. rag_question：RAG 出题")
    print("4. answer_scoring：AI 评分")
    print("5. interview_report：面试报告")
    print("6. langgraph_workflow：LangGraph 流程编排")
    print("7. agent_tool_calling：Agent 工具调用")
    print("8. docker_compose：Redis 依赖服务编排")


def run_packaging_check() -> None:
    """执行项目包装检查，发现关键缺失时主动抛出异常。"""
    print(f"项目根目录：{PROJECT_ROOT}")

    print("\n检查关键文件：")
    missing_files = check_paths_exist(PROJECT_ROOT, REQUIRED_FILES)

    print("\n检查关键目录：")
    missing_directories = check_paths_exist(PROJECT_ROOT, REQUIRED_DIRECTORIES)

    print_project_chain()

    missing_total = missing_files + missing_directories

    if missing_total:
        missing_text = "\n".join(f"- {item}" for item in missing_total)
        raise RuntimeError(
            "项目包装检查未通过，以下文件或目录需要补齐：\n"
            f"{missing_text}"
        )

    print("\n项目包装检查通过：当前项目已经具备 Week 8 包装基础。")


if __name__ == "__main__":
    run_packaging_check()
