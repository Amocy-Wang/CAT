import os
import shutil
import time

from lance_logger import LanceLogger
from model_invocation.models import validate_and_map_model
from command_executor import CommandExecutor
from report_generator import ReportGenerator
from unit_test_generator import UnitTestGenerator
from symprompt import SymPrompt
from plrd import PLRD
from templates import TEST_CLASS_JUNIT_3, TEST_CLASS_JUNIT_4, TEST_CLASS_JUNIT_5
from cfg.src.comex.codeviews.combined_graph.combined_driver import line_number_to_node_id_mapping
from cfg.src.comex.codeviews.CFG.CFG_driver import CFGDriver
from utils import read_file
from utils import get_code_language
from constants_config import MAX_TOKENS_NUM


def get_class_name(file_path):
    file_name = os.path.basename(file_path)
    class_name = os.path.splitext(file_name)[0]
    return class_name


class Lance:
    def __init__(self, args):
        self.args = args
        self.logger = LanceLogger.initialize_logger(__name__)
        if args.run_symprompt:
            self.report_label = "_".join(['symprompt', args.model])
        elif args.run_plrd:
            self.report_label = "_".join(['CAT', args.model])
        else:
            self.report_label = "_".join([args.prompt_type, args.model])
            if not self.args.pick_two_paths:
                self.report_label = "_".join([args.prompt_type, args.model, "one"])

        # Validate and map the model argument before passing it to UnitTestGenerator
        try:
            self.args.model = validate_and_map_model(args.model)
        except ValueError as e:
            self.logger.error(str(e))
            raise
        self.test_dependencies = self.extract_test_dependency()
        self.validate_paths()
        self.duplicate_test_file()

        self.test_gen = UnitTestGenerator(
            project_dir=args.project_directory,
            source_code_file=args.source_code_file,
            test_code_file=args.test_file_output_path,
            code_coverage_report_path=args.code_coverage_report_path,
            test_execution_command=args.test_execution_command,
            test_code_command_dir=args.test_code_command_dir,
            test_dependencies=self.test_dependencies,
            included_files=args.included_files,
            coverage_type=args.coverage_type,
            target_coverage=args.target_coverage,
            prompt_type=args.prompt_type,
            additional_instructions=args.additional_instructions,
            llm_model=args.model)

    def extract_test_dependency(self):
        try:
            stdout, stderr, exit_code, time_of_command, command_duration = CommandExecutor.run_command(
                command=self.args.test_dependency_command, cwd=self.args.test_code_command_dir
            )
            output = ""
            if exit_code == 0:
                output = '\n'.join(
                    line.replace("[INFO]", "").replace(":test", "").strip()
                    for line in stdout.strip().splitlines()
                )
            return output
        except Exception as e:
            self.logger.error(str(e))
            return ""

    def validate_paths(self):
        if not os.path.isfile(self.args.source_code_file):
            raise FileNotFoundError(f"Source file not found at {self.args.source_code_file}")

        test_file_dir = os.path.dirname(self.args.test_code_file)
        test_class_name = get_class_name(self.args.test_code_file)
        # Ensure the directory for the test file exists
        if test_file_dir and not os.path.exists(test_file_dir):
            os.makedirs(test_file_dir, exist_ok=True)

        # Create an empty test file if it does not exist
        if not os.path.isfile(self.args.test_code_file) or os.path.getsize(self.args.test_code_file) == 0:
            self.initial_test_class_skeleton(test_class_name)

    def initial_test_class_skeleton(self, test_class_name):
        """
        In the case, the test class is empty, we create a test class skeleton with basic package, imports and dummy test
        :return:
        """
        language = get_code_language(self.args.source_code_file)
        src_code = read_file(self.args.source_code_file)
        cfg_driver = CFGDriver(language, src_code)
        _, node_id_to_line_numbers_mapping = line_number_to_node_id_mapping(src_code, cfg_driver.CFG_nodes)
        imports_lines = cfg_driver.file_obj["imports"]
        src_code_lines = src_code.split('\n')
        f = open(self.args.test_code_file, 'a')
        if imports_lines:
            last_import_id = imports_lines[-1]["id"]
            last_line_for_imports = node_id_to_line_numbers_mapping[last_import_id][-1]
            f.writelines("\n".join(src_code_lines[:last_line_for_imports]))

        # TODO: get the junit version from dependencies instead of user input
        if self.args.junit_version == 3:
            test_class_template = TEST_CLASS_JUNIT_3.format(test_class_name=test_class_name)
        elif self.args.junit_version == 5:
            test_class_template = TEST_CLASS_JUNIT_5.format(test_class_name=test_class_name)
        else:
            test_class_template = TEST_CLASS_JUNIT_4.format(test_class_name=test_class_name)

        f.writelines(test_class_template)
        f.close()

    def duplicate_test_file(self):
        if self.args.test_file_output_path != "":
            shutil.copy(self.args.test_code_file, self.args.test_file_output_path)
        else:
            self.args.test_file_output_path = self.args.test_code_file

    def _log_prompt_readable_str(self, label: str, prompt_dict: dict) -> str:
        """Pretty-print system/user prompt sections with real newlines.

        Returns the formatted string instead of just logging it.
        """
        try:
            system_part = prompt_dict.get("system", "")
            user_part = prompt_dict.get("user", "")

            def normalize(text: str) -> str:
                if "\\n" in text and "\n" not in text:
                    try:
                        return text.encode("utf-8").decode("unicode_escape")
                    except Exception:
                        return text.replace("\\n", "\n")
                return text

            system_part = normalize(system_part)
            user_part = normalize(user_part)

            formatted = (
                f"\n===== {label.upper()} SYSTEM PROMPT =====\n{system_part}\n"
                f"===== {label.upper()} USER PROMPT =====\n{user_part}\n"
                f"===== END {label.upper()} ====="
            )
            return formatted

        except Exception as e:
            self.logger.warning(f"Failed to log prompt readably: {e}")
            return f"Error logging prompt ({label}): {e}"

    def _log_dict_readable_str(self, label: str, data: dict) -> str:
        """Pretty-print any dictionary with readable formatting and decoded newlines.

        Features:
        - Works with nested dicts, lists, and mixed structures (e.g., list of dicts).
        - Decodes escaped newlines (\\n) into real newlines.
        - Returns a formatted string and logs it.
        """

        def normalize(value):
            """Decode escaped newlines and recursively handle nested structures."""
            if isinstance(value, str):
                if "\\n" in value and "\n" not in value:
                    try:
                        return value.encode("utf-8").decode("unicode_escape")
                    except Exception:
                        return value.replace("\\n", "\n")
                return value
            elif isinstance(value, dict):
                return {k: normalize(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [normalize(v) for v in value]
            else:
                return value

        def format_value(v, indent: int) -> str:
            """Format any value (string, dict, list) with proper indentation."""
            pad = "  " * indent
            if isinstance(v, dict):
                return "\n" + format_dict(v, indent + 1)
            elif isinstance(v, list):
                if not v:
                    return "[]"
                lines = []
                for item in v:
                    if isinstance(item, (dict, list)):
                        lines.append(f"{pad}- {format_value(item, indent + 1).lstrip()}")
                    else:
                        lines.append(f"{pad}- {item}")
                return "\n" + "\n".join(lines)
            else:
                return str(v)

        def format_dict(d: dict, indent: int = 0) -> str:
            pad = "  " * indent
            lines = []
            for k, v in d.items():
                if isinstance(v, (dict, list)):
                    lines.append(f"{pad}{k}:{format_value(v, indent + 1)}")
                else:
                    lines.append(f"{pad}{k}: {v}")
            return "\n".join(lines)

        try:
            normalized = normalize(data)
            formatted = (
                f"\n===== {label.upper()} DICTIONARY =====\n"
                f"{format_dict(normalized)}\n"
                f"===== END {label.upper()} ====="
            )

            self.logger.info(formatted)
            return formatted

        except Exception as e:
            self.logger.warning(f"Failed to log dictionary readably: {e}")
            return f"Error logging dict ({label}): {e}"

    def run(self):
        iteration_count = 0
        test_results_list = []
        no_coverage_increase = 0

        # self.test_gen.initial_test_suite_analysis()
        self.test_gen.initial_test_suite_analysis_AST()
        try:
            while (
                    self.test_gen.current_coverage[0] < (self.test_gen.target_coverage / 100)
                    and iteration_count < self.args.maximum_iterations
                    and no_coverage_increase < self.args.no_coverage_increase_iterations
            ):
                cur_line_cov = round(self.test_gen.current_coverage[0] * 100, 2)
                cur_branch_cov = round(self.test_gen.current_coverage[1] * 100, 2)
                self.logger.info(f"Current line Coverage: {cur_line_cov}%, branch coverage: {cur_branch_cov}%")
                g_label = f"g_{iteration_count}"
                f_label = f"f_{iteration_count}"
                logprefix = self.args.source_code_file.split("/")[-1].split(".")[0]

                time_start = time.time()
                token_count = 0
                #if int(cur_line_cov) == 0 and int(cur_branch_cov) == 0:
                if iteration_count == 0:
                    self.logger.info(f"initial tests generation using baseline type of prompt")
                    prompt, generated_tests_dict, gen_token_count = self.test_gen.generate_init_tests(g_label, max_tokens=MAX_TOKENS_NUM)
                else:
                    prompt, generated_tests_dict, gen_token_count = self.test_gen.generate_tests(g_label, max_tokens=MAX_TOKENS_NUM,
                                                                        pick_two_paths=self.args.pick_two_paths)
                token_count += gen_token_count
                self.logger.info(f"Generated {len(generated_tests_dict.get('new_tests') or [])} tests ")
                for generated_test in (generated_tests_dict.get("new_tests") or []):
                    self.logger.info(f"Validating generated test: {generated_test}")
                    test_result = self.test_gen.validate_test(generated_test)
                    self._log_test_result_debug(g_label, generated_test, test_result)
                    if not isinstance(test_result, dict):
                        self.logger.warning("Skipping a generated test with invalid validation result (None or non-dict).")
                        continue
                    test_result["label"] = g_label
                    test_results_list.append(test_result)

                # collect code coverage after generation phase
                self.test_gen.run_coverage()
                info_dict_gen = {
                    "status": "INFO",
                    "label": g_label,
                    "reason": time.time() - time_start,
                    "exit_code": token_count,
                    "stderr": "",
                    "stdout": "",
                    "test": "",
                    "line_coverage": round(self.test_gen.current_coverage[0] * 100, 2),
                    "branch_coverage": round(self.test_gen.current_coverage[1] * 100, 2)
                }
                test_results_list.append(info_dict_gen)

                if self.args.enable_fixing:
                    # a separate phase to fix the failed tests in current generation iteration
                    iter_num = self.args.enable_fixing
                    fix_results_list, fix_token_count = self.test_gen.fix_failed_tests(logprefix, f_label, iter_num, max_tokens=MAX_TOKENS_NUM)
                    token_count += fix_token_count
                    for fix_result in fix_results_list:
                        test_results_list.append(fix_result)

                    # collect coverage after fixing phase
                    self.test_gen.run_coverage()
                    info_dict_fix = {
                        "status": "INFO",
                        "label": f_label,
                        "reason": time.time() - time_start,
                        "exit_code": token_count,
                        "stderr": "",
                        "stdout": "",
                        "test": "",
                        "line_coverage": round(self.test_gen.current_coverage[0] * 100, 2),
                        "branch_coverage": round(self.test_gen.current_coverage[1] * 100, 2)
                    }
                    test_results_list.append(info_dict_fix)
                else:
                    self.logger.info("fixing phase is disabled.")

                if self.test_gen.current_coverage[0] < (self.test_gen.target_coverage / 100):
                    new_line_cov = round(self.test_gen.current_coverage[0] * 100, 2)
                    new_branch_cov = round(self.test_gen.current_coverage[1] * 100, 2)
                    if new_line_cov > cur_line_cov or new_branch_cov > cur_branch_cov:
                        line_cov_increase = new_line_cov - cur_line_cov
                        branch_cov_increase = new_branch_cov - cur_branch_cov
                        self.logger.info(f"Iteration {iteration_count} increased "
                                         f"line coverage {round(line_cov_increase, 2)}%, "
                                         f"branch coverage {round(branch_cov_increase, 2)}%")
                        no_coverage_increase = 0
                    else:
                        self.logger.info(
                            f"Iteration {iteration_count} cannot increase coverage.")
                        no_coverage_increase += 1

                iteration_count += 1
        except Exception as e:
            self.logger.error("iteration stops due to error: ", e)

        if self.test_gen.current_coverage[0] >= (self.test_gen.target_coverage / 100):
            self.logger.info(
                f"Reached above target coverage of {self.test_gen.target_coverage}% "
                f"(Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)) "
                f"in {iteration_count} iterations."
            )
        elif iteration_count == self.args.maximum_iterations:
            failure_message = (f"Reached maximum iteration limit without achieving desired coverage. "
                               f"Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                               f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)")
            self.logger.error(failure_message)
        elif no_coverage_increase == self.args.no_coverage_increase_iterations:
            failure_message = (f"Reached maximum iteration limit without improving coverage. "
                               f"Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                               f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)")
            self.logger.error(failure_message)
        file_name = self.args.source_code_file.split("/")[-1]
        file_name = file_name.split(".")[0]
        name_list = [file_name, self.args.prompt_type, self.args.report_filepath]
        report_file = "_".join(name_list)
        report_path = f"../../result-files/{self.report_label}/"
        info_dict = {
            "status": "INFO",
            "reason": "",
            "exit_code": 0,
            "stderr": "",
            "stdout": self.test_gen.prompt_builder.path_history,
            "test": "",
            "line_coverage": round(self.test_gen.current_coverage[0] * 100, 2),
            "branch_coverage": round(self.test_gen.current_coverage[1] * 100, 2)
        }
        test_results_list.append(info_dict)
        if not os.path.exists(report_path):
            os.makedirs(report_path)
        ReportGenerator.generate_report(test_results_list, report_path + report_file)
        self.logger.info("Report generated successfully at: " + report_path)

    def run_plrd(self):
        iteration_count = 0
        test_results_list = []
        no_coverage_increase = 0

        plrd = PLRD(project_dir=self.args.project_directory, source_code_file=self.args.source_code_file,
                              test_code_file=self.args.test_file_output_path,
                              llm_model=self.args.model, junit_version=self.args.junit_version)

        self.test_gen.initial_test_suite_analysis_AST()
        try:
            while (
                    self.test_gen.current_coverage[0] < (self.test_gen.target_coverage / 100)
                    and iteration_count < self.args.maximum_iterations
                    and no_coverage_increase < self.args.no_coverage_increase_iterations
            ):
                cur_line_cov = round(self.test_gen.current_coverage[0] * 100, 2)
                cur_branch_cov = round(self.test_gen.current_coverage[1] * 100, 2)
                self.logger.info(f"Current line Coverage: {cur_line_cov}%, branch coverage: {cur_branch_cov}%")
                g_label = f"g_{iteration_count}"
                f_label = f"f_{iteration_count}"
                logprefix = self.args.source_code_file.split("/")[-1].split(".")[0]

                time_start = time.time()
                prompt_dict, src_group = plrd.generate_test()
                self.test_gen.source_group = src_group
                generated_tests = plrd.generated_tests
                token_count = 1
                for method in generated_tests.keys():
                  for index, g_test in enumerate(generated_tests[method]):
                        if "new_imports_code" not in g_test:
                            g_test["test_code"] = ""
                            continue
                        test_result = self.test_gen.validate_test(g_test)
                        test_result["label"] = f"{method}_{index}"
                        test_results_list.append(test_result)

                # collect code coverage after generation phase
                self.test_gen.run_coverage()
                info_dict_gen = {
                    "status": "INFO",
                    "label": g_label,
                    "reason": time.time() - time_start,
                    "exit_code": token_count,
                    "stderr": "",
                    "stdout": "",
                    "test": "",
                    "line_coverage": round(self.test_gen.current_coverage[0] * 100, 2),
                    "branch_coverage": round(self.test_gen.current_coverage[1] * 100, 2)
                }
                test_results_list.append(info_dict_gen)

                if self.args.enable_fixing:
                    # a separate phase to fix the failed tests in current generation iteration
                    iter_num = self.args.enable_fixing
                    self.logger.info(f"Fixing failed tests using {iter_num} iterations.")
                    fix_results_list, fix_token_count = self.test_gen.fix_failed_tests(logprefix, f_label, iter_num, max_tokens=MAX_TOKENS_NUM)
                    token_count += fix_token_count
                    for fix_result in fix_results_list:
                        test_results_list.append(fix_result)

                    # collect coverage after fixing phase
                    self.test_gen.run_coverage()
                    info_dict_fix = {
                        "status": "INFO",
                        "label": f_label,
                        "reason": time.time() - time_start,
                        "exit_code": token_count,
                        "stderr": "",
                        "stdout": "",
                        "test": "",
                        "line_coverage": round(self.test_gen.current_coverage[0] * 100, 2),
                        "branch_coverage": round(self.test_gen.current_coverage[1] * 100, 2)
                    }
                    test_results_list.append(info_dict_fix)
                else:
                    self.logger.info("fixing phase is disabled.")

                if self.test_gen.current_coverage[0] < (self.test_gen.target_coverage / 100):
                    new_line_cov = round(self.test_gen.current_coverage[0] * 100, 2)
                    new_branch_cov = round(self.test_gen.current_coverage[1] * 100, 2)
                    if new_line_cov > cur_line_cov or new_branch_cov > cur_branch_cov:
                        line_cov_increase = new_line_cov - cur_line_cov
                        branch_cov_increase = new_branch_cov - cur_branch_cov
                        self.logger.info(f"Iteration {iteration_count} increased "
                                         f"line coverage {round(line_cov_increase, 2)}%, "
                                         f"branch coverage {round(branch_cov_increase, 2)}%")
                        no_coverage_increase = 0
                    else:
                        self.logger.info(
                            f"Iteration {iteration_count} cannot increase coverage.")
                        no_coverage_increase += 1

                iteration_count += 1
        except Exception as e:
            self.logger.error("iteration stops due to error: ", e)

        if self.test_gen.current_coverage[0] >= (self.test_gen.target_coverage / 100):
            self.logger.info(
                f"Reached above target coverage of {self.test_gen.target_coverage}% "
                f"(Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)) "
                f"in {iteration_count} iterations."
            )
        elif iteration_count == self.args.maximum_iterations:
            failure_message = (f"Reached maximum iteration limit without achieving desired coverage. "
                               f"Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                               f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)")
            self.logger.error(failure_message)
        elif no_coverage_increase == self.args.no_coverage_increase_iterations:
            failure_message = (f"Reached maximum iteration limit without improving coverage. "
                               f"Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                               f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)")
            self.logger.error(failure_message)

        file_name = self.args.source_code_file.split("/")[-1]
        file_name = file_name.split(".")[0]
        name_list = [file_name, "CAT", self.args.report_filepath]
        report_file = "_".join(name_list)
        report_path = f"../../result-files/{self.report_label}/"
        if not os.path.exists(report_path):
            os.makedirs(report_path)
        ReportGenerator.generate_report(test_results_list, report_path + report_file)
        self.logger.info("Report generated successfully at: " + report_path + report_file)

    def run_symprompt(self):
        iteration_count = 0
        test_results_list = []
        no_coverage_increase = 0

        symprompt = SymPrompt(project_dir=self.args.project_directory, source_code_file=self.args.source_code_file,
                              llm_model=self.args.model, junit_version=self.args.junit_version)
        generated_tests = symprompt.generated_tests

        self.test_gen.initial_test_suite_analysis_AST()
        try:
            while (
                    self.test_gen.current_coverage[0] < (self.test_gen.target_coverage / 100)
                    and iteration_count < self.args.maximum_iterations
                    and no_coverage_increase < self.args.no_coverage_increase_iterations
            ):
                cur_line_cov = round(self.test_gen.current_coverage[0] * 100, 2)
                cur_branch_cov = round(self.test_gen.current_coverage[1] * 100, 2)
                self.logger.info(f"Current line Coverage: {cur_line_cov}%, branch coverage: {cur_branch_cov}%")
                g_label = f"g_{iteration_count}"
                f_label = f"f_{iteration_count}"
                logprefix = self.args.source_code_file.split("/")[-1].split(".")[0]

                time_start = time.time()
                symprompt.generate_test()
                token_count = 1
                for method in generated_tests.keys():
                    for index, g_test in enumerate(generated_tests[method]):
                        test_result = self.test_gen.validate_test(g_test)
                        test_result["label"] = f"{method}_{index}"
                        test_results_list.append(test_result)

                # collect code coverage after generation phase
                self.test_gen.run_coverage()
                info_dict_gen = {
                    "status": "INFO",
                    "label": g_label,
                    "reason": time.time() - time_start,
                    "exit_code": token_count,
                    "stderr": "",
                    "stdout": "",
                    "test": "",
                    "line_coverage": round(self.test_gen.current_coverage[0] * 100, 2),
                    "branch_coverage": round(self.test_gen.current_coverage[1] * 100, 2)
                }
                test_results_list.append(info_dict_gen)

                if self.args.enable_fixing:
                    # a separate phase to fix the failed tests in current generation iteration
                    iter_num = self.args.enable_fixing
                    self.logger.info(f"Fixing failed tests using {iter_num} iterations.")
                    fix_results_list, fix_token_count = self.test_gen.fix_failed_tests(logprefix, f_label, iter_num, max_tokens=MAX_TOKENS_NUM)
                    token_count += fix_token_count
                    for fix_result in fix_results_list:
                        test_results_list.append(fix_result)

                    # collect coverage after fixing phase
                    self.test_gen.run_coverage()
                    info_dict_fix = {
                        "status": "INFO",
                        "label": f_label,
                        "reason": time.time() - time_start,
                        "exit_code": token_count,
                        "stderr": "",
                        "stdout": "",
                        "test": "",
                        "line_coverage": round(self.test_gen.current_coverage[0] * 100, 2),
                        "branch_coverage": round(self.test_gen.current_coverage[1] * 100, 2)
                    }
                    test_results_list.append(info_dict_fix)
                else:
                    self.logger.info("fixing phase is disabled.")

                if self.test_gen.current_coverage[0] < (self.test_gen.target_coverage / 100):
                    new_line_cov = round(self.test_gen.current_coverage[0] * 100, 2)
                    new_branch_cov = round(self.test_gen.current_coverage[1] * 100, 2)
                    if new_line_cov > cur_line_cov or new_branch_cov > cur_branch_cov:
                        line_cov_increase = new_line_cov - cur_line_cov
                        branch_cov_increase = new_branch_cov - cur_branch_cov
                        self.logger.info(f"Iteration {iteration_count} increased "
                                         f"line coverage {round(line_cov_increase, 2)}%, "
                                         f"branch coverage {round(branch_cov_increase, 2)}%")
                        no_coverage_increase = 0
                    else:
                        self.logger.info(
                            f"Iteration {iteration_count} cannot increase coverage.")
                        no_coverage_increase += 1

                iteration_count += 1
        except Exception as e:
            self.logger.error("iteration stops due to error: ", e)

        if self.test_gen.current_coverage[0] >= (self.test_gen.target_coverage / 100):
            self.logger.info(
                f"Reached above target coverage of {self.test_gen.target_coverage}% "
                f"(Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)) "
                f"in {iteration_count} iterations."
            )
        elif iteration_count == self.args.maximum_iterations:
            failure_message = (f"Reached maximum iteration limit without achieving desired coverage. "
                               f"Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                               f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)")
            self.logger.error(failure_message)
        elif no_coverage_increase == self.args.no_coverage_increase_iterations:
            failure_message = (f"Reached maximum iteration limit without improving coverage. "
                               f"Current Coverage: ({round(self.test_gen.current_coverage[0] * 100, 2)}%, "
                               f"{round(self.test_gen.current_coverage[1] * 100, 2)}%)")
            self.logger.error(failure_message)

        file_name = self.args.source_code_file.split("/")[-1]
        file_name = file_name.split(".")[0]
        name_list = [file_name, "symprompt", self.args.report_filepath]
        report_file = "_".join(name_list)
        report_path = f"../../result-files/{self.report_label}/"
        if not os.path.exists(report_path):
            os.makedirs(report_path)
        ReportGenerator.generate_report(test_results_list, report_path + report_file)
        self.logger.info("Report generated successfully at: " + report_path + report_file)

    def _log_test_result_debug(self, label: str, raw_generated_test, validation_result):
        """Log details about a generated test and its validation outcome for debugging.

        Uses safe truncation to avoid overwhelming logs. Handles None gracefully.
        """
        try:
            max_len = 2000
            raw_preview = str(raw_generated_test)
            if len(raw_preview) > max_len:
                raw_preview = raw_preview[:max_len] + "... (truncated)"
            if isinstance(validation_result, dict):
                status = validation_result.get("status", "UNKNOWN")
                err = (validation_result.get("stderr") or "")[:300]
                self.logger.debug(
                    "[TEST_RESULT] label=%s status=%s stderr_preview=%s raw_test_preview=\n%s",
                    label, status, err, raw_preview
                )
            else:
                preview = str(validation_result)
                if len(preview) > max_len:
                    preview = preview[:max_len] + "... (truncated)"
                self.logger.debug(
                    "[TEST_RESULT] label=%s invalid_result_type=%s result_preview=\n%s raw_test_preview=\n%s",
                    label, type(validation_result).__name__, preview, raw_preview
                )
        except Exception as e:
            self.logger.debug("Failed to log test result debug info: %s", e)
