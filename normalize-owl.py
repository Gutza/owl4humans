from __future__ import annotations

import subprocess
import sys
from pathlib import Path
import argparse
import time
import re

def main() -> int:
    parser = argparse.ArgumentParser(description="Convert an OWL file to a pretty RDF/Turtle file.")
    parser.add_argument("input", type=Path, help="The input OWL file to convert.")
    parser.add_argument("--output", type=Path, help="The output RDF/Turtle file to create.")
    parser.add_argument("--watch", action="store_true", help="Watch the input file and convert it to the target file on change.")
    args = parser.parse_args()

    input_path = Path(args.input)
    if args.output is None:
        output_path = input_path.with_name(f"{input_path.stem}-4humans.ttl")
    else:
        output_path = Path(args.output)

    if input_path.resolve() == output_path.resolve():
        print("Output path must be different from the input path. Pass --output to override.", file=sys.stderr)
        return 1

    if args.watch:
        return watch_path(input_path, output_path)

    return convert_owl(input_path, output_path)

def watch_path(input_path: Path, output_path: Path) -> int:
    while True:
        if input_path.is_file():
            input_file_modified_time = input_path.stat().st_mtime
            if output_path.is_file():
                output_file_modified_time = output_path.stat().st_mtime
            else:
                output_file_modified_time = 0
            if input_file_modified_time <= output_file_modified_time:
                time.sleep(1)
                continue
            if convert_owl(input_path, output_path) != 0:
                print(f"Failed to convert {input_path} to {output_path}", file=sys.stderr)
                return 1
            print(f"Converted {input_path} to {output_path} at {time.strftime('%Y-%m-%d %H:%M:%S')}")
            time.sleep(1)
        else:
            print(f"Waiting for {input_path} to be created...")
            while not input_path.is_file():
                time.sleep(1)

def run_jena_command(jena_command: list[str], output_path: Path | None = None) -> int:
    script_dir = Path(__file__).resolve().parent
    jena_home = script_dir / "apache-jena-5.6.0"
    jena_lib = jena_home / "lib"
    logging_cfg = jena_home / "log4j2.properties"

    if not jena_home.is_dir():
        print(f"Apache Jena home not found: {jena_home}", file=sys.stderr)
        return 1
    if not jena_lib.is_dir():
        print(f"Apache Jena lib directory not found: {jena_lib}", file=sys.stderr)
        return 1
    if not logging_cfg.is_file():
        print(f"Apache Jena logging config not found: {logging_cfg}", file=sys.stderr)
        return 1

    java_cmd = [
        "java",
        f"-Dlog4j.configurationFile={logging_cfg}",
        "-cp",
        str(jena_lib / "*")
    ] + jena_command

    try:
        if output_path is None:
            result = subprocess.run(java_cmd, check=True, stderr=sys.stderr)
        else:
            with output_path.open("w", encoding="utf-8", newline="\n") as output_file:
                result = subprocess.run(java_cmd, check=True, stdout=output_file, stderr=sys.stderr)
    except FileNotFoundError as exc:
        print(f"Failed to execute Java: {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as exc:
        print(f"Riot failed with exit code {exc.returncode}", file=sys.stderr)
        return exc.returncode

    return result.returncode

def convert_owl(input_path: Path, output_path: Path) -> int:
    if not input_path.is_file():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 1

    # We run Apache Jena's riot twice because it always reverses the order of the
    # RDF statements, so running it twice reverses it back to the original order.
    #
    # This is extraordinarily wasteful (especially in prettified mode), but we're only
    # running it on ontologies, not on entire RDF graphs, so it's not a big deal in practice.

    temp_file = output_path.with_suffix(".tmp.ttl")

    if run_jena_command(
        ["riotcmd.riot", "--formatted=turtle", str(input_path)],
        temp_file
    ) != 0:
        print(f"Failed to convert {input_path} to {temp_file}", file=sys.stderr)
        return 1

    if run_jena_command(
        ["riotcmd.riot", "--formatted=turtle", str(temp_file)],
        output_path
    ) != 0:
        print(f"Failed to convert {temp_file} to {output_path}", file=sys.stderr)
        return 1

    if temp_file.is_file():
        temp_file.unlink()

    if post_process_output(output_path) != 0:
        print(f"Failed to post-process output: {output_path}", file=sys.stderr)
        return 1

    if run_jena_command(
        ["riotcmd.riot", "--validate", "--strict", str(output_path)]
    ) != 0:
        print(f"Post-processed output is not valid! {output_path}", file=sys.stderr)
        return 1

    return 0

def post_process_output(output_path: Path) -> int:
    with output_path.open("r", encoding="utf-8") as output_file:
        output_content = output_file.read()

    output_content = re.sub(r"(\s+)\w+:type(\s+)", r" a ", output_content)

    output_content = re.sub(
        r"\]\n\s+\)",  # match: ']\n    )'
        "] )",         # replace: '] )'
        output_content,
        flags=re.MULTILINE
    )

    output_content = re.sub(
        r"\)\n\s+\] \.$", # match: ')\n    ] .'
        ") ] .",         # replace: ') ] .'
        output_content,
        flags=re.MULTILINE
    )

    output_content = re.sub(
        r"\n\s+\]\s*;$", # match: '\n   ] ;'
        " ];",           # replace: ' ];'
        output_content,
        flags=re.MULTILINE
    )

    with output_path.open("w", encoding="utf-8", newline="\n") as output_file:
        output_file.write(output_content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
