"""Simple prompt loader - loads prompts from prompts directory only."""
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def load_prompt(prompt_dir: str, filename: str) -> str:
    """
    Load a prompt file from the prompts directory.

    Tries paths in order:
    1. /app/prompts/{prompt_dir}/{filename} (Docker container path)
    2. Relative path from project root (local development)

    Args:
        prompt_dir: Subdirectory under prompts/ (e.g., 'viz', 'metadata', 'queryexec', 'supervisor')
        filename: Prompt filename (e.g., 'system_v4.md', 'system.md', 'fewshots_v4.md')

    Returns:
        Prompt file content as string

    Raises:
        FileNotFoundError: If prompt file not found in any location
    """
    tried_paths = []

    # Try Docker path first (/app/prompts/...)
    docker_path = Path(f'/app/prompts/{prompt_dir}/{filename}')
    tried_paths.append(str(docker_path))
    if docker_path.exists() and docker_path.is_file():
        with open(docker_path, 'r', encoding='utf-8') as f:
            content = f.read()
        logger.info(
            "Loaded prompt from Docker path",
            extra={
                "prompt_dir": prompt_dir,
                "prompt_file": filename,
                "path": str(docker_path),
                "event": "prompt_loaded"
            }
        )
        return content

    # Try relative path (local development)
    # From shared/prompt_loader.py -> go up to quinsight-agentcore/ -> prompts/
    try:
        current_file = Path(__file__).resolve()
        project_root = current_file.parent.parent  # shared/ -> quinsight-agentcore/
        relative_path = project_root / 'prompts' / prompt_dir / filename
        tried_paths.append(str(relative_path))

        if relative_path.exists() and relative_path.is_file():
            with open(relative_path, 'r', encoding='utf-8') as f:
                content = f.read()
            logger.info(
                "Loaded prompt from relative path",
                extra={
                    "prompt_dir": prompt_dir,
                    "prompt_file": filename,
                    "path": str(relative_path),
                    "event": "prompt_loaded"
                }
            )
            return content
    except Exception as e:
        logger.debug(
            "Could not resolve relative path",
            extra={
                "prompt_dir": prompt_dir,
                "prompt_file": filename,
                "error": str(e),
                "event": "path_resolution_failed"
            }
        )

    # Not found - raise error with helpful message
    error_msg = (
        f"Prompt file not found: prompts/{prompt_dir}/{filename}\n"
        f"Tried paths:\n" + "\n".join(f"  - {p}" for p in tried_paths)
    )
    logger.error(
        "Prompt file not found",
        extra={
            "prompt_dir": prompt_dir,
            "prompt_file": filename,
            "tried_paths": tried_paths,
            "event": "prompt_not_found"
        }
    )
    raise FileNotFoundError(error_msg)
