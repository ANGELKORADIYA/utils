import os
import ast
import re
import pathspec
import argparse
from typing import List, Set, Dict

def load_gitignore() -> pathspec.PathSpec:
    """Load gitignore patterns if they exist. Return None if no .gitignore found."""
    if os.path.exists(".gitignore"):
        with open(".gitignore", "r") as gitignore_file:
            gitignore_patterns = gitignore_file.read().splitlines()
            print("Loaded .gitignore patterns:")
            print(gitignore_patterns)  # Debug print
            return pathspec.PathSpec.from_lines("gitwildmatch", gitignore_patterns)
    return None

def get_python_imports(file_path: str) -> Set[str]:
    """Extract Python imports from a Python file."""
    imports = set()
    try:
        with open(file_path, "r") as file:
            tree = ast.parse(file.read(), filename=file_path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for name in node.names:
                        imports.add(name.name)
                elif isinstance(node, ast.ImportFrom):
                    imports.add(node.module)
    except Exception as e:
        print(f"Error reading Python file {file_path}: {e}")
    return imports

def get_js_imports(file_path: str) -> Set[str]:
    """Extract Node.js imports from a JavaScript file."""
    imports = set()
    try:
        with open(file_path, "r") as file:
            content = file.read()
            # Match require statements
            requires = re.findall(r'require\(["\'](.*?)["\']\)', content)
            imports.update(requires)
            # Match ES6 imports
            es6_imports = re.findall(r'import .*? from ["\'](.*?)["\']', content)
            imports.update(es6_imports)
    except Exception as e:
        print(f"Error reading JavaScript file {file_path}: {e}")
    return imports

def generate_install_command(dependencies: Set[str], language: str) -> str:
    """Generate the install command based on dependencies and language."""
    if not dependencies:
        return ""
    
    if language == "python":
        return f"pip install {' '.join(dependencies)}"
    elif language == "node":
        return f"npm install {' '.join(dependencies)}"
    return ""

def scan_directory_for_dependencies(directory: str, gitignore_spec: pathspec.PathSpec) -> Dict[str, Dict[str, Set[str]]]:
    """Scan the directory for Python and Node.js files and return dependencies."""
    folder_dependencies = {"python": {}, "node": {}}

    for root, _, files in os.walk(directory):
        relative_path = os.path.relpath(root, directory)
        # print(f"Checking if {relative_path} matches any .gitignore patterns...")
        if gitignore_spec and gitignore_spec.match_file(relative_path.lstrip("./")):
            print(f"Skipping {relative_path} due to .gitignore")  # Debug print
            continue  # Skip ignored directories

        python_deps = set()
        node_deps = set()

        for file in files:
            file_path = os.path.join(root, file)

            if file.endswith(".py"):
                python_deps.update(get_python_imports(file_path))
            elif file.endswith((".js", ".mjs", ".jsx")):
                node_deps.update(get_js_imports(file_path))

        if python_deps:
            folder_dependencies["python"][root] = python_deps
        if node_deps:
            folder_dependencies["node"][root] = node_deps

    return folder_dependencies


def save_dependencies_to_file(dependencies: Dict[str, Dict[str, Set[str]]], output_file: str):
    """Save the dependencies to a file."""
    try:
        with open(output_file, 'w') as file:
            for lang, folders in dependencies.items():
                if not folders:
                    continue
                file.write(f"{lang.upper()} Install Commands:\n")
                for folder, deps in folders.items():
                    install_command = generate_install_command(deps, lang)
                    if install_command:
                        file.write(f"Folder: {folder}\nInstall Command: {install_command}\n\n")
        print(f"Dependencies saved to {output_file}")
    except Exception as e:
        print(f"Error saving to file: {e}")

def print_dependencies(dependencies: Dict[str, Dict[str, Set[str]]]):
    """Print the dependencies to the console."""
    for lang, folders in dependencies.items():
        if not folders:
            continue
        print(f"{lang.upper()} Install Commands:")
        for folder, deps in folders.items():
            install_command = generate_install_command(deps, lang)
            if install_command:
                print(f"Folder: {folder}\nInstall Command: {install_command}\n")

def main(args):
    # Argument parsing
    # parser = argparse.ArgumentParser(description="Import Dependencies Collector")
    # parser.add_argument("directory", help="Directory to scan for dependencies", default=".")
    # parser.add_argument("--output", help="Output file to save the install commands", default=None)
    # args = parser.parse_args()
    
    gitignore_spec = load_gitignore()
    # Scan the directory for dependencies
    all_folder_dependencies = scan_directory_for_dependencies(args, gitignore_spec)

    if type(args)=="object" and args.output:
        save_dependencies_to_file(all_folder_dependencies, args.output)
    else:
        print_dependencies(all_folder_dependencies)

if __name__ == "__main__":
    main("./")