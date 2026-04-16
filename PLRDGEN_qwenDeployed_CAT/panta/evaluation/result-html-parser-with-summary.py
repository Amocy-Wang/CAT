from bs4 import BeautifulSoup
import csv
import os
import argparse
from collections import OrderedDict


def read_html_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()


def create_csv_file(filename, header):
    with open(filename, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(header)


def append_to_csv_file(filename, row):
    with open(filename, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(row)


def parse_html_coverage(html_file_path):
    """
    Parse an HTML file to extract coverage information.
    Returns a tuple: (list of coverage data dicts, token_count, running_time)
    """
    try:
        html_content = read_html_file(html_file_path)
        soup = BeautifulSoup(html_content, 'html.parser')
        table = soup.find('table')

        if not table:
            print(f"Warning: No table found in {html_file_path}")
            return [], None, None

        coverage_data = []
        token_count = None
        running_time = None
        
        rows = table.find_all('tr')[1:]  # Skip the header row
        
        for row in rows:
            columns = row.find_all('td')
            if len(columns) < 6:
                continue

            status = columns[0].text.strip()
            label = columns[1].text.strip()
            reason = columns[2].text.strip()
            exit_code = columns[3].text.strip()
            line_coverage = float(columns[4].text.strip())
            branch_coverage = float(columns[5].text.strip())

            # Check for INFO row with statistics (label like "f_13" or similar)
            if status == "INFO" and label and label.startswith("f_"):
                try:
                    running_time = float(reason) if reason else None
                    token_count = int(exit_code) if exit_code else None
                except (ValueError, TypeError):
                    pass

            coverage_data.append({
                "label": label,
                "status": status,
                "reason": reason,
                "line_coverage": line_coverage,
                "branch_coverage": branch_coverage
            })
        return coverage_data, token_count, running_time
    except Exception as e:
        print(f"Error parsing {html_file_path}: {e}")
        return [], None, None


def extract_class_name_from_filename(filename):
    """
    Extract class name from HTML filename.
    Assumes format: ClassName_prompttype_test_results.html
    """
    # Remove .html extension
    name = filename.replace('.html', '')
    # Split by underscore and take the first part as class name
    parts = name.split('_')
    if len(parts) >= 1:
        return parts[0]
    return name


def extract_folder_data(input_folder):
    """
    Process all HTML files in a folder and return a dict mapping class_name to coverage data.
    """
    result = {}
    
    # Get all HTML files in the folder
    html_files = [f for f in os.listdir(input_folder) if f.endswith('.html')]
    
    if not html_files:
        print(f"No HTML files found in {input_folder}")
        return result
    
    print(f"Found {len(html_files)} HTML files in {input_folder}")
    
    for html_file in sorted(html_files):
        file_path = os.path.join(input_folder, html_file)
        coverage_list, token_count, running_time = parse_html_coverage(file_path)
        
        if not coverage_list:
            print(f"  Skipping {html_file} - no coverage data found")
            continue
        
        class_name = extract_class_name_from_filename(html_file)
        
        # Get final coverage (last entry)
        final_line = coverage_list[-1]["line_coverage"]
        final_branch = coverage_list[-1]["branch_coverage"]
        
        # Get first iteration coverage (g_0 label or first entry)
        first_entries = [item for item in coverage_list if item["label"] == "g_0"]
        if first_entries:
            first_line = first_entries[-1]["line_coverage"]
            first_branch = first_entries[-1]["branch_coverage"]
        else:
            first_line = coverage_list[0]["line_coverage"]
            first_branch = coverage_list[0]["branch_coverage"]
        
        num_iterations = len(coverage_list)
        
        result[class_name] = {
            "class_name": class_name,
            "file_name": html_file,
            "final_line_coverage": final_line,
            "final_branch_coverage": final_branch,
            "first_line_coverage": first_line,
            "first_branch_coverage": first_branch,
            "num_iterations": num_iterations,
            "token_count": token_count if token_count else '',
            "running_time": f"{running_time:.2f}" if running_time else ''
        }
        
        if running_time:
            print(f"  Processed {html_file}: line={final_line}%, branch={final_branch}%, tokens={token_count}, time={running_time:.2f}s")
        else:
            print(f"  Processed {html_file}: line={final_line}%, branch={final_branch}%")
    
    return result


def read_index_file(index_path):
    """
    Read index CSV file and return ordered list of (project, class_name) tuples.
    Expected format per line: project_name,ClassName
    """
    entries = []
    with open(index_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split(',')]
            if len(parts) >= 2:
                project, class_name = parts[0], parts[1]
                entries.append((project, class_name))
            else:
                # If only one column present, treat it as class name and empty project
                entries.append(('', parts[0]))
    return entries


def find_html_for_class(results_root, class_name):
    """
    Search recursively under results_root for an HTML file that starts with
    the given class_name followed by an underscore (e.g. ClassName_... .html).
    Returns the full file path if found, otherwise None.
    """
    for root, dirs, files in os.walk(results_root):
        for f in files:
            if not f.endswith('.html'):
                continue
            if f.startswith(class_name + '_'):
                return os.path.join(root, f)
    return None


def process_index_file(index_file, results_root, output_csv):
    """
    Process index entries in order and write a CSV with metrics for each entry.
    """
    entries = read_index_file(index_file)

    header = [
        'project', 'class_name', 'file_path',
        'final_line_cov', 'final_branch_cov',
        'first_line_cov', 'first_branch_cov',
        'num_iter', 'tokens', 'time'
    ]

    create_csv_file(output_csv, header)

    # Prepare per-project aggregators
    project_stats = OrderedDict()

    for project, class_name in entries:
        if project not in project_stats:
            project_stats[project] = {
                'final_line_sum': 0.0, 'final_line_count': 0,
                'final_branch_sum': 0.0, 'final_branch_count': 0,
                'first_line_sum': 0.0, 'first_line_count': 0,
                'first_branch_sum': 0.0, 'first_branch_count': 0,
                'num_iter_sum': 0, 'num_iter_count': 0,
                'tokens_sum': 0, 'tokens_count': 0,
                'time_sum': 0.0, 'time_count': 0
            }

        html_path = find_html_for_class(results_root, class_name)
        if not html_path:
            # No file found; write empty metrics but keep order
            append_to_csv_file(output_csv, [project, class_name, ''] + [''] * 7)
            print(f"Missing HTML for {class_name} (project={project})")
            continue

        coverage_list, token_count, running_time = parse_html_coverage(html_path)
        if not coverage_list:
            append_to_csv_file(output_csv, [project, class_name, html_path] + [''] * 7)
            print(f"No coverage data in {html_path}")
            continue

        final_line = coverage_list[-1]["line_coverage"]
        final_branch = coverage_list[-1]["branch_coverage"]

        first_entries = [item for item in coverage_list if item["label"] == "g_0"]
        if first_entries:
            first_line = first_entries[-1]["line_coverage"]
            first_branch = first_entries[-1]["branch_coverage"]
        else:
            first_line = coverage_list[0]["line_coverage"]
            first_branch = coverage_list[0]["branch_coverage"]

        num_iterations = len(coverage_list)

        # Update aggregates (only when we have numeric values)
        stats = project_stats[project]
        if isinstance(final_line, (int, float)):
            stats['final_line_sum'] += final_line
            stats['final_line_count'] += 1
        if isinstance(final_branch, (int, float)):
            stats['final_branch_sum'] += final_branch
            stats['final_branch_count'] += 1
        if isinstance(first_line, (int, float)):
            stats['first_line_sum'] += first_line
            stats['first_line_count'] += 1
        if isinstance(first_branch, (int, float)):
            stats['first_branch_sum'] += first_branch
            stats['first_branch_count'] += 1
        if isinstance(num_iterations, int):
            stats['num_iter_sum'] += num_iterations
            stats['num_iter_count'] += 1
        if isinstance(token_count, int):
            stats['tokens_sum'] += token_count
            stats['tokens_count'] += 1
        if isinstance(running_time, (int, float)):
            stats['time_sum'] += running_time
            stats['time_count'] += 1

        time_str = f"{running_time:.2f}" if running_time else ''
        tokens_str = token_count if token_count else ''

        append_to_csv_file(output_csv, [
            project, class_name, html_path,
            final_line, final_branch,
            first_line, first_branch,
            num_iterations, tokens_str, time_str
        ])
        print(f"Processed {class_name}: file={os.path.relpath(html_path, results_root)} line={final_line}% branch={final_branch}% tokens={tokens_str} time={time_str}")

    # After processing all entries, print per-project averages
    print('\nPer-project averages:')
    summary_header = ['project', 'avg_final_line', 'avg_final_branch', 'avg_first_line', 'avg_first_branch', 'avg_num_iter', 'avg_tokens', 'avg_time']
    print('{:<30} {:>15} {:>17} {:>15} {:>17} {:>12} {:>12} {:>10}'.format(*summary_header))
    for project, stats in project_stats.items():
        def avg(sum_v, count_v):
            return (sum_v / count_v) if count_v > 0 else 0

        avg_final_line = avg(stats['final_line_sum'], stats['final_line_count'])
        avg_final_branch = avg(stats['final_branch_sum'], stats['final_branch_count'])
        avg_first_line = avg(stats['first_line_sum'], stats['first_line_count'])
        avg_first_branch = avg(stats['first_branch_sum'], stats['first_branch_count'])
        avg_num_iter = avg(stats['num_iter_sum'], stats['num_iter_count'])
        avg_tokens = avg(stats['tokens_sum'], stats['tokens_count'])
        avg_time = avg(stats['time_sum'], stats['time_count'])

        print('{:<30} {:15.2f} {:17.2f} {:15.2f} {:17.2f} {:12.2f} {:12.2f} {:10.2f}'.format(
            project if project else '(no-project)',
            avg_final_line, avg_final_branch, avg_first_line, avg_first_branch,
            avg_num_iter, avg_tokens, avg_time
        ))

    # Append summary to the output CSV: blank row, then one SUMMARY row per project
    try:
        append_to_csv_file(output_csv, [])
        append_to_csv_file(output_csv, ['Per-project averages'] + [''] * (len(header) - 1))
        # Write a header-like row for clarity (matches columns)
        append_to_csv_file(output_csv, header)

        for project, stats in project_stats.items():
            avg_final_line = (stats['final_line_sum'] / stats['final_line_count']) if stats['final_line_count'] > 0 else 0
            avg_final_branch = (stats['final_branch_sum'] / stats['final_branch_count']) if stats['final_branch_count'] > 0 else 0
            avg_first_line = (stats['first_line_sum'] / stats['first_line_count']) if stats['first_line_count'] > 0 else 0
            avg_first_branch = (stats['first_branch_sum'] / stats['first_branch_count']) if stats['first_branch_count'] > 0 else 0
            avg_num_iter = (stats['num_iter_sum'] / stats['num_iter_count']) if stats['num_iter_count'] > 0 else 0
            avg_tokens = (stats['tokens_sum'] / stats['tokens_count']) if stats['tokens_count'] > 0 else 0
            avg_time = (stats['time_sum'] / stats['time_count']) if stats['time_count'] > 0 else 0

            append_to_csv_file(output_csv, [
                project if project else '(no-project)',
                'SUMMARY',
                '',
                f"{avg_final_line:.2f}",
                f"{avg_final_branch:.2f}",
                f"{avg_first_line:.2f}",
                f"{avg_first_branch:.2f}",
                f"{avg_num_iter:.2f}",
                f"{avg_tokens:.2f}",
                f"{avg_time:.2f}"
            ])
    except Exception as e:
        print(f"Warning: failed to append summary to CSV: {e}")


def process_multiple_folders(input_folders, output_csv):
    """
    Process multiple folders and output combined results to CSV.
    Each folder's data is output contiguously (no empty cells between classes in same folder).
    """
    # Extract folder names for header prefixes
    folder_names = [os.path.basename(os.path.normpath(f)) for f in input_folders]
    
    # Build header: metrics for each folder (including class_name per folder)
    metrics = ["class_name", "final_line_cov", "final_branch_cov", "first_line_cov", "first_branch_cov", 
               "num_iter", "tokens", "time"]
    
    header = []
    for folder_name in folder_names:
        for metric in metrics:
            header.append(f"{folder_name}_{metric}")
    
    # Collect data from all folders
    all_data = []
    
    for folder in input_folders:
        print(f"\nProcessing folder: {folder}")
        folder_data = extract_folder_data(folder)
        all_data.append(folder_data)
    
    # Get sorted class list for each folder
    folder_classes = [sorted(folder_data.keys()) for folder_data in all_data]
    max_rows = max(len(classes) for classes in folder_classes) if folder_classes else 0
    
    # Write CSV
    create_csv_file(output_csv, header)
    
    for row_idx in range(max_rows):
        row = []
        for folder_idx, folder_data in enumerate(all_data):
            classes = folder_classes[folder_idx]
            if row_idx < len(classes):
                class_name = classes[row_idx]
                data = folder_data[class_name]
                row.extend([
                    data["class_name"],
                    data["final_line_coverage"],
                    data["final_branch_coverage"],
                    data["first_line_coverage"],
                    data["first_branch_coverage"],
                    data["num_iterations"],
                    data["token_count"],
                    data["running_time"]
                ])
            else:
                # Fill with empty values if this folder has fewer classes
                row.extend([''] * len(metrics))
        
        append_to_csv_file(output_csv, row)
    
    total_classes = sum(len(classes) for classes in folder_classes)
    print(f"\nResults saved to {output_csv}")
    print(f"Total classes: {total_classes}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Extract coverage metrics from HTML result files.')
    parser.add_argument('--index', '-i', help='Path to index CSV (project,class) to specify processing order')
    parser.add_argument('--results-root', '-r', default='result-files',
                        help='Root folder where result HTML files are stored (searches recursively). Default: result-files')
    parser.add_argument('input_folders', nargs='*', help='(Optional) Path(s) to folder(s) containing HTML result files (legacy mode)')
    parser.add_argument('-o', '--output', default='coverage_results.csv', 
                        help='Output CSV file name (default: coverage_results.csv)')

    args = parser.parse_args()

    # If index is provided, use index-driven processing
    if args.index:
        if not os.path.isfile(args.index):
            print(f"Error: index file {args.index} does not exist")
            exit(1)
        if not os.path.isdir(args.results_root):
            print(f"Error: results root {args.results_root} is not a valid directory")
            exit(1)
        process_index_file(args.index, args.results_root, args.output)
    else:
        # Legacy behavior: process input folders provided as positional args
        if not args.input_folders:
            print("Error: either --index or one or more input_folders must be provided")
            parser.print_help()
            exit(1)

        # Validate all input folders
        for folder in args.input_folders:
            if not os.path.isdir(folder):
                print(f"Error: {folder} is not a valid directory")
                exit(1)

        process_multiple_folders(args.input_folders, args.output)