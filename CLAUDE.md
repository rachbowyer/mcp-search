# CLAUDE.md - AI Assistant Guidelines

## Project Overview



## Key Files



### Running Python Scripts with Conda

Always source the conda setup before activating the environment:

```bash
# Full command to run any Python script
source "${HOME}/conda/etc/profile.d/conda.sh" && conda activate mcp-search && python3 <script_name>
```


## Code Style Guidelines

- **Follow PEP 8**: Use PEP 8 style guide for Python code
  - Import order: standard library first, then third-party packages, with blank lines between groups
  - Naming conventions and spacing per PEP 8
  - **Line Length**: We are relaxed about line length - prioritize readability over strict adherence to 79/88 character limits
  - **IMPORTANT**: All imports must be at the top of the file. Never place import statements inside functions or code blocks
- **Type Hints**: Always include type hints for function parameters and return values
- **DRY Principle**: Keep code DRY (Don't Repeat Yourself) - except where it would reduce code quality or readability
- **No Magic Numbers**: Avoid hardcoded numbers and strings in code
  - Define constants at the top of the file with descriptive names
  - Examples: `MAX_RETRIES = 3`, `DEFAULT_TIMEOUT = 30`, `OUTPUT_DIR = 'data/'`
  - Applies to: file paths, thresholds, timeouts, retry counts, default values, etc.
  - Exception: Obvious mathematical constants (0, 1, -1) and loop indices are acceptable
- **Exception Handling**: Do not silently swallow exceptions
  - Generally, exceptions should be allowed to halt the code - fail fast
  - When catching exceptions for robustness, they MUST be logged or reported
  - Never use bare `except:` clauses or catch exceptions without handling them properly
- **DataFrame Immutability**: Do not modify DataFrames passed as function parameters
  - If a function needs to modify a DataFrame parameter, create a copy first using `.copy()`
  - Example: `result_df = input_df.copy()` before making modifications
  - This prevents unexpected side effects and makes code behavior more predictable
  - Caller code should not have its DataFrames modified by functions it calls
- **Context Managers**: Use context managers for resource management
  - Always use `with` statements for database connections, file handles, and other resources that need cleanup
  - Example: `with get_snowpark_connection() as session:` instead of manual `session.close()`
  - This ensures resources are properly released even if exceptions occur
- **Comments**: Avoid obvious or redundant comments
  - Good: Top-level comments explaining code structure or architecture
  - Good: Comments that help avoid bugs or explain non-obvious behavior
  - Acceptable: Comments explaining cryptic code (but prefer clearer code instead)
  - Avoid: Comments that restate what the code obviously does (e.g., `# Delete rows` before a DELETE query)
  - Avoid: Comments with values that must be maintained separately from code (violates DRY)
  - Prefer small, well-named functions over comments explaining large code blocks
- **Readability Over Cleverness**: Prefer clear, readable code over clever one-liners
  - Use explicit library functions instead of obscure language tricks
  - Example: Use `pd.isna(value)` instead of `value != value` for NaN checks
  - If code requires a comment to explain what it does, consider rewriting it more clearly
  - Exception: Well-known Python idioms that are easily discoverable are acceptable (e.g., `[::-1]` to reverse, `x, y = y, x` to swap)
  - The test: could a developer unfamiliar with the trick easily look it up or figure it out? IEEE 754 floating-point quirks fail this test; slice syntax passes it
- **Default Parameters**: Use default parameters sparingly and only when there is a natural default
  - Good: `timeout=30` (30 seconds is a natural default timeout)
  - Good: `verbose=False` (silent by default is natural)
  - Bad: `dataset="BVD"` (no natural default - caller should always specify)
  - Bad: `purpose="TRAIN"` (no natural default - could easily be VALIDATION or TEST)
  - When in doubt, require the parameter and pass constants explicitly at call sites

## Important for Long Sessions

- **Re-read CLAUDE.md Regularly**: During long coding sessions, re-read this CLAUDE.md file periodically to refresh understanding of project guidelines and conventions. This helps maintain consistency and adherence to project standards throughout extended work sessions.


## Code Quality Checks

- **Pylance Type Checking**: CRITICAL - Type checking is a mandatory part of code quality
  - Pylance diagnostics are automatically provided via `<post-tool-use-hook><ide_diagnostics>` after file edits
  - **IMPORTANT**: This ONLY works if the user has the file open in their IDE
  - If you edit a file and do NOT receive diagnostics in the post-tool-use-hook:
    1. STOP and ask the user to open the file in their IDE
    2. Wait for the user to confirm the file is open
    3. Then proceed with your work
  - Once diagnostics are available, fix any type checking issues immediately before proceeding
  - Always ensure proper type hints for function parameters and return values
- **PEP 8 Compliance**: Code should conform to PEP 8 standards
  - Verify compliance using flake8
  - Run `flake8 src/` to check all source files
  - Address any style violations before finalizing changes
  - **Exception**: Ignore E501 line length violations - longer lines are acceptable for readability