"""Tests for validate.py and sync.py.

    python3 -m unittest discover -s .skills/scripts -p 'test_*.py'

Each check is exercised against a small scaffold built in a temporary folder,
so the tests do not depend on this repository's own content. One test at the
end validates the repository the tests live in.
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sync  # noqa: E402
import validate  # noqa: E402
from validate import Validator, YamlError, parse_yaml  # noqa: E402

TOKEN = "{{" + "%s" + "}}"  # built here so the file never looks like it holds placeholders


def write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")
    return path


def edit(root: Path, relative: str, old: str, new: str) -> None:
    path = root / relative
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {relative}"
    path.write_text(text.replace(old, new), encoding="utf-8")


def quiet(function, *args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return function(*args)


CONFIG = """
schema_version: 2

scaffold:
  mode: template
  placeholders:
    PROJECT_NAME: The project's name.
    TEST_CMD: The command that runs the tests.

workspace:
  entry_point: SKILLS.md
  default_branch: main

assistants:
  claude:
    enabled: true
    adapter: CLAUDE.md
    skills_dir: .claude/skills
    agents_dir: .claude/agents
  plain:
    enabled: true
    adapter: AGENTS.md
  unused:
    enabled: false

api:
  credential_env_vars: [EXAMPLE_API_KEY]

registry:
  rules:
    - path: .skills/rules/core.md
      prefix: CR
  agents:
    - .skills/agents/reviewer.md
  prompts:
    - .skills/prompts/fix.prompt.md
  skills:
    - .skills/prompts/skills/demo
  docs:
    - docs/adr/README.md

commands:
  test: "{{TEST_CMD}}"
  build: ""

gates:
  - test

protected:
  - path: .env.example
    rule: Names only, never values.

validation:
  max_lines:
    entry_point: 30
