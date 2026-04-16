from config_loader import get_settings
import os
from typing import List
import sys
import re
import random

def _is_python_file(path_to_file) -> bool:
    return path_to_file.endswith(".py")


def _is_java_file(path_to_file) -> bool:
    return path_to_file.endswith(".py")


def read_file(file_path):
    try:
        with open(file_path, "r") as f:
            return f.read()
    except Exception as e:
        return f"Error reading {file_path}: {e}"


def get_code_language(source_code_file):
    language_extensions_map = get_settings().language_extension

    extension_to_language = {}

    for language, extensions in language_extensions_map.items():
        for ext in extensions:
            extension_to_language[ext] = language

    extension_s = "." + source_code_file.rsplit(".")[-1]

    language_name = "unknown"

    # Check if the extracted file extension is in the dictionary
    if extension_s and (extension_s in extension_to_language):
        # Set the language name based on the file extension
        language_name = extension_to_language[extension_s]

    return language_name.lower()

def get_classes_with_topN_frequency(proj_dir: str, cgfile: str, srcfile2exclude: str, n: int = 4) -> List[str]:
    """
    Return up to top-N Java source file paths (absolute or under proj_dir) appearing most
    frequently in the call graph file. `cgfile` can be either the path to the call graph
    text file or the file content itself.
    """
    # Normalize project dir to handle trailing '/'
    if isinstance(proj_dir, str):
        proj_dir = os.path.normpath(proj_dir.strip())

    # Accept both file path and raw content
    content = cgfile
    if isinstance(cgfile, str) and os.path.isfile(cgfile):
        with open(cgfile, 'r', encoding='utf-8') as f:
            content = f.read()

    class_frequency = {}
    lines = content.splitlines()
    for line in lines:
        if line.strip().startswith("#") or line.strip().startswith("##") or line.strip().startswith("###") or line.strip().startswith("---") or line.strip() == "" or line.strip().startswith("Path:"):
            continue
        if "#" in line:
            method_full = line.split("#")[0].strip()
            class_name = method_full.rsplit(".", 1)[-1]
            if class_name in class_frequency:
                class_frequency[class_name] += 1
            else:
                class_frequency[class_name] = 1
    class_srcfile_frequency = {}
    for class_name in class_frequency.keys():
        class_srcfile = class_name + ".java"
        java_file_path = ""
        # Walk project directory to find a matching Java source file
        for root, dirs, files in os.walk(proj_dir):
            if class_srcfile in files:
                java_file_path = os.path.join(root, class_srcfile)
                break
        if java_file_path != "":
            class_srcfile_frequency[java_file_path] = class_frequency[class_name]
    res = []
    if len(class_srcfile_frequency) <= n:
        res = list(class_srcfile_frequency.keys())
    else:
        sorted_classes = sorted(class_srcfile_frequency.items(), key=lambda x: x[1], reverse=True)
        top_n_classes = [item[0] for item in sorted_classes[:n]]
        res = top_n_classes
    res = [item for item in res if srcfile2exclude not in item] 
    return res
    # read all files in res and return the content
    #class_contents = []
    #for class_file in res:
    #    class_contents.append(read_file(class_file))
    #return class_contents

def strip_java_comments_and_blank_lines(code: str) -> str:
    """
    Remove Java comments (// and /* */) and blank lines from code string.
    """

    # 1. Remove block comments /* ... */
    def remove_block_comments(text):
        pattern = re.compile(r'/\*.*?\*/', re.DOTALL)
        return re.sub(pattern, '', text)

    # 2. Remove line comments // but keep string literals
    def remove_line_comments(text):
        result = []
        for line in text.splitlines():
            new_line = ""
            in_string = False
            i = 0
            while i < len(line):
                if line[i] == '"' and (i == 0 or line[i - 1] != '\\'):
                    in_string = not in_string
                if not in_string and line[i:i+2] == "//":
                    break
                new_line += line[i]
                i += 1
            result.append(new_line)
        return "\n".join(result)

    code = remove_block_comments(code)
    code = remove_line_comments(code)

    # 3. Remove empty or whitespace-only lines
    code = "\n".join(
        line for line in code.splitlines()
        if line.strip()
    )

    return code

def add_random_suffix(java_method_str: str) -> str:
    MAX_RANDOM = 9_999_999

    method_pattern = re.compile(
        r'(@Test\s*\n\s*)?'                 # @Test
        r'\s*(public|private|protected)?\s*' # 
        r'(static\s*)?'                      # static
        r'(<.*?>\s*)?'                       # 
        r'void\s+'                           # void
        r'(\w+)\s*\(.*?\)'                   # 
    )
    def replacer(match):
        original_method_name = match.group(5)
        rand_suffix = random.randint(0, MAX_RANDOM)
        new_method_name = f"{original_method_name}_{rand_suffix}"
        return match.group(0).replace(original_method_name, new_method_name)

    return method_pattern.sub(replacer, java_method_str)
