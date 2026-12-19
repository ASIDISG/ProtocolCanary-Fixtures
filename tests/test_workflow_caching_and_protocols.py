"""Keep engine builds locked and archive comparisons isolated by protocol."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"
STEP = re.compile(r"(?ms)^      - .*?(?=^      - |\Z)")


def checkout_errors(source: str) -> list[str]:
    return [step for step in STEP.findall(source)
            if "uses: actions/checkout@" in step
            and not re.search(r"(?m)^          persist-credentials: false$", step)]


class WorkflowCachingAndProtocolsTests(unittest.TestCase):
    def test_every_checkout_disables_persisted_credentials(self):
        count = 0
        for path in WORKFLOWS.glob("*.yml"):
            source = path.read_text(encoding="utf-8")
            count += source.count("uses: actions/checkout@")
            self.assertFalse(checkout_errors(source), path.name)
        self.assertGreater(count, 0)

    def test_checkout_check_rejects_missing_or_enabled_setting(self):
        base = "      - uses: actions/checkout@" + "a" * 40 + "\n"
        for setting in ("", "        with:\n          persist-credentials: true\n"):
            with self.subTest(setting=setting):
                self.assertTrue(checkout_errors(base + setting))
        self.assertFalse(checkout_errors(base + "        with:\n          persist-credentials: false\n"))

    def test_cargo_caches_are_bound_to_checked_out_engine_and_locked_inputs(self):
        for filename, commit in (("pack-engine-compat.yml", "env.ENGINE_COMMIT"),
                                 ("engine-drift.yml", "steps.context.outputs.commit")):
            with self.subTest(filename=filename):
                source = (WORKFLOWS / filename).read_text(encoding="utf-8")
                caches = [s for s in STEP.findall(source) if "uses: actions/cache@" in s]
                self.assertEqual(len(caches), 1)
                cache = caches[0]
                self.assertRegex(cache, r"actions/cache@[0-9a-f]{40}")
                self.assertIn(commit, cache)
                for value in ("runner.os", "runner.arch", "engine/Cargo.lock", "engine/rust-toolchain.toml",
                              "~/.cargo/registry/index", "~/.cargo/registry/cache", "~/.cargo/git/db", "engine/target"):
                    self.assertIn(value, cache)
                self.assertNotIn("restore-keys:", cache)
                self.assertLess(source.index("path: engine"), source.index(cache))
                self.assertLess(source.index(cache), source.index("\n          cargo build" if filename.startswith("pack") else "run: cargo build"))
                self.assertIn("cargo build --release --locked", source)
                self.assertNotIn("continue-on-error: true", source)
        pinned = (WORKFLOWS / "pack-engine-compat.yml").read_text(encoding="utf-8")
        commit = re.search(r"ENGINE_COMMIT: ([0-9a-f]{40})", pinned)[1]
        self.assertIn("ref: " + commit, pinned)
        self.assertIn('[ "$actual_commit" != "$ENGINE_COMMIT" ]', pinned)

    def test_drift_defaults_and_dispatch_select_the_same_pack_protocol(self):
        source = (WORKFLOWS / "engine-drift.yml").read_text(encoding="utf-8")
        self.assertIn('default: "28"', source)
        self.assertIn('options: ["28", "30"]', source)
        self.assertIn("PROTOCOL: ${{ inputs.protocol || '28' }}", source)
        self.assertIn('case "$PROTOCOL" in', source)
        self.assertIn('28|30) ;;', source)
        self.assertIn('exit 1', source)
        self.assertIn('pack="$GITHUB_WORKSPACE/protocol-$PROTOCOL"', source)
        self.assertIn('protocol = %s\\n', source)
        self.assertIn('"$PROTOCOL" > "$work/.stellar-canary.toml"', source)
        self.assertIn('"$engine" fixtures --fixtures-dir "$pack" --protocol "$PROTOCOL"', source)
        self.assertIn('"$engine" check --fixtures-dir "$pack" --protocol "$PROTOCOL" --json --no-cache', source)
        self.assertNotIn('--protocol 28', source)
        for step in STEP.findall(source):
            if "run:" in step:
                self.assertNotIn("${{ inputs.", step, "dispatch inputs must reach shell only through environment")
        self.assertIn('schedule:', source)
        self.assertNotIn('  pull_request:', source)
        self.assertNotIn('  push:', source)

    def test_archive_comparison_keeps_protocol_results_separate(self):
        source = (WORKFLOWS / "archive-baseline.yml").read_text(encoding="utf-8")
        for pack in ("protocol-28", "protocol-29", "protocol-30"):
            self.assertEqual(source.count(f'      - "{pack}/**"'), 2)
        self.assertEqual(source.count('pack: ["protocol-28", "protocol-29", "protocol-30"]'), 2)
        self.assertIn('--pack "${{ matrix.pack }}"', source)
        self.assertIn('name: digests-${{ matrix.pack }}-${{ matrix.os }}-py${{ matrix.python-version }}', source)
        self.assertIn('pattern: digests-${{ matrix.pack }}-*', source)
        self.assertIn('--cell "${{ matrix.os }}-py${{ matrix.python-version }}"', source)
        self.assertIn('--expected-matrix "$ARCHIVE_MATRIX"', source)
        self.assertIn('if: always()', source)
        self.assertNotIn('continue-on-error: true', source)


if __name__ == "__main__":
    unittest.main()
