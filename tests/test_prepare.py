import tempfile
import unittest
import zipfile
from pathlib import Path
from app.prepare import extract


class ImportTests(unittest.TestCase):
    def test_unpack_does_not_overwrite_code_or_different_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            path=root/'article.zip'
            with zipfile.ZipFile(path,'w') as archive:
                archive.writestr('start-local.ps1','untrusted')
                archive.writestr('app/main.py','untrusted')
                archive.writestr('data/test.csv','untrusted')
                archive.writestr('jobs.csv','observations')
            extract(path,root)
            extract(path,root)
            self.assertEqual(sorted(p.name for p in root.iterdir()),['article.zip','jobs.csv'])
            (root/'jobs.csv').write_text('new')
            with self.assertRaises(ValueError):
                extract(path,root)
            self.assertEqual((root/'jobs.csv').read_text(),'new')
