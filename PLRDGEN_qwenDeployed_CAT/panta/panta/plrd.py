import logging
import os
import random
import subprocess
import re
from lance_logger import LanceLogger
from config_loader import get_settings
from jinja2 import Environment, StrictUndefined
from cfg.src.comex.codeviews.combined_graph.combined_driver import CombinedDriver, line_number_to_node_id_mapping
from cfg.src.comex.tree_parser.parser_driver import pre_process_src_code
from command_executor import CommandExecutor
from templates import TEST_CLASS_JUNIT_4_IMPORTS, TEST_CLASS_JUNIT_3_IMPORTS, TEST_CLASS_JUNIT_5_IMPORTS
from utils import read_file, strip_java_comments_and_blank_lines
from yaml_parser_utils import load_yaml
from model_invocation.llm_invocation import LLMInvocation
from utils import get_code_language,get_classes_with_topN_frequency
from constants_config import MAX_TOKENS_NUM
MAX_TESTS_PER_RUN = 4


def generate_paths(method):
    paths = method["paths"]
    candidate_paths = []
    for index, path in enumerate(paths):
        path_conditions_str = ""
        path_returns_str = ""
        for node in path["path"]:
            if node['conditional'] is not None:
                path_conditions_str += f"{node['statement']} is {node['conditional']}\n"
            if node['statement'].startswith('return'):
                path_returns_str += f"{node['statement'].replace('return', '').strip()}\n"

        path_str = ""
        if path_conditions_str:
            path_str += "when " + path_conditions_str
        if path_returns_str:
            path_str += "returns: " + path_returns_str
        candidate_paths.append((index, path_str))
    return candidate_paths


