import re


def phase_sort_key(phase_name: str) -> tuple:
    match = re.match(r"^fase(\d+)\.(\d+)$", phase_name)
    if match:
        return (0, int(match.group(1)), int(match.group(2)))
    return (1, phase_name)


def get_phases_from_result(result: dict) -> dict:
    return {k: v for k, v in result.items() if isinstance(v, dict)}


def get_step_payload(phases: dict, phase_key: str, step_key: str) -> dict | None:
    if phase_key not in phases:
        return None
    step_data = phases[phase_key].get(step_key)
    if not isinstance(step_data, dict):
        return None
    if "prompt" not in step_data:
        return None
    return step_data
