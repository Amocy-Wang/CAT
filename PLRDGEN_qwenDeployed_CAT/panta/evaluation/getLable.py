import sys
import csv

# Paths to log files
file_a = sys.argv[1]
file_b = sys.argv[2]
output_csv = "output.csv"

# Read B.log once and keep lines for processing
with open(file_b, "r") as f:
    b_lines = f.readlines()

# Function to find context for a given java file in B.log
def find_context(java_file, lines):
    """
    Search for 'Primary source focus file: java_file' in lines,
    return all lines until the next line starting with '## Source File'.
    """
    context = []
    capture = False
    target_line = f"Primary source focus file: `{java_file}.java`"
    
    for line in lines:
        line_strip = line.strip()
        if capture:
            if line_strip.startswith("## Source File"):
                break
            context.append(line_strip)
        elif target_line in line_strip:
            capture = True
    
    return "\n".join(context)

# Process A.log and write CSV
with open(file_a, "r") as fa, open(output_csv, "w", newline="") as fout:
    csv_writer = csv.writer(fout)
    for line in fa:
        parts = line.strip().split(",")  # assuming whitespace separator, adjust if CSV/other
        if len(parts) < 2:
            continue
        java_file = parts[1]  # assuming first column contains the file name
        context = find_context(java_file, b_lines)
        second_col = "True" if "## Depth 3" in context else "False"
        csv_writer.writerow([java_file, second_col])
