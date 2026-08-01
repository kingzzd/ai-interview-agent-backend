from pathlib import Path


class DockerComposeCheckError(Exception):
    """Docker Compose 配置检查失败时抛出的异常。"""


def read_compose_file(compose_path: Path) -> str:
    """读取 docker-compose.yml 文件内容。"""
    if not compose_path.exists():
        raise DockerComposeCheckError("缺少 docker-compose.yml 文件")

    content = compose_path.read_text(encoding="utf-8").strip()

    if not content:
        raise DockerComposeCheckError("docker-compose.yml 内容不能为空")

    return content


def check_required_keywords(content: str) -> list[str]:
    """检查 Redis Compose 配置中必须出现的关键内容。"""
    required_keywords: list[str] = [
        "services:",
        "redis:",
        "image: redis:7-alpine",
        "container_name: ai-interview-redis",
        '"6379:6379"',
        "volumes:",
        "ai_interview_redis_data",
    ]

    missing_keywords: list[str] = []

    for keyword in required_keywords:
        if keyword not in content:
            missing_keywords.append(keyword)

    return missing_keywords


def main() -> None:
    """执行 Docker Compose 配置检查。"""
    project_root = Path(__file__).resolve().parents[1]
    compose_path = project_root / "docker-compose.yml"

    try:
        content = read_compose_file(compose_path)
        missing_keywords = check_required_keywords(content)

        if missing_keywords:
            raise DockerComposeCheckError(
                "docker-compose.yml 缺少关键配置："
                + ", ".join(missing_keywords)
            )

        print("Docker Compose 配置检查通过")
        print(f"配置文件路径：{compose_path}")

    except DockerComposeCheckError as exc:
        print(f"Docker Compose 配置检查失败：{exc}")
        raise


if __name__ == "__main__":
    main()