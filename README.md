## OWL4Humans: an OWL2 normalizer for humans

`owl4humans` turns an OWL/RDF ontology into a stable, nicely formatted Turtle file that’s easier to read, review, and diff in Git.

It’s meant for ontologies you’d reasonably inspect by eye: for example [org](https://www.w3.org/ns/org#) is a good fit (less than 400 lines after normalization), while [Apollo-SV](https://raw.githubusercontent.com/ApolloDev/apollo-sv/main/apollo_sv.owl) is not (an infectious disease ontology of 25K+ lines).

Under the hood it uses:

- **Apache Jena `riot`**: for stable, formatted Turtle output (`--formatted=turtle`).
- **`normalize-owl.py`**: a Python wrapper that runs `riot` and post-processes the output to improve readability.

## Files in this directory

- **`normalize-owl.py`**: Script that invokes Jena `riot` and then normalizes the output.
- **`init.ps1`**: Convenience script to download/configure Apache Jena and expose its `bat` tools on `PATH` (only needed at installation time, and afterwards once per terminal session if you want to run Jena BATs manually).
- **`apache-jena-5.6.0/`**: Local Jena distribution used by both the BAT scripts and `normalize-owl.py`.

## Prerequisites

- **Java**: JDK or JRE on your `PATH` (for Apache Jena).
- **Python**: Python 3.x (standard library only; no extra packages required for `normalize-owl.py`).
- **Git / editor**: Optional, just for normal project work.

## Installation

Before using the normalization tools, run `init.ps1` **once** to download and set up Apache Jena:

From the `owl4humans` directory:

```ps1
pwsh .\init.ps1
```

What `init.ps1` does:

- Ensures Python dependencies are synced via `uv sync` (idempotent; safe to re-run).
- Downloads and unzips `apache-jena-5.6.0` under this directory if it is not already present.
- Sets `JENA_HOME` and appends the `bat` subdirectory to your current PowerShell session’s `PATH`.

> **Note**: After installation, `normalize-owl.py` locates the Jena distribution relative to its own directory (`apache-jena-5.6.0`) and **does not require any environment variables** (`JENA_HOME`, etc.) to be set in subsequent sessions.

## Running the normalization script (recommended)

> **Prerequisite**: Ensure you have run `init.ps1` at least once (see [Installation](#installation)) to download Apache Jena and set up the prerequisites.

From the `owl4humans` directory:

```ps1
uv run .\normalize-owl.py ..\Ontology\my-ontology.ttl
```

This:

- Reads the input file you provide.
- Invokes Apache Jena’s `riot` with `--formatted=turtle`.
- Writes the prettified Turtle **next to the input** as `my-ontology-4humans.ttl`.
- Post-processes the Turtle (e.g., replacing verbose `rdf:type` with `a`, tightening some list formatting) for better readability.
- Performs a final validation of the normalized output using Apache Jena's `riot` (after post-processing).

To override the output path:

```ps1
python .\normalize-owl.py ..\Ontology\my-ontology.ttl --output ..\Ontology\my-ontology-4humans.ttl
```

### Folder input (merge then normalize)

You can also pass a folder. All `.ttl` and `.owl` files are gathered recursively and merged using `riot` into a Turtle file named after the folder (in the folder's parent directory). That merged file is then normalized.

```ps1
python .\normalize-owl.py ..\Ontology\modules
```

This:

- Merges `..\Ontology\modules\**\*.ttl` and `..\Ontology\modules\**\*.owl` into `..\Ontology\modules.ttl`.
- Writes the normalized output to `..\Ontology\modules-4humans.ttl`.

To override the merged output path:

```ps1
python .\normalize-owl.py ..\Ontology\modules --output-merged ..\Ontology\temp\modules-merged.ttl
```

### Watch mode

`normalize-owl.py` can watch the input path and regenerate the pretty Turtle whenever the source changes:

```ps1
python .\normalize-owl.py ..\Ontology\my-ontology.ttl --watch
```

- Watches the input path you provide.
- Re-runs the conversion whenever the input file’s modification time is newer than the output’s (polling once per second).

For folders, watch mode detects file changes, additions, and removals inside the folder tree and re-runs the merge + normalization step.

---

## Using Apache Jena BATs manually (optional)

If you also want to run Jena BAT commands yourself (e.g., `riot.bat`, `sparql.bat`) instead of (or complementary to) going through `normalize-owl.py`, you need to set up the environment variables in your current PowerShell session.

> **Prerequisite**: Ensure you have run `init.ps1` at least once (see [Installation](#installation)) to download Apache Jena.

From the `owl4humans` directory, run `init.ps1` **once per terminal session** to set up `JENA_HOME` and add the `bat` directory to your `PATH`:

```ps1
pwsh .\init.ps1
```

After running `init.ps1` in your session, you can use Jena commands directly, for example:

```ps1
riot.bat --formatted=turtle ..\Ontology\my-ontology.ttl > ..\Ontology\my-ontology-4humans.ttl
```

> **Note**: This per-session environment setup is **only required if you want to invoke the BAT tools yourself**. For the normal workflow (`python normalize-owl.py`), **no environment variables need to be set** after the initial installation.

