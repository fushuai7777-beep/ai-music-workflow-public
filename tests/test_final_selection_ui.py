import json
import shutil
import subprocess
import unittest

from ai_music_workflow.app_pages import _INDEX_HTML


class FinalSelectionUITest(unittest.TestCase):
    def test_summary_uses_final_selections_without_hiding_audio_history(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for frontend behavior tests")
        start = _INDEX_HTML.index("    function collectFinalAudioRows(")
        end = _INDEX_HTML.index("    function renderAudioAssetCard(", start)
        source = _INDEX_HTML[start:end]
        runner = """
const fs = require('node:fs');
const vm = require('node:vm');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const context = {
  renderAudioAssetRow: item => JSON.stringify(item),
  buttonWithHelp: () => ''
};
vm.createContext(context);
vm.runInContext(input.source, context);
const detail = {state: {suno: input.suno}};
process.stdout.write(JSON.stringify({
  summary: context.renderFinalSelectionSummary(detail),
  history: context.collectFinalAudioRows(detail)
}));
"""
        downloads = [
            {"number": 1, "title": "One", "path": "downloads/one.mp3"},
            {"number": 2, "title": "Two", "path": "downloads/two.mp3"},
        ]
        selections = [
            {"candidate_number": 1, "title": "One", "final_path": "final/one.mp3"},
            {"candidate_number": 2, "title": "Two", "final_path": "final/two.mp3"},
        ]
        for count in (0, 1, 2):
            with self.subTest(selected=count):
                suno = {
                    "downloads": downloads,
                    "batches": [{"items": [{"number": 1, "path": "older/one.mp3"}]}],
                    "final_selection": {"selections": selections[:count]},
                }
                result = subprocess.run(
                    [node, "-e", runner],
                    input=json.dumps({"source": source, "suno": suno}),
                    text=True, encoding="utf-8", capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                output = json.loads(result.stdout)
                summary = output["summary"]
                self.assertIn(f"{count} 首已选" if count else "待选择", summary)
                self.assertNotIn("downloads/", summary)
                self.assertNotIn("older/", summary)
                for item in selections[:count]:
                    self.assertIn(item["final_path"], summary)
                self.assertEqual(len(output["history"]), 3 + count)
                history_paths = {row["path"] for row in output["history"]}
                self.assertIn("downloads/one.mp3", history_paths)
                self.assertIn("older/one.mp3", history_paths)
