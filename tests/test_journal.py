"""Read-only journal integrity; handwritten Markdown is never rewritten."""
from dataclasses import asdict
import hashlib
from pathlib import Path
import tempfile
import unittest
from queuetie.errors import TaskError
from queuetie.journal import parse_journal, read_journal


def record(ident='01.01', payload='Verified café.\n', newline='\n', prefix=True):
    digest=hashlib.sha256(payload.encode('utf-8')).hexdigest()
    body=(f'<!-- task-completion: {ident} {digest} -->{newline}'
          + payload + f'<!-- /task-completion: {ident} {digest} -->{newline}')
    return (f'<a id="todo-{ident.lower().replace(".", "-")}"></a>{newline}'
            f'## {ident} — Kept title{newline}{newline}' + body) if prefix else body


class JournalTests(unittest.TestCase):
    def test_mixed_journal_exact_spans_and_unknown_provenance(self):
        text='# Handwritten journal\n\nIntro retained.\n\n'+record()+'\nAfterward retained.\n'
        journal=parse_journal(text, name='history/DONE.md')
        self.assertEqual(journal.text,text)
        self.assertEqual(len(journal.records),1)
        entry=journal.records[0]
        self.assertEqual(entry.task,'01.01')
        self.assertEqual(entry.payload,'Verified café.\n')
        self.assertEqual(text[entry.payload_start:entry.payload_end],entry.payload)
        self.assertIsNone(entry.recorded_at)
        self.assertIsNone(entry.head)
        self.assertEqual(journal.sections['01.01'].title,'Kept title')

    def test_recorded_date_and_commit_are_parsed_not_inferred(self):
        text=record().replace('<!-- task-completion:',
            '### Completion recorded 2026-09-15\n\nCanonical task: [01.01](WORK.md#todo-01-01). '
            +'Recorded at HEAD `'+'a'*40+'`.\n\n<!-- task-completion:',1)
        entry=parse_journal(text).records[0]
        self.assertEqual(entry.recorded_at,'2026-09-15')
        self.assertEqual(entry.head,'a'*40)
        self.assertEqual(entry.provenance,'git')

    def test_unknown_and_explicit_no_git_provenance_are_distinct(self):
        text=record().replace('<!-- task-completion:',
              '### Completion recorded 2026-09-15\n\nRecorded without Git history.\n\n<!-- task-completion:',1)
        entry=parse_journal(text).records[0]
        self.assertIsNone(entry.head)
        self.assertEqual(entry.provenance,'no-git')
        self.assertEqual(parse_journal(record()).records[0].provenance,'unknown')

    def test_unicode_crlf_payload_is_hashed_exactly(self):
        text=record(payload='\u03bb café\r\nsecond line\r\n',newline='\r\n')
        self.assertEqual(parse_journal(text).text,text)
        with self.assertRaisesRegex(TaskError,'altered|digest'):
            parse_journal(text.replace('\r\n','\n'))

    def test_fenced_examples_do_not_create_sections_or_records(self):
        example='```markdown\n'+record()+'<!-- task-completion: broken -->\n```\n'
        journal=parse_journal(example+record('01.02'))
        self.assertEqual(set(journal.sections),{'01.02'})
        self.assertEqual([r.task for r in journal.records],['01.02'])
        self.assertEqual(parse_journal(record(payload=example)).records[0].payload,example)

    def test_payload_corruption_reports_file_line_and_task(self):
        text=record().replace('Verified café.','Unverified claim.')
        with self.assertRaisesRegex(TaskError,r'history/DONE.md:4:.*01.01.*(altered|digest)'):
            parse_journal(text,name='history/DONE.md')

    def test_invalid_utf8_reports_byte_location_and_preserves_input(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'DONE.md';path.write_bytes(b'Journal\n\xff')
            before=(path.read_bytes(),path.stat().st_mtime_ns)
            with self.assertRaisesRegex(TaskError,r'DONE.md.*UTF-8.*byte 8'):
                read_journal(path)
            self.assertEqual((path.read_bytes(),path.stat().st_mtime_ns),before)

    def test_read_changes_neither_bytes_nor_mtime(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'DONE.md';path.write_bytes(record().encode())
            before=(path.read_bytes(),path.stat().st_mtime_ns)
            self.assertEqual(read_journal(path).records[0].task,'01.01')
            self.assertEqual((path.read_bytes(),path.stat().st_mtime_ns),before)

    def test_malformed_and_incomplete_markers_fail_with_location(self):
        digest=hashlib.sha256(b'Verified caf\xc3\xa9.\n').hexdigest()
        valid=record()
        variants=[valid.replace('<!-- task-completion: 01.01', '<!-- task-completion: invalid',1),
                  valid.replace(digest,'no-hash',1),
                  valid[:valid.index('<!-- /task-completion:')],
                  valid.replace('<!-- /task-completion: 01.01','<!-- /task-completion: 01.02'),
                  valid.replace('<!-- task-completion:', '<!-- /task-completion:',1),
                  valid.replace('Verified café.\n',record(prefix=False)),
                  valid.replace('<!-- task-completion:', 'prose <!-- task-completion:',1)]
        for text in variants:
            with self.subTest(text=text),self.assertRaisesRegex(TaskError,r'DONE.md:[0-9]+:'):
                parse_journal(text)

    def test_duplicate_and_displaced_sections_and_records_rejected(self):
        for text in [record()+record(),record()+record(prefix=False),
                     record().replace('## 01.01','## 01.02'),record(prefix=False),
                     record().replace('Verified café.\n','## 01.02 — Wrong section\nVerified café.\n')]:
            with self.subTest(text=text),self.assertRaises(TaskError):
                parse_journal(text)

    def test_invalid_recorded_date_and_commit_rejected(self):
        for context in ['### Completion recorded 2026-02-30\n',
                        'Recorded at HEAD `not-a-commit`.\n']:
            text=record().replace('<!-- task-completion:', context+'\n<!-- task-completion:',1)
            with self.subTest(context=context),self.assertRaises(TaskError):
                parse_journal(text)

    def test_handwritten_heading_only_sections_and_empty_journal(self):
        text='## 01.01 — Old task\n\nHandwritten evidence only.\n'
        self.assertEqual(parse_journal(text).records,())
        self.assertEqual(parse_journal(text).sections['01.01'].title,'Old task')
        self.assertEqual(parse_journal('').sections,{})

    def test_handwritten_old_provenance_is_not_inherited_by_next_record(self):
        context = ('Earlier handwritten note: Recorded at HEAD `' + 'a'*40 + '`.\n\n'
                   '### Completion recorded 2026-09-15\n\nRecorded without Git history.\n\n')
        text=record().replace('<!-- task-completion:',context+'<!-- task-completion:',1)
        entry=parse_journal(text).records[0]
        self.assertEqual(entry.provenance,'no-git')
        self.assertIsNone(entry.head)
