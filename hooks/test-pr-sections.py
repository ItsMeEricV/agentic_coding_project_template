#!/usr/bin/env python3
"""Tests the pull request section check through require-review-before-merge.sh.

Intent: the ask that a machine stops a pull request which skips the
pull-request-creator skill. The template is the skill file itself.

Run:  python3 hooks/test-pr-sections.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
SKILLS = HOOKS.parent / "claude/skills"
HOOK = "require-review-before-merge.sh"
NAMES = ["Summary 📝", "Before this 🐝", "What this PR does 🧑‍💻", "Testing 🧪", "Revertable? ♻️", "Risk 🔥", "What to Watch 👀", "Relevant Links 🔗"]

FILLED = {
    "Summary 📝": "Stops a pull request that skips the template, so descriptions stay complete.",
    "Before this 🐝": "- Nothing checked the sections.",
    "What this PR does 🧑‍💻": "- ✅ Checks the eight sections before a pull request opens or merges",
    "Testing 🧪": "- Sent an incomplete story and saw the call stopped with each section named.",
    "Revertable? ♻️": "- Yes, revert the commit.",
    "Risk 🔥": "- A wrong stop would hold up opening pull requests.",
    "What to Watch 👀": "```yaml\nwatch: none\nreason: a local hook, nothing is deployed\n```",
    "Relevant Links 🔗": "None, the change has no ticket.",
}
TRAILER = "Co-Authored-By: Claude Sonnet 5.6"
FOLD = "<details>\n<summary>Full write-up</summary>"


def body(trailer=TRAILER, order=NAMES, extra="", **changed):
    text = {**FILLED, **{NAMES[int(k[1:])]: v for k, v in changed.items()}}
    parts = [f"**{name}**\n-------\n\n{text[name]}\n" for name in order]
    return "\n".join(parts) + extra + f"\n{trailer}\n"


def repo(path, url):
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", path, "init", "-q"], check=True)
    subprocess.run(["git", "-C", path, "remote", "add", "origin", url], check=True)
    return path


class Sections(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.own = repo(tmp / "standards", "git@github.com:acme/standards.git")
        (self.own / "hooks").mkdir()
        for name in (HOOK, "pr-sections.py"):
            shutil.copy(HOOKS / name, self.own / "hooks" / name)
        self.app = repo(tmp / "app", "http://127.0.0.1:1/forge/github.com/acme/app.git")
        self.other = repo(tmp / "other", "https://github.com/someone/lib.git")
        home = tmp / "home/.claude"
        home.mkdir(parents=True)
        (home / "hooks").symlink_to(self.own / "hooks")
        shutil.copytree(SKILLS / "pull-request-creator", home / "skills/pull-request-creator")
        self.skill = home / "skills/pull-request-creator/SKILL.md"
        # Infinitary runs a copy of the shell file alone, under a folder of its own.
        self.kept = tmp / "kept/0a1b"
        self.kept.mkdir(parents=True)
        shutil.copy(HOOKS / HOOK, self.kept / HOOK)
        self.pr = tmp / "pr.json"
        (tmp / "bin").mkdir()
        # A folder holding .pr.json answers as its own repository; the arguments are recorded.
        (tmp / "bin/gh").write_text(
            '#!/bin/sh\necho "$*" >> "$FAKE_PR.args"\n'
            'case "$1" in pr) if [ -f .pr.json ]; then cat .pr.json; else cat "$FAKE_PR"; fi ;; *) exit 1 ;; esac\n'
        )
        (tmp / "bin/gh").chmod(0o755)
        path = os.pathsep.join([str(tmp / "bin"), str(Path(sys.executable).parent), os.environ["PATH"]])
        self.env = {**os.environ, "HOME": str(tmp / "home"), "PATH": path, "FAKE_PR": str(self.pr)}

    def hook(self, tool, tool_input, cwd=None):
        event = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input, "cwd": str(cwd or self.app)}
        run = subprocess.run([self.kept / HOOK], input=json.dumps(event), capture_output=True, text=True, env=self.env, cwd=cwd or self.app)
        return run.returncode, run.stderr

    def bash(self, command, cwd=None):
        return self.hook("Bash", {"command": command}, cwd)

    def story(self, text, name="story.json", **fields):
        path = self.app / name
        story = {"title": "[Hooks] check sections", **fields}
        if text is not None:
            story["projectText"] = text
        path.write_text(json.dumps(story))
        return path

    def prepare(self, text):
        return self.bash(f'infinitary-change-axi prepare --story "@{self.story(text)}"')

    def assertStops(self, result, *words):
        code, err = result
        self.assertEqual(code, 2, err)
        for word in words:
            self.assertIn(word, err)

    def assertPasses(self, result):
        self.assertEqual(result, (0, ""))

    def test_story_without_project_text_names_every_section(self):
        self.assertStops(self.prepare(None), *(f"Missing: {name}" for name in NAMES), "Co-Authored-By", "projectText")

    def test_filled_template_passes(self):
        self.assertPasses(self.prepare(body()))

    def test_extra_heading_and_open_fold_with_write_up_pass(self):
        text = body(extra="\n**Gate**\n-------\n\n- Passed.\n") + f"\n{FOLD}\n\n## Why\n\n- The ask.\n"
        self.assertPasses(self.prepare(text))

    def test_missing_section(self):
        self.assertStops(self.prepare(body(order=NAMES[:3] + NAMES[4:])), "Missing: Testing 🧪")

    def test_wrong_order(self):
        self.assertStops(self.prepare(body(order=NAMES[1:2] + NAMES[:1] + NAMES[2:])), "Out of order")

    def test_heading_quoted_in_a_code_fence_does_not_count(self):
        quoted = "```markdown\n**Testing 🧪**\n-------\n```"
        self.assertStops(self.prepare(body(order=NAMES[:3] + NAMES[4:], s2=quoted)), "Missing: Testing 🧪")

    def test_bare_bullet_is_empty(self):
        self.assertStops(self.prepare(body(s4="-")), "Empty: Revertable? ♻️")

    def test_untouched_section(self):
        stock = "- ✅ Change 1 — one line\n- ✅ Change 2 — one line"
        self.assertStops(self.prepare(body(s2=stock)), "Still the template's own text: What this PR does 🧑‍💻")

    def test_placeholder_slot_left_beside_real_text(self):
        left = "- Opened it and read it.\n- [What you exercised by hand and what you saw]"
        self.assertStops(self.prepare(body(s3=left)), "Still the template's own text: Testing 🧪")

    def test_none_with_a_reason_is_filled(self):
        self.assertPasses(self.prepare(body(s1="None, this adds a new check.")))

    def test_trailer_must_name_a_model(self):
        for trailer in ("", "Co-Authored-By: Claude <model version>"):
            with self.subTest(trailer=trailer):
                self.assertStops(self.prepare(body(trailer=trailer)), "Missing: a Co-Authored-By line")

    def test_each_sending_command_is_checked(self):
        story = self.story("Short note.")
        whole = self.app / "call.json"
        whole.write_text(json.dumps({"id": "merge-it", "story": {"projectText": "Short note."}}))
        for command in (
            f"infinitary-change-axi merge-card --id merge-it --story @{story}",
            f"infinitary-change-axi merge-card merge-it --story-file {story}",
            f"infinitary-change-axi merge-card --input {whole}",
            "infinitary-change-axi open --title t --body 'Short note.'",
            f"cd {self.app} && infinitary-change-axi prepare --story=@story.json 2>&1 | tail -5",
            "infinitary-change-axi prepare --story '{\"projectText\": \"Short note.\"}'",
            f"bash -lc 'infinitary-change-axi prepare --story @{story}'",
        ):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "Missing: Summary 📝")

    def test_app_command_tool_is_checked(self):
        line = f"infinitary-change-axi prepare --story @{self.story(None)}"
        self.assertStops(self.hook("mcp__infinitary__app_command", {"command": line}), "Missing: Summary 📝")

    def test_calls_that_send_no_text_pass(self):
        for command in (
            "infinitary-change-axi merge-card --id merge-it",
            "infinitary-change-axi open --title t --presentation 2",
            "infinitary-change-axi prepare --help",
            "infinitary-change-axi check",
            "git push && infinitary-change-axi merge-card --id merge-it",
            'infinitary-task-axi report --text "Ran infinitary-change-axi prepare --story @s.json"',
            "cat > notes.md <<'EOF'\ninfinitary-change-axi prepare --story @s.json\nit's done\nEOF",
            "# don't run infinitary-change-axi open here\nls",
        ):
            with self.subTest(command=command):
                self.assertPasses(self.bash(command))

    def test_unreadable_text_asks_for_the_file_first(self):
        self.story(body())
        for command in (
            "cat > story.json <<'EOF'\n{}\nEOF\ninfinitary-change-axi prepare --story @story.json",
            "python3 build.py; infinitary-change-axi merge-card --id m --story @story.json",
            'infinitary-change-axi prepare --story "@$DIR/story.json"',
            "infinitary-change-axi prepare --story @absent.json",
            'infinitary-change-axi open --title t --body "$BODY"',
        ):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "write the file first")

    def test_another_owner_is_left_alone(self):
        story = self.story(None)
        self.assertPasses(self.bash(f"infinitary-change-axi prepare --story @{story}", cwd=self.other))
        self.assertPasses(self.bash(f"cd {self.other} && infinitary-change-axi prepare --story @{story}"))

    def merge(self, text, owner="acme", author={"login": "dev", "is_bot": False}):
        # One changed line: the review gate, from 500 lines up, stays out of the way.
        self.pr.write_text(json.dumps({"url": f"https://github.com/{owner}/app/pull/7", "baseRefName": "main", "author": author, "body": text, "reviews": [], "files": [{"path": "a.ts", "additions": 1, "deletions": 0}]}))
        return [
            self.bash("gh pr merge 7 --squash"),
            self.hook("mcp__github__merge_pull_request", {"owner": owner, "repo": "app", "pullNumber": 7}),
            self.hook("mcp__t3-code__pull_request_merge", {"number": 7}),
        ]

    def test_small_merge_without_sections_is_stopped(self):
        for result in self.merge("## Why\n\nThe app's own write-up."):
            self.assertStops(result, "Missing: Testing 🧪", "merge again")

    def test_merge_with_sections_passes(self):
        for result in self.merge(body().replace("\n", "\r\n")):
            self.assertPasses(result)

    def test_merge_in_another_owners_repository_passes(self):
        for result in self.merge("No template.", owner="someone"):
            self.assertPasses(result)

    def test_a_command_that_only_quotes_a_merge_passes(self):
        self.merge("No template.")
        for command in (
            "cat > fix.py <<'EOF'\nbody = 'For gh pr merge and the merge tools.'\nEOF",
            'rg "gh pr merge" hooks',
            'git commit -m "docs: gh pr merge is checked"',
        ):
            with self.subTest(command=command):
                self.assertPasses(self.bash(command))

    def test_a_merge_behind_other_words_is_still_a_merge(self):
        self.merge("No template.")
        for command in (
            "cd /tmp && GH_PAGER= gh pr merge 7 --squash",
            "bash -c 'gh pr merge 7'",
            "if true; then gh pr merge 7; fi",
            "echo 7 | xargs -n1 gh pr merge 7",
        ):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "Missing: Testing 🧪")
        self.assertStops(self.bash("gh pr merge 7; gh pr merge 8"), "one pull request per command")

    def test_valid_shell_that_sends_a_filled_template_passes(self):
        story = self.story(body())
        for command in (
            f'infinitary-change-axi open --title "$(echo "a title")" --presentation 2',
            "echo $'it\\'s done'; infinitary-change-axi merge-card --id m",
            "cat <<\\EOF\nit's done\nEOF\ninfinitary-change-axi merge-card --id m",
            "cat <<'PR-BODY'\nit's done\nPR-BODY\ninfinitary-change-axi merge-card --id m",
            "cat <<-EOF\n\tit's done\n\tEOF\ninfinitary-change-axi merge-card --id m",
            'echo "$(cat <<EOF\nsay "hi\nEOF\n)"; infinitary-change-axi merge-card --id m',
            f'infinitary-change-axi open --title t --body "$(cat <<\'EOF\'\n{body()}EOF\n)"',
            f"cd -P {self.app} && infinitary-change-axi prepare --story_file story.json",
        ):
            with self.subTest(command=command):
                self.assertPasses(self.bash(command))

    def test_substituted_and_respelled_values_are_still_checked(self):
        short = self.story("Short note.")
        for command in (
            "infinitary-change-axi prepare --story `cat story.json`",
            "infinitary-change-axi open --title t --body `cat body.md`",
            "infinitary-change-axi open --title t --body $(cat body.md)",
            "python3 build.py && bash -c 'infinitary-change-axi prepare --story @story.json'",
        ):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "write the file first")
        self.assertStops(self.bash(f"infinitary-change-axi prepare --story_file {short}"), "Missing: Summary 📝")
        self.assertStops(self.bash("x=$(infinitary-change-axi open --title t --body_file story.json)"), "Missing: Summary 📝")

    def test_cd_into_a_folder_without_a_remote_keeps_the_repository(self):
        story = self.story("Short note.")
        folder = self.app.parent / "card-bodies"
        folder.mkdir()
        self.assertStops(self.bash(f"cd {folder} && infinitary-change-axi prepare --story @{story}"), "Missing: Summary 📝")

    def test_headings_around_code_fences(self):
        inline = body(s1="```code``` stays inline.")
        self.assertPasses(self.prepare(inline))
        longer = "```markdown\n**Testing 🧪**\n-------\n````"
        self.assertStops(self.prepare(body(order=NAMES[:3] + NAMES[4:], s2=longer)), "Missing: Testing 🧪")

    def test_merge_flags_before_the_number_and_before_pr(self):
        self.merge("No template.")
        for command in ("gh pr merge --squash 7", "gh pr merge -R acme/app 7", "gh -R acme/app pr merge 7", "gh pr merge -sd -t 'a title' 7"):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "Missing: Testing 🧪")
        self.assertPasses(self.bash("gh pr merge --help"))

    def test_a_bots_pull_request_merges_without_the_template(self):
        for result in self.merge("Bumps a package.", author={"login": "app/dependabot", "is_bot": True}):
            self.assertPasses(result)

    def test_other_merge_commands_survive_a_missing_script(self):
        (self.own / "hooks/pr-sections.py").unlink()
        self.assertPasses(self.bash("git merge main"))
        self.assertPasses(self.bash("rg merge"))
        self.assertStops(self.bash("gh pr merge 7"), "can't open file")

    def test_a_wrapped_merge_or_send_is_still_checked(self):
        self.merge("No template.")
        for command in (
            "timeout -s TERM 60 gh pr merge 7",
            "env -u GH_TOKEN gh pr merge 7",
            "time -p gh pr merge 7",
            "sudo -E gh pr merge 7",
            "stdbuf -oL gh pr merge 7",
            "eval 'gh pr merge 7'",
            "sh -c 'gh pr merge 7'",
            "cat <<< x\ngh pr merge 7",
        ):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "Missing: Testing 🧪")
        self.assertStops(self.bash("timeout -s KILL 9 infinitary-change-axi open --title t --body short"), "Missing: Summary 📝")

    def test_what_cannot_be_read_stops(self):
        for command in (
            "(( x = 1<<n ))\ngh pr merge 7",
            "gh pr merge 7 'unterminated",
            "(( x = 1<<n ))\ninfinitary-change-axi open --title t --body short",
            "infinitary-change-axi prepare 'unterminated",
        ):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "could not be read")
        self.assertStops(self.bash("infinitary-change-axi prepare --story story.json"), "is not JSON")

    def test_a_merge_is_read_from_the_repository_it_merges(self):
        self.merge("No template.")
        filled = json.loads(self.pr.read_text()) | {"body": body()}
        (self.other / ".pr.json").write_text(json.dumps(filled | {"url": "https://github.com/someone/lib/pull/7"}))
        self.assertPasses(self.bash(f"cd {self.other} && gh pr merge 7"))
        self.assertStops(self.bash(f"cd {self.app} && gh pr merge 7", cwd=self.other), "Missing: Testing 🧪")
        self.assertStops(self.bash('cd "$CLONE" && gh pr merge 7'), "name the repository with -R")
        for command in (f"(cd {self.other}) && gh pr merge 7", f"x=$(cd {self.other} && pwd); gh pr merge 7", f"x=`cd {self.other}`; gh pr merge 7"):
            with self.subTest(command=command):
                self.assertStops(self.bash(command), "Missing: Testing 🧪")
        self.assertPasses(self.bash(f"(cd {self.other} && gh pr merge 7)"))
        for command in ("gh pr merge 7 -R acme/named", "gh pr merge 7 -Racme/named", "gh pr merge --repo acme/named 7"):
            with self.subTest(command=command):
                self.bash(command)
                self.assertIn("-R acme/named", Path(f"{self.pr}.args").read_text().splitlines()[-1])
        self.hook("mcp__github__merge_pull_request", {"owner": "acme", "repo": "tool", "pullNumber": 7})
        self.assertIn("-R acme/tool", Path(f"{self.pr}.args").read_text().splitlines()[-1])

    def test_the_repository_a_call_names_decides_whether_it_is_checked(self):
        short = "infinitary-change-axi open --title t --body short"
        for named in ("--repository acme/app", "--repository app"):
            with self.subTest(named=named):
                self.assertStops(self.bash(f"{short} {named}", cwd=self.other), "Missing: Summary 📝")
        self.assertPasses(self.bash(f"{short} --repository someone/lib"))
        whole = lambda repository: f"""infinitary-change-axi open --input '{{"title":"t","repository":"{repository}","body":"x"}}'"""
        self.assertStops(self.bash(whole("acme/app"), cwd=self.other), "Missing: Summary 📝")
        self.assertPasses(self.bash(whole("someone/lib")))
        call = self.app / "call.json"
        call.write_text(json.dumps({"body": "short"}))
        self.assertStops(self.bash(f"infinitary-change-axi open --title t --input-file {call}"), "Missing: Summary 📝")

    def test_an_empty_last_section_is_not_filled_by_the_trailer(self):
        self.assertStops(self.prepare(body(s7="")), "Empty: Relevant Links 🔗")

    def test_the_owner_is_matched_whatever_its_case(self):
        for result in self.merge("No template.", owner="Acme"):
            self.assertStops(result, "Missing: Testing 🧪")

    def test_its_own_failure_stops_only_covered_calls(self):
        story = self.story(body())
        command = f"infinitary-change-axi prepare --story @{story}"
        self.skill.write_text("# No template here\n")
        self.assertStops(self.bash(command), "no Body template")
        self.skill.unlink()
        self.assertStops(self.bash(command), "the check failed")
        self.assertPasses(self.bash("ls"))
        (self.own / "hooks/pr-sections.py").unlink()
        self.assertStops(self.bash(command), "can't open file")
        self.assertPasses(self.bash("git status"))


if __name__ == "__main__":
    unittest.main()
