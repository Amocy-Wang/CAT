import re
import os
import sys

def analyze_log(log_path):
    results = []

    with open(log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for i, line in enumerate(lines):
        if "Test added to the test file:" in line:
            # 提取测试文件路径
            match = re.search(r"Test added to the test file:\s*(\S+)", line)
            if not match:
                continue
            test_file = match.group(1)

            # 推导源文件路径
            source_file = test_file.replace("src/test/java", "src/main/java")
            if source_file.endswith("Test.java"):
                source_file = re.sub(r"Test\.java$", ".java", source_file)

            # 向后搜索 Branches missed
            branch_line = None
            for j in range(i+1, len(lines)):
                if "Branches missed:" in lines[j]:
                    branch_line = lines[j].strip()
                    break

            if branch_line:
                nums = re.findall(r"\d+", branch_line)
                missed_lines = list(map(int, nums))

                if os.path.exists(source_file):
                    with open(source_file, "r", encoding="utf-8") as sf:
                        src_lines = sf.readlines()

                    code_snippets = {}
                    for num in missed_lines:
                        if 1 <= num <= len(src_lines):
                            code_snippets[num] = src_lines[num-1].rstrip()

                    results.append({
                        "test_file": test_file,
                        "source_file": source_file,
                        "missed": code_snippets
                    })

    # 只保留每个 source_file 的最后一条记录
    last_record_map = {}
    for record in results:
        last_record_map[record['source_file']] = record

    filtered_results = list(last_record_map.values())
    return filtered_results


# 使用示例
if __name__ == "__main__":
    log_file = sys.argv[1]
    analysis = analyze_log(log_file)
    for item in analysis:
        print(f"\nTest file: {item['test_file']}")
        print(f"Source file: {item['source_file']}")
        print("Missed branches:")
        for line_num, code in item["missed"].items():
            print(f"  {line_num}: {code}")