"""


def build(root: Path) -> Path:
    """Write a minimal scaffold that passes every check in template mode."""
    write(root, ".skills/config.yaml", CONFIG)
    write(root, "SKILLS.md", """
        # {{PROJECT_NAME}}

        Run `{{TEST_CMD}}` before submitting.

        - [config](.skills/config.yaml)
        - [core rules](.skills/rules/core.md)
        - [reviewer](.skills/agents/reviewer.md)
        - [fix](.skills/prompts/fix.prompt.md)
        - [demo skill](.skills/prompts/skills/demo/SKILL.md)
        """)
    write(root, ".skills/rules/core.md", """
        # Core rules

        - **CR-01** — Tell the truth.
        - **CR-02** — Run the tests (see CR-01).
        """)
    write(root, ".skills/agents/reviewer.md", """
        ---
        name: reviewer
        description: Reviews a change. Use when a diff is ready.
        ---

        # Reviewer

        ## Use when

        A diff is ready.

        ## Inputs

        The diff.

        ## Procedure

        Check it against CR-01.

        ## Output

        A verdict.

        ## Must not

        Approve without reading.
        """)
    write(root, ".skills/prompts/fix.prompt.md", """
        # Fix a bug

        ## Inputs

        The symptom.

        ## Steps

        1. Reproduce it.

        ## Output

        The fix.
        """)
    write(root, ".skills/prompts/skills/demo/SKILL.md", """
        ---
        name: demo
        description: Demonstrates a skill. Use when testing the validator.
        ---

        # Demo

        Run `scripts/run.py`. See [the notes](notes.md).
        """)
    write(root, ".skills/prompts/skills/demo/notes.md", "# Notes\n\nNothing yet.\n")
    write(root, ".skills/prompts/skills/demo/scripts/run.py", "print('demo')\n")
    write(root, "CLAUDE.md", "# Claude\n\n@SKILLS.md\n@.skills/rules/core.md\n")
    write(root, "AGENTS.md", "# Agents\n\nRead SKILLS.md and .skills/rules/core.md first.\n")
    write(root, "README.md", "# Project\n\nSee [the index](SKILLS.md).\n")
    write(root, "CONTRIBUTING.md", "# Contributing\n\nFollow [the rules](.skills/rules/core.md).\n")
    write(root, "CHANGELOG.md", """
        # Changelog

        ## [Unreleased]

        ## [0.1.0] - 2026-01-02

        - First release.
        """)
    write(root, "docs/adr/README.md", """
        # Decisions

        | Record | Title | Status |
        |--------|-------|--------|
        | [0001](0001-record-decisions.md) | Record decisions | Accepted |
        """)
    write(root, "docs/adr/template.md", """
        # NNNN. Title

        - Status: Proposed
        - Date: YYYY-MM-DD

        ## Context

        ## Decision
        """)
    write(root, "docs/adr/0001-record-decisions.md", """
        # 0001. Record decisions

        - Status: Accepted
        - Date: 2026-01-02

        ## Context

        We forget why.

        ## Decision

        Write it down.
        """)
    write(root, "docs/runbooks/handoffs/template.md", """
        # Handoff: title

        ## Goal

        ## Next steps
        """)
    write(root, ".env.example", "# Names only.\nEXAMPLE_API_KEY=\nPORT=3000\n")
    quiet(sync.main, ["--root", str(root)])
    return root


def adopt(root: Path) -> None:
    """Turn the template fixture into an adopted repository."""
    edit(root, ".skills/config.yaml", "mode: template", "mode: adopted")
    edit(root, ".skills/config.yaml", TOKEN % "TEST_CMD", "make test")
    edit(root, "SKILLS.md", TOKEN % "PROJECT_NAME", "Acme")
    edit(root, "SKILLS.md", TOKEN % "TEST_CMD", "make test")


def findings(root: Path) -> list[validate.Finding]:
    return Validator(root).run()


def git(root: Path, *args: str) -> None:
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(root), *identity, *args], check=True, capture_output=True)


def commit(root: Path) -> None:
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "state")


class RepoCase(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = build(Path(temp.name).resolve())

    def assertFinding(self, code: str, text: str = "", level: str = "error", path: str = "") -> None:
        found = findings(self.root)
        for finding in found:
            if finding.code == code and finding.level == level and text in finding.message and path in finding.path:
                return
        listing = "\n".join(finding.render() for finding in found) or "(no findings)"
        self.fail(f"expected {level} [{code}] containing {text!r} at {path!r}; got:\n{listing}")

    def assertClean(self) -> None:
        found = findings(self.root)
        self.assertEqual([], [finding.render() for finding in found])


# ---------------------------------------------------------------------------


class YamlSubsetTests(unittest.TestCase):
    def test_mappings_lists_and_scalars(self) -> None:
        data = parse_yaml(textwrap.dedent("""
            # a comment
            name: demo   # trailing comment
            count: 3
            ratio: 0.5
            version: 2.0.0
            on_by_default: true
            nothing: null
            also_nothing:
            nested:
              deep:
                value: yes-please
            items:
              - one
              - two
            entries:
              - path: a/b.md
                prefix: AB
              - path: c.md
                prefix: CD
        """))
        self.assertEqual("demo", data["name"])
        self.assertEqual(3, data["count"])
        self.assertEqual(0.5, data["ratio"])
        self.assertEqual("2.0.0", data["version"])
        self.assertIs(True, data["on_by_default"])
        self.assertIsNone(data["nothing"])
        self.assertIsNone(data["also_nothing"])
        self.assertEqual("yes-please", data["nested"]["deep"]["value"])
        self.assertEqual(["one", "two"], data["items"])
        self.assertEqual([{"path": "a/b.md", "prefix": "AB"}, {"path": "c.md", "prefix": "CD"}], data["entries"])

    def test_quoted_strings(self) -> None:
        data = parse_yaml(textwrap.dedent(r"""
            double: "a: b # not a comment \"quoted\" \\ tab\t"
            single: 'it''s {{HERE}}'
            empty: ""
            number_as_text: "42"
        """))
        self.assertEqual('a: b # not a comment "quoted" \\ tab\t', data["double"])
        self.assertEqual("it's {{HERE}}", data["single"])
        self.assertEqual("", data["empty"])
        self.assertEqual("42", data["number_as_text"])

    def test_one_line_lists_and_empty_collections(self) -> None:
        data = parse_yaml('a: [x, "y, z", 3, true]\nb: []\nc: {}\nd: [one,]  # comment\n')
        self.assertEqual(["x", "y, z", 3, True], data["a"])
        self.assertEqual([], data["b"])
        self.assertEqual({}, data["c"])
        self.assertEqual(["one"], data["d"])

    def test_block_scalars(self) -> None:
        data = parse_yaml(textwrap.dedent("""
            literal: |
              line one
                indented
              # not a comment

              line two
            folded: >
              one
              two

              three
            stripped: |-
              no newline
            after: done
        """))
        self.assertEqual("line one\n  indented\n# not a comment\n\nline two\n", data["literal"])
        self.assertEqual("one two\nthree\n", data["folded"])
        self.assertEqual("no newline", data["stripped"])
        self.assertEqual("done", data["after"])

    def test_plain_value_may_continue_on_deeper_lines(self) -> None:
        data = parse_yaml("rule: Do not touch this file;\n  ask the owner first.\nnext: 1\n")
        self.assertEqual("Do not touch this file; ask the owner first.", data["rule"])
        self.assertEqual(1, data["next"])

    def test_list_may_sit_at_the_same_indent_as_its_key(self) -> None:
        data = parse_yaml("gates:\n- test\n- lint\nother: x\n")
        self.assertEqual({"gates": ["test", "lint"], "other": "x"}, data)

    def test_list_items_that_are_mappings_or_nested(self) -> None:
        data = parse_yaml("- a: 1\n  b:\n    - x\n-\n  c: 2\n- plain\n- https://example.com/x\n")
        self.assertEqual([{"a": 1, "b": ["x"]}, {"c": 2}, "plain", "https://example.com/x"], data)

    def test_leading_document_marker_and_empty_input(self) -> None:
        self.assertEqual({"a": 1}, parse_yaml("---\na: 1\n"))
        self.assertIsNone(parse_yaml("# only a comment\n\n"))

    def test_refuses_what_other_parsers_read_differently(self) -> None:
        cases = {
            "a:\n\tb: 1\n": "tab",
            "a: 1\na: 2\n": "twice",
            "a: &anchor x\n": "quote this value",
            "a: *alias\n": "quote this value",
            "a: !tag x\n": "quote this value",
            "a: {b: c}\n": "quote this value",
            "a: {{NAME}}\n": "quote this value",
            "a: yes\n": "read differently",
            "a: Off\n": "read differently",
            "a: 2026-01-02\n": "read differently",
            "a: 010\n": "read differently",
            "a: 12:30\n": "read differently",
            "a: b: c\n": "contains ': '",
            "a: 'open\n": "never closed",
            'a: "x" y\n': "after the closing quote",
            "a: [1, 2\n": "one line",
            "a: [[1]]\n": "nested",
            "a: [1 2, 3]x\n": "one line",
            "a: 1\n---\nb: 2\n": "more than one document",
            "a:\n    b: 1\n  c: 2\n": "indentation",
            "a: 1\n  b: 2\n": "new key or item",
            "just some words\n": "expected 'key: value'",
            'a: "bad \\q escape"\n': "unsupported escape",
            "a: text\n  - item\n": "new key or item",
        }
        for text, fragment in cases.items():
            with self.subTest(text=text):
                with self.assertRaises(YamlError) as caught:
                    parse_yaml(text)
                self.assertIn(fragment, str(caught.exception))

    def test_agrees_with_a_full_yaml_parser_when_one_is_installed(self) -> None:
        try:
            import yaml  # type: ignore[import-not-found]
        except ImportError:
            self.skipTest("PyYAML is not installed")
        samples = [textwrap.dedent(CONFIG)]
        real = validate.find_root(Path(__file__).parent)
        if real is not None:
            samples.append((real / validate.CONFIG_PATH).read_text(encoding="utf-8"))
        for text in samples:
            self.assertEqual(yaml.safe_load(text), parse_yaml(text))


class MarkdownHelperTests(unittest.TestCase):
    def test_links_are_found_outside_code_only(self) -> None:
        text = textwrap.dedent("""
            See [one](a.md) and ![image](b.png "title") and `[not](code.md)`.

            ```
            [not](fenced.md)
            ```

            ~~~~
            ```
            [not](still-fenced.md)
            ~~~~

            [ref]: c.md
            [nested [brackets]](<d e.md>)
        """)
        self.assertEqual(["a.md", "b.png", "c.md", "d e.md"], [target for _, target in validate.link_targets(text)])

    def test_links_may_wrap_and_comments_and_indented_code_do_not_count(self) -> None:
        text = (
            "Read [a long\nname](wrapped.md) and `code\nspan [no](a.md)` then\n[two](two.md).\n\n"
            "<!-- [no](b.md)\n\n[no](c.md) -->\n\n"
            "Text:\n\n    [no](d.md)\n    [no](e.md)\n\n"
            "- item\n\n    [nested](nested.md)\n    - deeper [item](item.md)\n\n"
            "`<!--` is not a comment [three](three.md)\n\n"
            "- stray ` mark\n- [four](four.md) and ` again\n"
        )
        self.assertEqual(
            [(2, "wrapped.md"), (4, "two.md"), (17, "nested.md"), (18, "item.md"), (20, "three.md"), (23, "four.md")],
            validate.link_targets(text),
        )

    def test_heading_anchors_match_github(self) -> None:
        text = "# Title\n\n## Use `code` & more!\n\n## Same\n\n## Same\n\n## A [link](x.md) here\n\n## snake_case kept\n"
        self.assertEqual(
            {"title", "use-code--more", "same", "same-1", "a-link-here", "snake_case-kept"},
            validate.heading_slugs(text),
        )

    def test_front_matter(self) -> None:
        self.assertEqual(({"name": "x"}, None), validate.parse_front_matter("---\nname: x\n---\n# T\n"))
        self.assertEqual((None, None), validate.parse_front_matter("# No front matter\n"))
        self.assertIn("never closed", validate.parse_front_matter("---\nname: x\n")[1] or "")
        self.assertIn("front matter", validate.parse_front_matter("---\n- a\n---\n")[1] or "")


class CleanFixtureTests(RepoCase):
    def test_template_fixture_has_no_findings(self) -> None:
        self.assertClean()

    def test_adopted_fixture_has_no_findings(self) -> None:
        adopt(self.root)
        self.assertClean()


class ConfigTests(RepoCase):
    def test_missing_config(self) -> None:
        (self.root / ".skills/config.yaml").unlink()
        self.assertFinding("CFG", "missing")

    def test_config_outside_the_subset(self) -> None:
        edit(self.root, ".skills/config.yaml", "default_branch: main", "default_branch: {a: b}")
        self.assertFinding("CFG", "outside the supported YAML subset")

    def test_mode_must_be_template_or_adopted(self) -> None:
        edit(self.root, ".skills/config.yaml", "mode: template", "mode: half-done")
        self.assertFinding("CFG", "'scaffold.mode'")

    def test_a_config_from_another_version_gets_one_message_that_says_what_to_do(self) -> None:
        # An older config differs in every section. A dozen findings, each
        # describing a symptom, would send the reader fixing them one by one.
        (self.root / ".skills/config.yaml").write_text(
            "project: old\nversion: 0.1.0\npaths:\n  rules:\n    - .skills/rules/coding-standards.md\n",
            encoding="utf-8",
        )
        found = findings(self.root)
        self.assertEqual(1, len(found), [finding.render() for finding in found])
        self.assertEqual("CFG", found[0].code)
        self.assertIn("'schema_version' must be 2", found[0].message)
        self.assertIn("start again from the scaffold's .skills/config.yaml", found[0].message)

    def test_config_problems_stop_the_other_checks(self) -> None:
        edit(self.root, ".skills/config.yaml", "schema_version: 2", "schema_version: 1")
        self.assertEqual({"CFG"}, {finding.code for finding in findings(self.root)})

    def test_shapes_are_checked(self) -> None:
        edit(self.root, ".skills/config.yaml", "  agents:\n    - .skills/agents/reviewer.md", "  agents: reviewer")
        edit(self.root, ".skills/config.yaml", "    enabled: false", "    enabled: maybe")
        edit(self.root, ".skills/config.yaml", "[EXAMPLE_API_KEY]", "[example-key]")
        edit(self.root, ".skills/config.yaml", "    entry_point: 30", "    readme: 30")
        self.assertFinding("CFG", "'registry.agents' must be a list")
        self.assertFinding("CFG", "'assistants.unused'")
        self.assertFinding("CFG", "not an environment variable NAME")
        self.assertFinding("CFG", "'validation.max_lines'")

    def test_gates_must_name_real_commands(self) -> None:
        edit(self.root, ".skills/config.yaml", "gates:\n  - test", "gates:\n  - test\n  - build\n  - deploy")
        self.assertFinding("CMD", "gate 'deploy' is not defined")
        self.assertFinding("CMD", "gate 'build' has an empty command")

    def test_config_that_is_not_utf8(self) -> None:
        (self.root / ".skills/config.yaml").write_bytes(b"name: caf\xe9\n")
        self.assertFinding("CFG", "not UTF-8")

    def test_assistant_paths_stay_inside_the_repository(self) -> None:
        for value in ("../escape", "/tmp/escape", ".claude/../../x"):
            with self.subTest(value=value):
                original = (self.root / ".skills/config.yaml").read_text(encoding="utf-8")
                edit(self.root, ".skills/config.yaml", "skills_dir: .claude/skills", f"skills_dir: {value}")
                self.assertFinding("CFG", "must stay inside the repository")
                (self.root / ".skills/config.yaml").write_text(original, encoding="utf-8")

    def test_at_least_one_gate(self) -> None:
        edit(self.root, ".skills/config.yaml", "gates:\n  - test", "gates: []")
        self.assertFinding("CMD", "'gates' is empty")


class RegistryTests(RepoCase):
    def test_registered_file_missing(self) -> None:
        (self.root / ".skills/prompts/fix.prompt.md").unlink()
        self.assertFinding("REG", "registered prompt not found")

    def test_unregistered_files_are_reported(self) -> None:
        write(self.root, ".skills/agents/extra.md", "# Extra\n")
        write(self.root, ".skills/rules/extra.md", "# Extra\n")
        write(self.root, ".skills/prompts/notes.md", "# Notes\n")
        write(self.root, ".skills/prompts/skills/other/SKILL.md", "# Other\n")
        for path in ("agents/extra.md", "rules/extra.md", "prompts/notes.md", "skills/other"):
            self.assertFinding("REG", "not listed under registry", path=path)

    def test_prompt_naming_and_duplicates(self) -> None:
        edit(self.root, ".skills/config.yaml", "    - .skills/prompts/fix.prompt.md",
             "    - .skills/prompts/fix.prompt.md\n    - .skills/prompts/fix.prompt.md\n    - .skills/prompts/skills/demo/notes.md")
        self.assertFinding("REG", "registered twice")
        self.assertFinding("REG", "named <name>.prompt.md")

    def test_registered_doc_missing(self) -> None:
        edit(self.root, ".skills/config.yaml", "    - docs/adr/README.md", "    - docs/adr/README.md\n    - docs/guides/missing.md")
        self.assertFinding("REG", "registered doc not found: docs/guides/missing.md")


class EntryPointTests(RepoCase):
    def test_must_link_everything_registered(self) -> None:
        edit(self.root, "SKILLS.md", "- [core rules](.skills/rules/core.md)\n", "")
        edit(self.root, "SKILLS.md", "- [demo skill](.skills/prompts/skills/demo/SKILL.md)\n", "")
        edit(self.root, "SKILLS.md", "- [config](.skills/config.yaml)\n", "")
        self.assertFinding("ENT", "does not link to .skills/rules/core.md")
        self.assertFinding("ENT", "does not link to .skills/prompts/skills/demo")
        self.assertFinding("ENT", "does not link to .skills/config.yaml")

    def test_a_skill_may_be_linked_by_its_folder(self) -> None:
        edit(self.root, "SKILLS.md", "skills/demo/SKILL.md)", "skills/demo)")
        self.assertClean()

    def test_gate_commands_must_match_the_config(self) -> None:
        adopt(self.root)
        edit(self.root, ".skills/config.yaml", 'test: "make test"', 'test: "make check"')
        self.assertFinding("ENT", "does not show the 'test' gate command")

    def test_length_limit(self) -> None:
        with (self.root / "SKILLS.md").open("a", encoding="utf-8") as handle:
            handle.write("\nfiller\n" * 20)
        self.assertFinding("LEN", "the limit for this kind of file is 30")

    def test_missing_entry_point_and_title(self) -> None:
        edit(self.root, "SKILLS.md", "# " + TOKEN % "PROJECT_NAME", TOKEN % "PROJECT_NAME")
        self.assertFinding("ENT", "exactly one '# ' title")
        (self.root / "SKILLS.md").unlink()
        self.assertFinding("ENT", "the entry point is missing")


class RuleTests(RepoCase):
    def test_duplicate_id(self) -> None:
        edit(self.root, ".skills/rules/core.md", "- **CR-02**", "- **CR-01**")
        self.assertFinding("RID", "CR-01 is already defined")

    def test_wrong_prefix(self) -> None:
        edit(self.root, ".skills/rules/core.md", "- **CR-02**", "- **XX-02**")
        self.assertFinding("RID", "does not use this file's prefix 'CR'")

    def test_reference_to_a_rule_that_does_not_exist(self) -> None:
        edit(self.root, ".skills/agents/reviewer.md", "CR-01", "CR-09")
        self.assertFinding("RID", "refers to rule CR-09", path="reviewer.md")

    def test_other_dash_number_words_are_not_rule_references(self) -> None:
        edit(self.root, "README.md", "See", "ISO-27 and UTF-16 and ACR-01x. See")
        self.assertClean()

    def test_file_without_rules_and_bad_prefixes(self) -> None:
        write(self.root, ".skills/rules/core.md", "# Core rules\n\nNo rules here.\n")
        edit(self.root, ".skills/agents/reviewer.md", "CR-01", "the rules")
        self.assertFinding("RID", "defines no rules")
        edit(self.root, ".skills/config.yaml", "prefix: CR", "prefix: core")
        self.assertFinding("RID", "must be 2 to 4 capital letters")

    def test_two_files_cannot_share_a_prefix(self) -> None:
        write(self.root, ".skills/rules/more.md", "# More\n\n- **CR-03** — Another.\n")
        edit(self.root, ".skills/config.yaml", "      prefix: CR", "      prefix: CR\n    - path: .skills/rules/more.md\n      prefix: CR")
        edit(self.root, "SKILLS.md", "- [config]", "- [more](.skills/rules/more.md)\n- [config]")
        self.assertFinding("RID", "prefix 'CR' is used by both")


class AgentPromptSkillTests(RepoCase):
    def test_agent_needs_front_matter(self) -> None:
        write(self.root, ".skills/agents/reviewer.md", "# Reviewer\n\n## Use when\n\n## Inputs\n\n## Procedure\n\n## Output\n\n## Must not\n")
        self.assertFinding("AGT", "needs front matter")

    def test_agent_name_must_match_the_file(self) -> None:
        edit(self.root, ".skills/agents/reviewer.md", "name: reviewer", "name: auditor")
        self.assertFinding("AGT", "'name' is 'auditor' but the file or folder is called 'reviewer'")

    def test_agent_name_format_and_description(self) -> None:
        edit(self.root, ".skills/agents/reviewer.md", "name: reviewer", "name: Reviewer_One")
        edit(self.root, ".skills/agents/reviewer.md", "description: Reviews a change. Use when a diff is ready.", "description: " + "x" * 1100)
        self.assertFinding("AGT", "lowercase letters, digits and single hyphens")
        self.assertFinding("AGT", "the limit is 1024")

    def test_agent_sections(self) -> None:
        edit(self.root, ".skills/agents/reviewer.md", "## Must not", "## Never")
        self.assertFinding("AGT", "missing section '## Must not'")

    def test_broken_front_matter_is_reported(self) -> None:
        edit(self.root, ".skills/agents/reviewer.md", "name: reviewer", "name: reviewer\nname: again")
        self.assertFinding("AGT", "front matter: line 2: key 'name' appears twice")

    def test_prompt_sections_and_title(self) -> None:
        edit(self.root, ".skills/prompts/fix.prompt.md", "## Steps", "## How")
        edit(self.root, ".skills/prompts/fix.prompt.md", "# Fix a bug", "Fix a bug")
        self.assertFinding("PRM", "missing section '## Steps'")
        self.assertFinding("PRM", "exactly one '# ' title")

    def test_skill_needs_its_file_and_matching_name(self) -> None:
        edit(self.root, ".skills/prompts/skills/demo/SKILL.md", "name: demo", "name: demonstration")
        self.assertFinding("SKL", "'name' is 'demonstration' but the file or folder is called 'demo'")
        (self.root / ".skills/prompts/skills/demo/SKILL.md").unlink()
        self.assertFinding("SKL", "a skill is a folder with a SKILL.md file in it")

    def test_skill_links_stay_inside_the_skill(self) -> None:
        edit(self.root, ".skills/prompts/skills/demo/SKILL.md", "[the notes](notes.md)", "[the rules](../../../rules/core.md)")
        self.assertFinding("SKL", "link leaves the skill folder")

    def test_skill_script_mentions_must_exist(self) -> None:
        edit(self.root, ".skills/prompts/skills/demo/SKILL.md", "`scripts/run.py`", "`scripts/missing.py`")
        self.assertFinding("SKL", "mentions scripts/missing.py")


class AdapterTests(RepoCase):
    def test_adapter_missing_or_not_pointing_at_the_entry_point(self) -> None:
        write(self.root, "AGENTS.md", "# Agents\n\nDo good work.\n")
        (self.root / "CLAUDE.md").unlink()
        self.assertFinding("ADP", "must point the assistant at SKILLS.md", path="AGENTS.md")
        self.assertFinding("ADP", "adapter for 'claude' is missing")

    def test_adapter_must_load_the_first_rule_file(self) -> None:
        write(self.root, "CLAUDE.md", "# Claude\n\n@SKILLS.md\n")
        self.assertFinding("ADP", "must load .skills/rules/core.md", path="CLAUDE.md")

    def test_agent_that_only_exists_in_an_assistant_folder(self) -> None:
        write(self.root, ".claude/agents/old.md", "# Old\n")
        self.assertFinding("ADP", "agent is not in .skills/agents", level="warning", path=".claude/agents/old.md")

    def test_import_must_exist(self) -> None:
        write(self.root, "CLAUDE.md", "# Claude\n\n@SKILLS.md\n@.skills/rules/core.md\n@.skills/rules/missing.md\n")
        self.assertFinding("ADP", "imports .skills/rules/missing.md")

    def test_disabled_assistants_are_ignored(self) -> None:
        edit(self.root, ".skills/config.yaml", "    enabled: false", "    enabled: false\n    adapter: NOPE.md\n    skills_dir: .nope/skills")
        self.assertClean()

    def test_copies_must_exist_and_match(self) -> None:
        (self.root / ".claude/agents/reviewer.md").unlink()
        edit(self.root, ".skills/prompts/skills/demo/notes.md", "Nothing yet.", "Something now.")
        self.assertFinding("ADP", "copy of .skills/agents/reviewer.md is missing", path=".claude/agents/reviewer.md")
        self.assertFinding("ADP", "differs from .skills/prompts/skills/demo/notes.md", path=".claude/skills/demo/notes.md")

    def test_leftover_files_in_a_copied_skill(self) -> None:
        write(self.root, ".claude/skills/demo/old.md", "# Old\n")
        self.assertFinding("ADP", "not in the original skill", path=".claude/skills/demo/old.md")

    def test_skill_that_only_exists_in_an_assistant_folder(self) -> None:
        write(self.root, ".claude/skills/personal/SKILL.md", "---\nname: personal\ndescription: Mine.\n---\n# Personal\n")
        self.assertFinding("ADP", "skill is not in .skills/prompts/skills", level="warning", path=".claude/skills/personal")


class SyncTests(RepoCase):
    def test_check_reports_then_sync_repairs(self) -> None:
        write(self.root, ".skills/prompts/skills/demo/old.md", "# Old\n")
        write(self.root, ".claude/skills/demo/old.md", "# Old\n")
        commit(self.root)
        self.assertEqual(0, quiet(sync.main, ["--root", str(self.root), "--check"]))
        edit(self.root, ".skills/agents/reviewer.md", "A verdict.", "A verdict with reasons.")
        (self.root / ".skills/prompts/skills/demo/old.md").unlink()
        (self.root / ".claude/skills/demo/scripts/run.py").unlink()
        self.assertEqual(1, quiet(sync.main, ["--root", str(self.root), "--check"]))
        self.assertTrue((self.root / ".claude/skills/demo/old.md").exists(), "--check must not change anything")
        self.assertEqual(0, quiet(sync.main, ["--root", str(self.root)]))
        self.assertFalse((self.root / ".claude/skills/demo/old.md").exists())
        self.assertIn("with reasons", (self.root / ".claude/agents/reviewer.md").read_text(encoding="utf-8"))
        self.assertTrue((self.root / ".claude/skills/demo/scripts/run.py").is_file())
        self.assertEqual(0, quiet(sync.main, ["--root", str(self.root), "--check"]))
        self.assertClean()

    def test_sync_leaves_other_skills_alone(self) -> None:
        mine = write(self.root, ".claude/skills/personal/SKILL.md", "# Mine\n")
        quiet(sync.main, ["--root", str(self.root)])
        self.assertTrue(mine.is_file())

    def test_repeated_edits_need_no_force(self) -> None:
        git(self.root, "init", "-q")
        quiet(sync.main, ["--root", str(self.root)])  # nothing committed: only the record knows the copies
        for word in ("One.", "Two."):
            write(self.root, ".skills/prompts/skills/demo/notes.md", f"# Notes\n\n{word}\n")
            self.assertEqual(0, quiet(sync.main, ["--root", str(self.root)]))
            self.assertIn(word, (self.root / ".claude/skills/demo/notes.md").read_text(encoding="utf-8"))

    def test_a_projects_own_files_are_not_replaced_or_deleted(self) -> None:
        commit(self.root)
        own_agent = write(self.root, ".claude/agents/reviewer.md", "# My own reviewer\n")
        own_script = write(self.root, ".claude/skills/demo/deploy.sh", "echo mine\n")
        edit(self.root, ".skills/prompts/skills/demo/notes.md", "Nothing yet.", "Something now.")
        self.assertEqual(2, quiet(sync.main, ["--root", str(self.root)]))
        self.assertIn("My own", own_agent.read_text(encoding="utf-8"))
        self.assertTrue(own_script.is_file())
        self.assertNotIn("Something", (self.root / ".claude/skills/demo/notes.md").read_text(encoding="utf-8"), "nothing at all is changed")
        self.assertEqual(0, quiet(sync.main, ["--root", str(self.root), "--force"]))
        self.assertNotIn("My own", own_agent.read_text(encoding="utf-8"))
        self.assertFalse(own_script.exists())

    def test_never_writes_or_deletes_outside_the_repository(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            outside = Path(name).resolve()
            theirs = write(outside, "skills/demo/theirs.md", "# Theirs\n")
            shutil.rmtree(self.root / ".claude")
            (self.root / ".claude").symlink_to(outside)
            self.assertEqual(2, quiet(sync.main, ["--root", str(self.root), "--force"]))
            self.assertEqual([theirs], [path for path in outside.rglob("*") if path.is_file()])

    def test_never_follows_a_linked_copy(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            theirs = write(Path(name), "reviewer.md", "# Theirs\n")
            copy = self.root / ".claude/agents/reviewer.md"
            copy.unlink()
            copy.symlink_to(theirs)
            self.assertEqual(2, quiet(sync.main, ["--root", str(self.root), "--force"]))
            self.assertEqual("# Theirs\n", theirs.read_text(encoding="utf-8"))

    def test_configured_path_that_climbs_out_is_refused(self) -> None:
        edit(self.root, ".skills/config.yaml", "skills_dir: .claude/skills", "skills_dir: ../escape")
        self.assertEqual(2, quiet(sync.main, ["--root", str(self.root), "--force"]))
        self.assertFalse((self.root.parent / "escape").exists())

    def test_odd_input_is_a_message_not_a_crash(self) -> None:
        copy = self.root / ".claude/agents/reviewer.md"
        copy.unlink()
        copy.mkdir()
        self.assertEqual(2, quiet(sync.main, ["--root", str(self.root), "--force"]))
        copy.rmdir()
        edit(self.root, ".skills/config.yaml", "  skills:\n    - .skills/prompts/skills/demo", "  skills: 5")
        self.assertIn(quiet(sync.main, ["--root", str(self.root)]), (0, 2))

    def test_sync_without_a_repository(self) -> None:
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(2, quiet(sync.main, ["--root", empty]))


class DecisionRecordTests(RepoCase):
    def add_record(self, name: str = "0002-second-thing.md", number: str = "0002", status: str = "Proposed") -> None:
        write(self.root, f"docs/adr/{name}", f"""
            # {number}. Second thing

            - Status: {status}
            - Date: 2026-02-03

            ## Context

            ## Decision
            """)

    def test_file_names(self) -> None:
        self.add_record(name="second-thing.md")
        self.assertFinding("ADR", "named NNNN-short-title.md")

    def test_numbers_are_unique_and_may_have_gaps(self) -> None:
        self.add_record(name="0003-second-thing.md", number="0003")
        edit(self.root, "docs/adr/README.md", "| Accepted |", "| Accepted |\n| [0003](0003-second-thing.md) | Second | Proposed |")
        self.assertClean()
        self.add_record(name="0001-again.md", number="0001")
        self.assertFinding("ADR", "number 0001 is already used")

    def test_title_status_date_and_sections(self) -> None:
        write(self.root, "docs/adr/0002-second-thing.md", "# 0003. Second thing\n\n- Status: Maybe\n- Date: 2026-02-31\n\n## Context\n")
        self.assertFinding("ADR", "the title says 0003 but the file name says 0002")
        self.assertFinding("ADR", "needs a line '- Status: '")
        self.assertFinding("ADR", "needs a line '- Date: YYYY-MM-DD'")
        self.assertFinding("ADR", "missing section '## Decision'")

    def test_index_must_list_every_record_with_its_status(self) -> None:
        self.add_record()
        self.assertFinding("ADR", "does not list 0002-second-thing.md")
        edit(self.root, "docs/adr/README.md", "| Accepted |", "| Accepted |\n| [0002](0002-second-thing.md) | Second | Accepted |")
        self.assertFinding("ADR", "says 0002-second-thing.md is 'Accepted' but the record says 'Proposed'")

    def test_superseded_record_links_to_its_replacement(self) -> None:
        self.add_record(status="Superseded by 0001")
        edit(self.root, "docs/adr/README.md", "| Accepted |", "| Accepted |\n| [0002](0002-second-thing.md) | Second | Superseded |")
        self.assertFinding("ADR", "links to the record that replaced it")
        edit(self.root, "docs/adr/0002-second-thing.md", "Superseded by 0001", "Superseded by [0001](0001-record-decisions.md)")
        self.assertClean()

    def test_index_and_template_are_required(self) -> None:
        (self.root / "docs/adr/template.md").unlink()
        self.assertFinding("ADR", "template is missing")


class HandoffAndChangelogTests(RepoCase):
    def test_handoff_names_and_sections(self) -> None:
        write(self.root, "docs/runbooks/handoffs/notes.md", "# Notes\n")
        write(self.root, "docs/runbooks/handoffs/2026-13-01-bad-date.md", "# Bad\n")
        write(self.root, "docs/runbooks/handoffs/2026-03-04-payments.md", "# Handoff: payments\n\n## Goal\n\nShip it.\n")
        self.assertFinding("HND", "named YYYY-MM-DD-short-title.md", path="notes.md")
        self.assertFinding("HND", "named YYYY-MM-DD-short-title.md", path="2026-13-01-bad-date.md")
        self.assertFinding("HND", "missing section '## Next steps'", path="2026-03-04-payments.md")

    def test_a_complete_handoff_and_a_readme_are_fine(self) -> None:
        write(self.root, "docs/runbooks/handoffs/README.md", "# Handoffs\n")
        write(self.root, "docs/runbooks/handoffs/2026-03-04-payments.md", "# Handoff: payments\n\n## Goal\n\n## Next steps\n")
        self.assertClean()

    def test_changelog_needs_unreleased_and_dated_releases(self) -> None:
        write(self.root, "CHANGELOG.md", "# Changelog\n\n## 0.1.0\n\n## [0.2.0] - 2026-02-30\n")
        self.assertFinding("CHG", "needs a '## [Unreleased]' section")
        self.assertFinding("CHG", "release headings read", path="CHANGELOG.md")
        self.assertEqual(2, sum(1 for f in findings(self.root) if "release headings" in f.message))

    def test_changelog_check_can_be_switched_off(self) -> None:
        write(self.root, "CHANGELOG.md", "# Changelog\n\n## 0.1.0\n")
        edit(self.root, ".skills/config.yaml", "validation:", "validation:\n  changelog: none")
        self.assertClean()


class ProtectedPathTests(RepoCase):
    def test_only_checked_once_adopted(self) -> None:
        edit(self.root, ".skills/config.yaml", "  - path: .env.example", "  - path: src/payments.py")
        self.assertClean()
        adopt(self.root)
        self.assertFinding("PRT", "protected path does not exist: src/payments.py")

    def test_paths_outside_the_repository(self) -> None:
        adopt(self.root)
        edit(self.root, ".skills/config.yaml", "  - path: .env.example", "  - path: /etc/*.conf")
        self.assertFinding("PRT", "must stay inside the repository")

    def test_patterns_must_match_something(self) -> None:
        adopt(self.root)
        edit(self.root, ".skills/config.yaml", "  - path: .env.example", '  - path: "migrations/*.sql"')
        self.assertFinding("PRT", "protected path matches nothing")
        write(self.root, "migrations/001.sql", "select 1;\n")
        self.assertClean()


class MarkerTests(RepoCase):
    def test_template_placeholders_must_be_declared_and_used(self) -> None:
        edit(self.root, "README.md", "# Project", "# " + TOKEN % "UNKNOWN_THING")
        edit(self.root, ".skills/config.yaml", "    TEST_CMD: The command that runs the tests.",
             "    TEST_CMD: The command that runs the tests.\n    SPARE: Declared and forgotten.")
        self.assertFinding("PLH", "is not declared under scaffold.placeholders", path="README.md")
        self.assertFinding("PLH", "placeholder SPARE is declared but never used")

    def test_adopted_repository_has_no_placeholders_left(self) -> None:
        adopt(self.root)
        edit(self.root, "README.md", "# Project", "# " + TOKEN % "PROJECT_NAME")
        self.assertFinding("PLH", "was never filled in", path="README.md")

    def test_allow_marker_exempts_one_line(self) -> None:
        adopt(self.root)
        edit(self.root, "README.md", "# Project", "# Project\n\nWritten like `" + TOKEN % "NAME" + "` or scaffold:example. <!-- scaffold:allow -->")
        self.assertClean()

    def test_examples_are_fine_in_the_template_and_errors_once_adopted(self) -> None:
        edit(self.root, "README.md", "See [the index]", "<!-- scaffold:example:start -->\nSample.\n<!-- scaffold:example:end -->\n\n<!-- scaffold:example -->\nSee [the index]")
        self.assertClean()
        adopt(self.root)
        marked = [f for f in findings(self.root) if f.code == "EXM"]
        self.assertEqual([3, 7], [f.line for f in marked], "one finding per example, none for the closing marker")

    def test_example_blocks_must_be_balanced(self) -> None:
        edit(self.root, "README.md", "See [the index]", "<!-- scaffold:example:end -->\n<!-- scaffold:example:start -->\n<!-- scaffold:example:start -->\nSee [the index]")
        self.assertFinding("EXM", "closed but was never opened")
        self.assertFinding("EXM", "opened inside the one from line 4")
        self.assertFinding("EXM", "never closed")

    def test_owner_todos_are_warnings(self) -> None:
        edit(self.root, "README.md", "See", "Deploy target: TODO(owner). See")
        self.assertFinding("TDO", "waiting for the owner", level="warning", path="README.md")
        self.assertEqual(0, quiet(validate.main, ["--root", str(self.root)]))
        self.assertEqual(1, quiet(validate.main, ["--root", str(self.root), "--strict"]))

    def test_scripts_are_not_scanned_for_markers(self) -> None:
        adopt(self.root)
        write(self.root, ".skills/prompts/skills/demo/scripts/run.py", "TOKEN = '" + TOKEN % "X" + "'  # scaffold:example TODO(owner)\n")
        quiet(sync.main, ["--root", str(self.root), "--force"])
        self.assertClean()


class LinkTests(RepoCase):
    def test_missing_target(self) -> None:
        edit(self.root, "README.md", "(SKILLS.md)", "(SKILS.md)")
        self.assertFinding("LNK", "link target not found: SKILS.md", path="README.md")

    def test_link_outside_the_repository(self) -> None:
        edit(self.root, "README.md", "(SKILLS.md)", "(../elsewhere.md)")
        self.assertFinding("LNK", "points outside the repository")

    def test_anchors(self) -> None:
        edit(self.root, "README.md", "(SKILLS.md)", "(docs/adr/0001-record-decisions.md#decision)")
        self.assertClean()
        edit(self.root, "README.md", "#decision)", "#verdict)")
        self.assertFinding("LNK", "no heading matches the anchor")

    def test_same_file_anchor_and_root_relative_link(self) -> None:
        edit(self.root, "README.md", "See [the index](SKILLS.md).", "See [top](#project) and [index](/SKILLS.md) and [dir](docs/adr/).")
        self.assertClean()

    def test_external_and_code_links_are_ignored(self) -> None:
        edit(self.root, "README.md", "See", "[site](https://example.com/x) [mail](mailto:a@example.com) `[x](nope.md)`\n\n```\n[y](nope.md)\n```\n\nSee")
        self.assertClean()

    def test_placeholder_targets_wait_for_adoption(self) -> None:
        edit(self.root, "README.md", "(SKILLS.md)", "(docs/" + TOKEN % "PROJECT_NAME" + ".md)")
        self.assertClean()


class SecretTests(RepoCase):
    def test_credentials_are_reported_wherever_they_appear(self) -> None:
        samples = {
            "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
            "AWS access key id": "AKIA" + "ABCDEFGHIJKLMNOP",
            "GitHub token": "ghp_" + "a" * 36,
            "Stripe live key": "sk_" + "live_" + "a1" * 12,
            "Slack token": "xoxb-" + "1234567890-abcdef",
            "Google API key": "AIza" + "B" * 35,
            "Anthropic API key": "sk-ant-" + "api03-" + "c" * 30,
            "OpenAI API key": "sk-" + "proj-" + "d" * 44,
            "JSON web token": "eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJ" + "zdWIiOiIxMjM0NTY3ODkwIn0" + "." + "e" * 20,
        }
        for label, sample in samples.items():
            with self.subTest(label=label):
                write(self.root, "docs/notes.md", f"# Notes\n\nKey: {sample}\n")
                self.assertFinding("SCR", f"looks like a real {label}", path="docs/notes.md")

    def test_scripts_are_scanned_too(self) -> None:
        write(self.root, ".skills/scripts/helper.py", "KEY = '" + "AKIA" + "ABCDEFGHIJKLMNOP" + "'\n")
        self.assertFinding("SCR", "AWS access key id", path="helper.py")

    def test_env_example_holds_names_not_values(self) -> None:
        write(self.root, ".env.example", "EXAMPLE_API_KEY=" + "Zx9" * 10 + "\nnot a setting\n")
        self.assertFinding("SCR", "EXAMPLE_API_KEY has a value that looks like a credential")
        self.assertFinding("SCR", "each line is NAME=value")

    def test_env_example_credentials_by_name_and_in_urls(self) -> None:
        bad = ["ADMIN_PASSWORD=correcthorse", "DATABASE_URL=postgres://u:pass@host/db", "API_KEY='abc'", "REDIS=redis://:pw@host"]
        good = ["API_KEY=", "API_KEY=your-key-here", "API_KEY=<from the dashboard>", "API_KEY=sk_test_...", "KEY_COUNT=3",
                "URL=http://localhost:3000", "DATABASE_URL=postgres://localhost:5432/db", "MAIL=a:b@c"]
        for line, wrong in [(text, True) for text in bad] + [(text, False) for text in good]:
            with self.subTest(line=line):
                write(self.root, ".env.example", f"EXAMPLE_API_KEY=\n{line}\n")
                self.assertEqual(wrong, any("holds a credential" in finding.message for finding in findings(self.root)))

    def test_env_example_lists_every_credential_name(self) -> None:
        write(self.root, ".env.example", "export OTHER=\nURL=http://localhost:3000\n")
        self.assertFinding("SCR", "does not list EXAMPLE_API_KEY")
        (self.root / ".env.example").unlink()
        edit(self.root, ".skills/config.yaml", "  - path: .env.example", "  - path: README.md")
        self.assertFinding("SCR", "missing; it lists every environment variable NAME")

    def test_committed_env_files(self) -> None:
        original = validate._git_tracked_env_files
        validate._git_tracked_env_files = lambda root: [".env", "apps/web/.env.production"]
        self.addCleanup(setattr, validate, "_git_tracked_env_files", original)
        self.assertFinding("SCR", "committed to git", path=".env")
        self.assertFinding("SCR", "committed to git", path="apps/web/.env.production")

    def test_env_file_name_matching(self) -> None:
        names = [".env", ".env.local", "api/.env.production", ".env.example", "config/.env.sample", ".envrc", "env.md", "x.env"]
        dangerous = [n for n in names if validate.ENV_FILE_RE.search(n) and not n.endswith(validate.ENV_SAFE_SUFFIXES)]
        self.assertEqual([".env", ".env.local", "api/.env.production"], dangerous)


class CommandLineTests(RepoCase):
    def test_exit_status(self) -> None:
        self.assertEqual(0, quiet(validate.main, ["--root", str(self.root)]))
        (self.root / "CLAUDE.md").unlink()
        self.assertEqual(1, quiet(validate.main, ["--root", str(self.root)]))
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(2, quiet(validate.main, ["--root", empty]))

    def test_json_output(self) -> None:
        (self.root / "CLAUDE.md").unlink()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            validate.main(["--root", str(self.root), "--json"])
        report = json.loads(out.getvalue())
        self.assertEqual("template", report["mode"])
        self.assertEqual(report["errors"], len([f for f in report["findings"] if f["level"] == "error"]))
        self.assertEqual({"level", "code", "path", "line", "message"}, set(report["findings"][0]))

    def test_findings_are_sorted_errors_first(self) -> None:
        edit(self.root, "README.md", "See", "TODO(owner) See")
        (self.root / "CLAUDE.md").unlink()
        levels = [finding.level for finding in findings(self.root)]
        self.assertEqual(sorted(levels), levels)

    def test_root_is_found_from_a_folder_inside_the_repository(self) -> None:
        self.assertEqual(self.root, validate.find_root(self.root / "docs/adr"))
        with tempfile.TemporaryDirectory() as empty:
            self.assertIsNone(validate.find_root(Path(empty)))


class ThisRepositoryTests(unittest.TestCase):
    def test_this_repository_passes_its_own_checks(self) -> None:
        root = validate.find_root(Path(__file__).parent)
        self.assertIsNotNone(root, "the tests are expected to live inside a scaffolded repository")
        assert root is not None
        errors = [finding.render() for finding in Validator(root).run() if finding.level == "error"]
        self.assertEqual([], errors)

    def test_this_repository_copies_are_in_sync(self) -> None:
        root = validate.find_root(Path(__file__).parent)
        assert root is not None
        to_write, stale = sync.plan(root)
        self.assertEqual(([], []), (to_write, stale))


if __name__ == "__main__":
    unittest.main()
