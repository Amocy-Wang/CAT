import logging
import re
from constants_config import MAX_DISPLAY_LINES


def extract_error_message(fail_message, language):
    fail_message = strip_ansi(fail_message)
    if language == "java":
        return extract_error_message_java(fail_message)

    if language == "python":
        return extract_error_message_python(fail_message)


def extract_error_message_python(fail_message):
    try:
        pattern = r"={3,} FAILURES ={3,}(.*?)(={3,}|$)"
        match = re.search(pattern, fail_message, re.DOTALL)
        if match:
            err_str = match.group(1).strip("\n")
            error_lines = err_str.split("\n")
            if len(error_lines) > MAX_DISPLAY_LINES:
                # limit the number of lines to display so that we do not exceed the context window limit
                err_str = "...\n" + "\n".join(error_lines[-MAX_DISPLAY_LINES:])
            return err_str
        return ""
    except Exception as e:
        logging.error(f"Error extracting error message: {e}")
        return ""


def extract_error_message_java(fail_message):
    try:
        # Pattern 1: Standard single-module failure format
        # <<< FAILURE! ... captures until double newlines or end
        pattern = r"<<< FAILURE!([\s\S]+?)(?:\n{2}|\Z)"
        matches = re.findall(pattern, fail_message)
        if matches:
            return "\n".join(matches)

        # Pattern 2: Multi-module Maven format with [module-name] prefix
        # Captures module-prefixed failures: [module-name] <<< FAILURE! or [module-name] FAILED
        pattern = r"\[[\w\-\.]+\]\s+(?:<<<\s+FAILURE!|FAILED)([\s\S]*?)(?:\n(?:\[|$))"
        matches = re.findall(pattern, fail_message)
        if matches:
            return "\n".join(matches)

        # Pattern 3: Multi-module error with ERROR context
        # Captures [ERROR] lines which are common in multi-module builds
        pattern = r"(?:\[ERROR\].*\n)+"
        match = re.search(pattern, fail_message)
        if match:
            return match.group(0).strip()

        # Pattern 4: Fallback for FAILED test format
        pattern = r".*FAILED\n(?!\n$).+"
        matches = re.findall(pattern, fail_message)
        if matches:
            return "\n".join(matches)

        # Pattern 5: BUILD FAILURE section (common in multi-module Maven)
        # Captures error details after BUILD FAILURE marker
        pattern = r"\[INFO\]\s+BUILD\s+FAILURE([\s\S]*?)(?:\[INFO\].*?To see|$)"
        match = re.search(pattern, fail_message)
        if match:
            error_detail = match.group(1).strip()
            if error_detail:
                return error_detail

        return "Test failures"
    except Exception as e:
        logging.error(f"Error extracting error message: {e}")
        return ""


def extract_compilation_error_message_java(fail_message):
    fail_message = strip_ansi(fail_message)
    # right now only support maven projects
    try:
        pattern = r"COMPILATION ERROR\s*:\s*\[INFO\]\s*-+\s*([\s\S]*?)\[INFO\] \d+ error"
        matches = re.findall(pattern, fail_message)
        if matches:
            return "\n".join(matches)
        pattern = r"\[ERROR\].*?\n"
        matches = re.findall(pattern, fail_message)
        if matches:
            return "\n".join(matches)
        return "Compilation error"
    except Exception as e:
        logging.error(f"Error extracting error message: {e}")
        return ""


def strip_ansi(text):
    ansi_escape = re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]')
    return ansi_escape.sub('', text)