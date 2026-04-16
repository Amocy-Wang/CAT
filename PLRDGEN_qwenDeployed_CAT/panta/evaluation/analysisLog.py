import re
import sys

def extract_prompts(log_text):
    """
    提取日志中所有 prompt（"user": 后面的整行内容）。
    返回列表，每个元素是 prompt 字符串。
    """
    prompts = []
    for line in log_text.splitlines():
        m = re.search(r'"user"\s*:\s*"(.*)"', line)
        if m:
            prompts.append(m.group(1))
    return prompts

def extract_lists_for_prompt(log_text, prompt):
    """
    给定日志文本和一个 prompt，提取对应的三个 list:
    - missPath: prompt 内 cover the path: ... \n========= 中数字行号
    - beforeGen: prompt 最近一次上方的 Lines missed: [...] 
    - afterGen: prompt 最近一次下方的 Lines missed: [...]
    返回一个字典
    """
    # 找到 prompt 在 log 中的位置
    prompt_pos = log_text.rfind(prompt)
    if prompt_pos == -1:
        return None

    # ---- 提取 missPath ----
    # 找到 prompt 内 "cover the path:" 到 "\n=========\n" 的段落
    pattern = r'cover the path:\s*(.*?)\n=+\n'
    p = prompt.replace('\\r\\n', '\n').replace('\\n', '\n').replace('\r\n', '\n')
    matches = re.findall(pattern, p, re.DOTALL)
    print("matches:", matches)
    missPath = []
    for m in matches:
        # 匹配 \n数字
        nums = re.findall(r'(?:^|\n)\s*(\d+)\s*:', m)
        missPath.extend([int(n) for n in nums])

    # ---- 提取 beforeGen ----
    before_text = log_text[:prompt_pos]
    # 找最近的上方 Lines missed: [...]
    before_matches = re.findall(r'Branches missed:\s*(\[[^\]]*\])', before_text)
    beforeGen = []
    if before_matches:
        # 最近一次上方
        beforeGen = eval(before_matches[-1])

    # ---- 提取 afterGen ----
    after_text = log_text[prompt_pos:]
    # 找最近的下方 Lines missed: [...]
    after_matches = re.findall(r'Branches missed:\s*(\[[^\]]*\])', after_text)
    afterGen = []
    if after_matches:
        # 最近一次下方
        afterGen = eval(after_matches[0])

    return {
        "prompt": prompt,
        "missPath": missPath,
        "beforeGen": beforeGen,
        "afterGen": afterGen
    }

def extract_all_prompts_lists(log_file_path):
    """
    读取日志文件，提取每个 prompt 及对应的三个 list
    """
    with open(log_file_path, 'r', encoding='utf-8') as f:
        log_text = f.read()

    prompts = extract_prompts(log_text)
    results = []
    for p in prompts:
        data = extract_lists_for_prompt(log_text, p)
        if data:
            results.append(data)
    return results

def analyze_prompt_coverage(beforeGen, afterGen, missPath):
    """
    对单个 prompt 分析覆盖情况：
    - beforeGen: 本次生成前未覆盖的行
    - afterGen: 本次生成后未覆盖的行
    - missPath: prompt 内生成目标路径行号列表

    返回：
    - cover_size: 本次生成覆盖的行总数
    - success_count: 成功覆盖（在 missPath 中）的元素个数
    - extra_count: 额外覆盖（不在 missPath 中）的元素个数
    """
    # 1. 得到本次生成覆盖的 lines
    cover_lines = set(beforeGen) - set(afterGen)

    # 2. 成功覆盖 = cover_lines 与 missPath 的交集
    success_lines = cover_lines & set(missPath)

    # 3. 额外覆盖 = cover_lines 减去成功覆盖
    extra_lines = cover_lines - success_lines

    cover_size = len(cover_lines)
    success_count = len(success_lines)
    extra_count = len(extra_lines)

    return len(beforeGen), cover_size, success_count, extra_count

log_file = sys.argv[1]

results = extract_all_prompts_lists(log_file)
for r in results:
    # print(r["prompt"])
    # print("missPath:", r["missPath"])
    # print("beforeGen:", r["beforeGen"])
    # print("afterGen:", r["afterGen"])
    print(len(r["missPath"]), analyze_prompt_coverage(r["beforeGen"], r["afterGen"], r["missPath"]))
