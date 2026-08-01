from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


REQUIRED_FILES = [
    "README.md",
    ".env.example",
    ".gitignore",
    "docker-compose.yml",
    "docs/project_pitch.md",
    "scripts/project_packaging_check.py",
    "scripts/week7_smoke_test.py",
    "scripts/docker_compose_check.py",
    "app/main.py",
]

REQUIRED_DIRS = [
    "app/api/routes",
    "app/agents",
    "app/core",
    "app/db",
    "app/graphs",
    "app/schemas",
    "app/services",
    "tests",
    "docs",
    "scripts",
]

README_KEYWORDS = [
    "AI-Interview",
    "FastAPI",
    "RAG",
    "Agent",
    "LangGraph",
    "Redis",
    "Docker",
    "pytest",
]

ENV_EXAMPLE_REQUIRED_KEYS = [
    "APP_NAME",
    "APP_VERSION",
    "LLM_API_KEY",
    "LLM_BASE_URL",
    "LLM_MODEL",
    "REDIS_HOST",
    "REDIS_PORT",
    "APP_HOST",
    "APP_PORT",
    "DATABASE_URL",
]


def read_text_file(relative_path: str) -> str:
    """读取文本文件；如果文件不存在，就抛出清晰错误。"""
    file_path = PROJECT_ROOT / relative_path

    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在：{relative_path}")

    return file_path.read_text(encoding="utf-8")


def check_required_files() -> list[str]:
    """检查投递前必须存在的关键文件。"""
    missing_files: list[str] = []

    for relative_path in REQUIRED_FILES:
        file_path = PROJECT_ROOT / relative_path
        if not file_path.is_file():
            missing_files.append(relative_path)

    return missing_files


def check_required_dirs() -> list[str]:
    """检查项目必须存在的关键目录。"""
    missing_dirs: list[str] = []

    for relative_path in REQUIRED_DIRS:
        dir_path = PROJECT_ROOT / relative_path
        if not dir_path.is_dir():
            missing_dirs.append(relative_path)

    return missing_dirs


def check_readme_keywords() -> list[str]:
    """检查 README 是否覆盖项目表达所需关键词。"""
    readme_text = read_text_file("README.md")
    missing_keywords: list[str] = []

    for keyword in README_KEYWORDS:
        if keyword not in readme_text:
            missing_keywords.append(keyword)

    return missing_keywords


def check_env_example_keys() -> list[str]:
    """检查 .env.example 是否包含必要配置项。"""
    env_text = read_text_file(".env.example")
    missing_keys: list[str] = []

    for key in ENV_EXAMPLE_REQUIRED_KEYS:
        if key not in env_text:
            missing_keys.append(key)

    return missing_keys


def check_env_example_has_no_real_secret() -> bool:
    """检查 .env.example 中是否疑似写入真实 API Key。"""
    env_text = read_text_file(".env.example")

    forbidden_fragments = [
        "sk-",
        "sk-proj-",
        ".SuP",
    ]

    return not any(fragment in env_text for fragment in forbidden_fragments)


def print_list_result(
    title: str,
    items: list[str],
    success_message: str,
) -> None:
    """统一打印列表型检查结果。"""
    print(f"\n{title}")

    if not items:
        print(f"[OK] {success_message}")
        return

    for item in items:
        print(f"[缺失] {item}")


def main() -> None:
    """运行 AI-Interview 投递前最终验收。"""
    print(f"项目根目录：{PROJECT_ROOT}")

    missing_files = check_required_files()
    missing_dirs = check_required_dirs()
    missing_readme_keywords = check_readme_keywords()
    missing_env_keys = check_env_example_keys()
    env_has_no_real_secret = check_env_example_has_no_real_secret()

    print_list_result(
        "检查关键文件：",
        missing_files,
        "关键文件齐全",
    )

    print_list_result(
        "检查关键目录：",
        missing_dirs,
        "关键目录齐全",
    )

    print_list_result(
        "检查 README 关键词：",
        missing_readme_keywords,
        "README 已覆盖核心项目关键词",
    )

    print_list_result(
        "检查 .env.example 配置项：",
        missing_env_keys,
        ".env.example 配置项齐全",
    )

    print("\n检查 .env.example 是否泄露真实密钥：")
    if env_has_no_real_secret:
        print("[OK] 未发现明显真实 API Key")
    else:
        print("[风险] .env.example 疑似包含真实 API Key，请改成占位值")

    has_blocker = (
        bool(missing_files)
        or bool(missing_dirs)
        or bool(missing_env_keys)
        or not env_has_no_real_secret
    )

    print("\n最终验收结论：")
    if has_blocker:
        print("当前项目还有投递前阻塞项，请先修复上面的 [缺失] 或 [风险]。")
    elif missing_readme_keywords:
        print("当前项目基础可投递，但 README 表达还可以继续补强。")
    else:
        print("当前项目已具备 Week 8 最终展示基础，可以进入简历和面试表达准备。")


if __name__ == "__main__":
    main()