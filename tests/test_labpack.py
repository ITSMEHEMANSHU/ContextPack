import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree
from context_pack.labpack import run,BASE,DEST

class LabTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.root=self.base/"samples"
        copytree(BASE/"lab_samples",self.root)
        self.runtime=self.base/"runtime"

    def play(self,layout,*answers,block=False):
        replies=iter(answers)
        return run(self.root/layout,self.runtime,lambda _:next(replies),lambda _:None,block)

    def test_clean_copy(self):
        self.assertEqual(self.play("A","y","y"),"COMPLETE")
        self.assertEqual({p.name for p in (self.root/"A"/DEST).iterdir()},
                         {"Lab04.java","report.pdf","output.png"})

    def test_moved_and_duplicate(self):
        self.assertEqual(self.play("B","y","2","y"),"COMPLETE")
        self.assertEqual((self.root/"B"/DEST/"report.pdf").read_bytes(),
                         (self.root/"B/Downloads/Lab04_report_v2.pdf").read_bytes())

    def test_cancel(self):
        self.assertEqual(self.play("A","n"),"CANCEL")
        self.assertFalse(self.runtime.exists())
        self.assertEqual(self.play("A","y","n"),"CANCEL")
        self.assertFalse((self.root/"A"/DEST).exists())

    def test_missing(self):
        self.assertEqual(self.play("Missing","y"),"MISSING")
        self.assertFalse((self.root/"Missing"/DEST).exists())

    def test_conflict(self):
        p=self.root/"Conflict"/DEST/"report.pdf"
        old=p.read_bytes()
        self.assertEqual(self.play("Conflict","y","y","no"),"CANCEL")
        self.assertEqual(p.read_bytes(),old)
        self.assertFalse((p.parent/"Lab04.java").exists())
        self.assertEqual(self.play("Conflict","y","y","REPLACE"),"COMPLETE")
        self.assertNotEqual(p.read_bytes(),old)

    def test_denied(self):
        sentinel=self.root/"Outside/keep.txt"
        before=sentinel.read_bytes()
        self.assertEqual(self.play("A","y",block=True),"BLOCKED")
        self.assertEqual(sentinel.read_bytes(),before)
        self.assertIn("BLOCKED",(self.runtime/"audit_log.jsonl").read_text())

    def test_changed_after_preview(self):
        def reply(question):
            if "Proceed" in question:
                (self.root/"A/Downloads/Lab04_report.pdf").write_bytes(b"changed")
            return "y"
        self.assertEqual(run(self.root/"A",self.runtime,reply,lambda _:None),"STOP")
        self.assertFalse((self.root/"A"/DEST).exists())

if __name__=="__main__":
    unittest.main()


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        from context_pack.executor import list_runs, undo_run
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "ws"
        runtime = Path(temp.name) / "runtime"
        copytree(BASE / "lab_samples/Conflict", root)
        self.report = root / DEST / "report.pdf"
        self.original = self.report.read_bytes()
        answers = iter(["y", "y", "REPLACE"])
        self.assertEqual(run(root, runtime, lambda _: next(answers), lambda _: None), "COMPLETE")
        self.record = list_runs(runtime_dir=runtime)[0]
        self.undo = lambda confirm: undo_run(self.record["run_id"], runtime_dir=runtime, confirm=confirm)

    def test_preview_cancel_then_restore(self):
        preview = []
        current = self.report.read_bytes()
        self.undo(lambda lines: preview.extend(lines))
        self.assertTrue(any("report.pdf" in line for line in preview))
        self.assertEqual(self.report.read_bytes(), current)
        self.undo(lambda _: True)
        self.assertEqual(self.report.read_bytes(), self.original)
        self.assertFalse(self.report.with_name("output.png").exists())

    def test_later_edit_blocks_all(self):
        self.report.write_bytes(b"edited")
        with self.assertRaises(ValueError):
            self.undo(lambda _: True)
        self.assertEqual(self.report.read_bytes(), b"edited")
        self.assertTrue(self.report.with_name("output.png").exists())

    def test_edit_during_preview(self):
        with self.assertRaises(ValueError):
            self.undo(lambda _: self.report.write_bytes(b"new"))
        self.assertEqual(self.report.read_bytes(), b"new")

    def test_changed_backup_blocks_undo(self):
        backup = next(op["backup_overwritten"] for op in self.record["operations"] if op.get("backup_overwritten"))
        Path(backup).write_bytes(b"bad")
        with self.assertRaises(ValueError):
            self.undo(lambda _: True)
        self.assertTrue(self.report.exists())
