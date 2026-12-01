import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import grade_admin

class AtomicWriteTests(unittest.TestCase):
    def test_transient_windows_sharing_violation(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"review.json";path.write_text("old",encoding="utf-8")
            replace=grade_admin.os.replace
            err=PermissionError("sharing violation");err.winerror=32
            with patch.object(grade_admin.os,"replace",side_effect=[err,err,None]) as mocked,patch.object(grade_admin.time,"sleep"):
                def retry(src,dst):
                    if mocked.call_count<3:raise err
                    self.assertEqual(path.read_text(encoding="utf-8"),"old")
                    return replace(src,dst)
                mocked.side_effect=retry
                grade_admin.atomic_write(path,"new")
                self.assertEqual(mocked.call_count,3)
            self.assertEqual(path.read_text(encoding="utf-8"),"new")
            self.assertEqual(list(Path(root).iterdir()),[path])
    def test_permanent_permission_error_preserves_original(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"review.json";path.write_text("old",encoding="utf-8")
            err=PermissionError("access denied");err.winerror=5
            with patch.object(grade_admin.os,"replace",side_effect=err) as mocked,patch.object(grade_admin.time,"sleep"):
                with self.assertRaises(PermissionError):grade_admin.atomic_write(path,"new")
                self.assertEqual(mocked.call_count,7)
            self.assertEqual(path.read_text(encoding="utf-8"),"old")
            self.assertEqual(list(Path(root).iterdir()),[path])
    def test_non_windows_error_not_retried(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"review.json"
            with patch.object(grade_admin.os,"replace",side_effect=PermissionError("denied")) as mocked:
                with self.assertRaises(PermissionError):grade_admin.atomic_write(path,"new")
                self.assertEqual(mocked.call_count,1)