class PLRD:

    def __init__(self,
                 project_dir: str,
                 source_code_file: str,
                 test_code_file: str,
                 llm_model: str,
                 junit_version: int):

        self.prompt = {}
        self.project_dir = project_dir
        self.source_code_file = source_code_file
        self.test_code_file = test_code_file
        self.source_file_name = source_code_file.split("/")[-1]
        self.language = get_code_language(source_code_file)
        self.source_file = strip_java_comments_and_blank_lines(read_file(source_code_file))
        self.test_file = strip_java_comments_and_blank_lines(read_file(test_code_file))
        cfg_driver = CombinedDriver(src_language=self.language, src_code=self.source_file)
        self.cfg_obj = cfg_driver.file_obj
        self.cfg_node_to_line = cfg_driver.node_id_to_line_number
        self.methods_under_test_with_paths = self.extract_paths_for_each_method_under_test()
        self.focal_class_context = self.generate_focal_class_context()
        self.generated_tests = {}
        if junit_version == 3:
            self.test_context = self.extract_test_dependency() + f"\n{TEST_CLASS_JUNIT_3_IMPORTS}"
        elif junit_version == 5:
            self.test_context = self.extract_test_dependency() + f"\n{TEST_CLASS_JUNIT_5_IMPORTS}"
        else:
            self.test_context = self.extract_test_dependency() + f"\n{TEST_CLASS_JUNIT_4_IMPORTS}"

        self.logger = LanceLogger.initialize_logger(__name__)
        self.llm_invoker = LLMInvocation(model=llm_model)
        self.source_file_numbered = "\n".join(
            [f"{i + 1} {line}" for i, line in enumerate(self.source_file.split("\n"))]
        )
        self.test_file_numbered = "\n".join(
            [f"{i + 1} {line}" for i, line in enumerate(self.test_file.split("\n"))]
        )

    def extract_test_dependency(self):
        try:
            stdout, stderr, exit_code, time_of_command, command_duration = CommandExecutor.run_command(
                command="mvn dependency:list -DexcludeTransitive=true | grep ':test'", cwd=self.project_dir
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

    def generate_focal_class_context(self):
        src_code_lines = self.source_file.split('\n')
        clz_obj = self.cfg_obj["class_objects"][0]
        first_method = clz_obj['methods_under_test'][0]
        first_method_start_id = first_method['method_declaration']['id']
        first_method_start_line = self.cfg_node_to_line[first_method_start_id][0] - 1
        focal_context_lines = "\n".join(src_code_lines[:first_method_start_line])
        focal_context_lines = pre_process_src_code(self.language, focal_context_lines)
        return focal_context_lines

    def generate_focal_method_context(self, method):
        src_code_lines = self.source_file.split('\n')
        paths = method["paths"]
        method_calls_in_class = set()
        for index, path in enumerate(paths):
            for m in path['method_calls_within_class']:
                method_calls_in_class.add(m)

        methods_in_class = ""
        for method_call in method_calls_in_class:
            values = method_call.rsplit(',', 2)
            start_id = values[1].strip()
            end_id = values[2].strip()
            start_line = self.cfg_node_to_line[int(start_id)][0] - 1

            if end_id == "None":
                method_lines = "\n".join(src_code_lines[start_line:])
            else:
                end_line = self.cfg_node_to_line[int(end_id)][-1] - 1
                method_lines = "\n".join(src_code_lines[start_line:end_line])
            method_lines = pre_process_src_code(self.language, method_lines)

            methods_in_class += method_lines

        focal_method_nodes = method['method_declaration']['nodes']

        focal_start_line = self.cfg_node_to_line[focal_method_nodes[0]][0] - 1
        focal_end_line = self.cfg_node_to_line[focal_method_nodes[-1]][-1] - 1

        focal_method_lines = "\n".join(src_code_lines[focal_start_line:focal_end_line + 1])
        focal_method_lines = pre_process_src_code(self.language, focal_method_lines)
        return methods_in_class, focal_method_lines

    def extract_paths_for_each_method_under_test(self):
        # there may be multiple classes defined in the file, we focus on the outer class for now
        clz_obj = self.cfg_obj["class_objects"][0]
        methods_under_test = clz_obj["methods_under_test"]
        methods_with_paths = []
        for method in methods_under_test:
            name = method["method_declaration"]["name"]
            complexity = method["method_declaration"]["complexity"]
            method_label = f"{method['method_declaration']['name']}_{method['method_declaration']['id']}"
            method_value = method['method_declaration']['value']
            candidate_paths = generate_paths(method)
            method_calls, focal_method = self.generate_focal_method_context(method)
            methods_with_paths.append((name, complexity, method_label, method_value, candidate_paths,
                                       method_calls, focal_method))

        return methods_with_paths

    def generate_test(self, max_tokens=MAX_TOKENS_NUM):
        prompt_dict = {}
        src_group = []
        mtdrec = []
        for method in self.methods_under_test_with_paths:
            # method is (name, complexity, method_label, method_value, candidate_paths, method_calls, focal_method)
            method_label = method[2]
            pure_mtdname = method_label.rsplit("_",1)[0]
            if pure_mtdname in mtdrec:
                self.logger.info(f"plrd: Skip duplicate method {method_label}")
                continue
            mtdrec.append(pure_mtdname)
            self.generated_tests[pure_mtdname] = []
            self.prompt, src2append = self.build_prompt_cg_single(method)
            prompt_dict[pure_mtdname] = self.prompt
            src_group.extend(src2append)
            self.logger.info(f"plrd: Prompt for method {pure_mtdname}")
            generated_test = self.generate_test_by_prompt_llm(self.prompt, max_tokens)
            if 'new_tests' in generated_test and generated_test['new_tests']:
                self.generated_tests[pure_mtdname].extend(generated_test['new_tests'])
        return prompt_dict, src_group

    def generate_test_by_prompt_llm(self, prompt: dict, max_tokens=MAX_TOKENS_NUM):
        response, prompt_token_count, response_token_count = (
            self.llm_invoker.call_model(prompt=prompt,
                                        max_tokens=max_tokens))
        self.logger.info(f"Total token count for LLM {self.llm_invoker.model}: "
                         f"{prompt_token_count + response_token_count}")
        try:
            tests_dict = load_yaml(response, keys_fix_yaml=["test_code",
                                                            "test_name",
                                                            "test_behavior"], )
            if tests_dict is None:
                return {}
        except Exception as e:
            self.logger.error(f"Error during test generation: {e}")
            fail_details = {
                "status": "FAIL",
                "reason": f"Parsing error: {e}",
                "exit_code": None,  # No exit code as it's a parsing issue
                "stderr": str(e),
                "stdout": "",  # No output expected from a parsing error
                "test": response,  # Use the response that led to the error
            }
            # self.failed_test_runs.append(fail_details)
            tests_dict = {}

        return tests_dict

    def extractStrFromFile(self, file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                call_graph_paths_str = f.read()
            return call_graph_paths_str
        except FileNotFoundError:
            self.logger.warning(f"File {file_path} not found.")
            return ""
        except Exception as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            return ""

    def run_java_pathfinder(self, classpath, simple_class, method, depth=7, output_file="call_paths.txt"):
        # Ensure class name doesn't include file extension
        if simple_class.endswith(".java"):
            simple_class = os.path.splitext(simple_class)[0]
        # Ensure output directory exists if an absolute path is provided
        out_dir = os.path.dirname(output_file)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        cmd = [
            "java",
            "-jar",
            "/path/to/sootup-callgraph-pathfinder.jar",
            classpath,
            simple_class,
            method,
            str(depth),
            output_file,
        ]
        self.logger.info(f"Running command: {' '.join(cmd)}")
        # Remove any pre-existing output file to avoid reading stale results if generation fails
        try:
            if os.path.exists(output_file):
                os.remove(output_file)
                self.logger.debug(f"Removed pre-existing output file: {output_file}")
        except Exception as e:
            self.logger.warning(f"Failed to remove pre-existing output file {output_file}: {e}")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired as e:
            self.logger.error(f"Call graph tool timed out after 600s: {e}")
            # Ensure no stale/partial file remains
            try:
                if os.path.exists(output_file):
                    os.remove(output_file)
            except Exception:
                pass
            return ""
        except Exception as e:
            self.logger.error(f"Call graph tool execution error: {e}")
            try:
                if os.path.exists(output_file):
                    os.remove(output_file)
            except Exception:
                pass
            return ""
        if proc.returncode != 0:
            self.logger.error(
                "Call graph tool failed (code=%s). stderr tail: %s | stdout tail: %s",
                proc.returncode,
                (proc.stderr or "")[-300:].replace("\n", " "),
                (proc.stdout or "")[-300:].replace("\n", " "),
            )
            try:
                if os.path.exists(output_file):
                    os.remove(output_file)
            except Exception:
                pass
            return ""
        if not os.path.exists(output_file):
            self.logger.warning(
                "Call graph tool completed but output file missing. stdout tail: %s | stderr tail: %s",
                proc.stdout[-300:].replace("\n", " "),
                proc.stderr[-300:].replace("\n", " "),
            )
            return ""
        return self.extractStrFromFile(output_file)

    def build_prompt_cg_single(self,method) -> tuple[dict,list]:
        variables = {
            "source_file_name": self.source_file_name,
            "source_file_numbered": self.source_file_numbered,
            "test_file": self.test_file,
            "test_file_numbered": self.test_file_numbered,
            "language": self.language,
        }
        environment = Environment(undefined=StrictUndefined)
        try:
            system_prompt = environment.from_string(
                get_settings().test_generation_cg_single_prompt.system
            ).render(variables)

            cg_group = ""
            method_name_group = ""
            src_group = []
            src_group_content = []

            method_name = method[0]
            method_label = method[2]
            proj_name = self.project_dir.split("/")[-1]
            pure_method_name = method_label.rsplit("_", 1)[0]
            cg_ref_base = "/path/to/cg_info_defects4j/"
            method_name_group += method_name + ","
            pure_class_name = self.source_file_name.rsplit('.', 1)[0]
            try:
                classes_cp = os.path.join(self.project_dir, "target", "classes")
                if not os.path.isdir(classes_cp):
                    self.logger.warning(
                        f"Classes directory not found at %s. Skipping call graph guidance.", classes_cp
                    )
                else:
                    cg_ref = os.path.join(cg_ref_base, f"{proj_name}_{pure_class_name}_{pure_method_name}_cg_withdep.txt")
                    cg = ""
                    if os.path.exists(cg_ref):
                        self.logger.info(f"cg file located at: {cg_ref}, obtaining content...")
                        cg = self.extractStrFromFile(cg_ref)
                    cg_group += "Path Data for " + method_name + ":\n" + cg + "\n"
                    self.logger.info(f"Call util.get_classes_with_topN_frequency: {self.project_dir}, cg(too long to emit), {method_name}, 3")
                    cgsrc = get_classes_with_topN_frequency(self.project_dir, cg, method_name, 3)
                    src_group.extend(cgsrc)
            except Exception as e:
                self.logger.error(f"Call graph generation failed: {e}")
            
            self.logger.info(f"All related src files: {src_group}")
            for class_file in set(src_group):
                src_group_content.append(strip_java_comments_and_blank_lines(read_file(class_file)))

            #self.logger.info(f"PLRD part of prompt, {self.source_file_name}#{method_name_group}\n{self.test_file}\n{self.failed_test_runs_feedback}")
            src_group_content_str = "\n".join(src_group_content)
            user_prompt = environment.from_string(
                get_settings().test_generation_cg_single_prompt.user
            ).render(variables, related_source_files=src_group_content_str, call_graph_paths=cg_group, method_under_test=method_name_group)

            self.logger.debug(f"system_prompt: {system_prompt}")
            self.logger.debug(f"user_prompt: {user_prompt}")
        except Exception as e:
            logging.error(f"Error rendering prompt: {e}")
            return {"system": "", "user": ""}, []

        return {"system": system_prompt, "user": user_prompt}, src_group
