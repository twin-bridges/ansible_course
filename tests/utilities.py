import re
import subprocess
from pathlib import Path


def subprocess_runner(cmd_list, exercise_dir):
    with subprocess.Popen(
        cmd_list, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=exercise_dir
    ) as proc:
        std_out, std_err = proc.communicate()
    return (std_out.decode(), std_err.decode(), proc.returncode)


def run_collateral(test_case, *, allow_config_warning=False, expect_warning=False):
    playbook = Path(test_case)
    cmd = ["ansible-playbook", playbook.name]
    _, std_err, return_code = subprocess_runner(cmd, playbook.parent)
    assert return_code == 0, std_err
    std_err = remove_ansible_warnings(std_err, allow_config_warning=allow_config_warning)
    if expect_warning:
        assert std_err != "", f"Expected a warning from {playbook}"
    else:
        assert std_err == "", std_err


def remove_ansible_warnings(output, warning_list=None, *, allow_config_warning=False):
    """Remove the specified warnings from std_err."""

    if warning_list is None:
        warning_list = [
            r"^.WARNING.: Ignoring timeout.10. for .*$",
        ]

    if allow_config_warning:
        warning_list = [*warning_list, *CONFIG_WARNING_PATTERNS]

    # Remove warnings one at a time from std_err
    for ansible_warn in warning_list:
        output = re.sub(ansible_warn, "", output, flags=re.M)
    return output.strip()


def warning_line(message):
    text = ("[WARNING]: " + message).rstrip()
    return rf"^{re.escape(text)}[ \t]*\r?$"


# netcommon 8.8.1 can emit one warning per character. Match only "To en"
# to identify the block, then skip consecutive single-character warnings.
SPLIT_WARNING_PREFIX = "\n".join(warning_line(char) for char in "To en")
CONFIG_WARNING_PATTERNS = [
    r"^\[WARNING\]: To ensure idempotency and correct diff.*$",
    SPLIT_WARNING_PREFIX + r"(?:\n\[WARNING\]:(?: [^\r\n])?[ \t]*\r?$)*",
]
