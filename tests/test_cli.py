import sys
import subprocess
import unittest

from zonemd_rr_check.cli import check_line, main


CLEAN = 'serial: 1\nscheme: 1\nhash-algorithm: 1\ndigest-octets: 48\n'
FAIL = 'serial: 1\nscheme: 1\nhash-algorithm: 1\ndigest-octets: 20\nerror bad-digest-length\n'
HEX = 'ab' * 48


class Stream:
    def __init__(self):
        self.value = ''

    def write(self, value):
        self.value += value

    def flush(self):
        pass


class Tests(unittest.TestCase):
    def invoke(self, args, data=b''):
        old_out, old_err = sys.stdout, sys.stderr
        out, err = Stream(), Stream()
        try:
            sys.stdout, sys.stderr = out, err
            status = main(args, lambda path: data)
        finally:
            sys.stdout, sys.stderr = old_out, old_err
        return status, out.value, err.value

    def test_help_short(self):
        self.help_check('-h')

    def test_help_long(self):
        self.help_check('--help')

    def help_check(self, flag):
        for columns in ('40', '80'):
            result = subprocess.run([sys.executable, '-B', '-m', 'zonemd_rr_check', flag], env={'COLUMNS': columns}, capture_output=True)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'usage: zonemd-rr-check <file>\n', b''))

    def test_missing_path(self):
        self.unreadable('missing-file-that-is-not-created')

    def test_directory(self):
        self.unreadable('.')

    def unreadable(self, path):
        result = subprocess.run([sys.executable, '-B', '-m', 'zonemd_rr_check', path], capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'zonemd-rr-check: unreadable\n'))

    def module_check(self, module):
        for sample in ('clean', 'failing'):
            path = 'samples/' + sample + '.txt'
            result = subprocess.run([sys.executable, '-B', '-m', module, path], capture_output=True)
            with open(path, 'rb') as source:
                direct = self.invoke([path], source.read())
            self.assertEqual((result.returncode, result.stdout.decode(), result.stderr.decode()), direct)

    def test_module_package(self):
        self.module_check('zonemd_rr_check')

    def test_module_cli(self):
        self.module_check('zonemd_rr_check.cli')

    def test_samples(self):
        for name, expected, status in (('clean', CLEAN, 0), ('failing', FAIL, 1)):
            with open('samples/' + name + '.txt', 'rb') as source:
                data = source.read()
            sample = ('ZONEMD 1 1 1 ' + 'ab' * 48 + '\n') if name == 'clean' else ('1 1 1 ' + 'cd' * 20 + '\n')
            self.assertEqual(data, sample.encode('ascii'))
            self.assertEqual(self.invoke(['sample'], data), (status, expected, ''))


def add_usage(name, args):
    def test(self):
        self.assertEqual(self.invoke(args), (2, '', 'zonemd-rr-check: usage error\n'))
    setattr(Tests, 'test_' + name, test)


for name, args in {
    'no_args': [], 'two_args': ['a', 'b'], 'unknown_flag': ['--bad'],
    'empty_arg': [''], 'dash_path': ['-'], 'newline_arg': ['a\nb'],
    'cr_arg': ['a\rb'], 'nul_arg': ['a\0b'],
}.items():
    add_usage(name, args)


def add_case(name, data, expected, status=None):
    def test(self):
        content = data.encode('utf-8') if isinstance(data, str) else data
        output = expected if expected.endswith('\n') else expected + '\n'
        code = status if status is not None else int('error ' in output)
        self.assertEqual(self.invoke(['file'], content), (code, output, ''))
    setattr(Tests, 'test_' + name, test)


def fields(serial=1, scheme=1, algorithm=1, length=48, findings=''):
    return f'serial: {serial}\nscheme: {scheme}\nhash-algorithm: {algorithm}\ndigest-octets: {length}\n' + findings


bad = {
    'too_large': (b'A' * 2049, 'too-large'), 'exact_2048': (b'A' * 2048, 'bad-serial'),
    'nul_byte': (b'\0', 'bad-encoding'), 'bad_utf8': (b'\xff', 'bad-encoding'),
    'extra_line': ('1\n2\n', 'extra-line'), 'form_feed': ('\f1 1 1 ' + HEX, 'bad-serial'),
    'vertical_tab': ('\v1 1 1 ' + HEX, 'bad-serial'), 'line_separator': ('\u20281 1 1 ' + HEX, 'bad-serial'),
    'whitespace_only': (' \t ', 'bad-serial'), 'only_zonemd': ('ZONEMD', 'bad-serial'),
    'owner_not_rdata': ('example.com. 1 1 1 ' + HEX, 'bad-serial'), 'kelvin': ('\u212aonemd 1 1 1 ' + HEX, 'bad-serial'),
    'two_zonemd': ('ZONEMD ZONEMD 1 1 1 ' + HEX, 'bad-serial'), 'empty': ('', 'bad-serial'),
    'serial_too_big': ('4294967296 1 1 ' + HEX, 'bad-serial'), 'serial_eleven_digits': ('00000000001 1 1 ' + HEX, 'bad-serial'),
    'serial_plus': ('+1 1 1 ' + HEX, 'bad-serial'), 'serial_word': ('SIMPLE 1 1 ' + HEX, 'bad-serial'),
    'missing_scheme': ('1', 'bad-scheme'), 'scheme_256': ('1 256 1 ' + HEX, 'bad-scheme'),
    'scheme_four_digits': ('1 0001 1 ' + HEX, 'bad-scheme'), 'scheme_word': ('1 SHA384 1 ' + HEX, 'bad-scheme'),
    'unicode_digit': ('1 \u0661 1 ' + HEX, 'bad-scheme'), 'missing_hash': ('1 1', 'bad-hash'),
    'hash_word': ('1 1 sha512 ' + HEX, 'bad-hash'), 'hash_256': ('1 1 256 ' + HEX, 'bad-hash'),
    'missing_digest': ('1 1 1', 'bad-digest'), 'digest_spaces': ('1 1 1 \t ', 'bad-digest'),
    'odd': ('1 1 1 abc', 'bad-digest'), 'odd_split': ('1 1 1 a b c', 'bad-digest'),
    'paren': ('1 1 1 (' + HEX + ')', 'bad-digest'), 'semicolon': ('1 1 1 ' + HEX + ';', 'bad-digest'),
}
for name, (data, error) in bad.items():
    add_case(name, data, 'error ' + error)

for name, suffix in (('trailing_lf', '\n'), ('trailing_crlf', '\r\n'), ('trailing_cr', '\r')):
    add_case(name, 'ZONEMD 1 1 1 ' + HEX + suffix, CLEAN)
for name, data, serial in (
    ('lower_prefix', 'zonemd 0000000001 001 01 ' + HEX, 1),
    ('leading_zeros', '0001 001 001 ' + HEX, 1), ('upper_hex', '1 1 1 ' + HEX.upper(), 1),
    ('split_hex', '1 1 1 ' + HEX[:5] + ' ' + HEX[5:], 1), ('tab_separators', '1\t1\t1\t' + HEX, 1),
    ('zero_digest', '1 1 1 ' + '0' * 96, 1), ('max_serial', '4294967295 1 1 ' + HEX, 4294967295),
):
    add_case(name, data, fields(serial=serial))
add_case('clean_sample', 'ZONEMD 1 1 1 ' + HEX + '\n', CLEAN)
add_case('failing_sample', '1 1 1 ' + 'cd' * 20 + '\n', FAIL)


def verdict(name, scheme, algorithm, length, findings='', serial=1):
    add_case(name, f'{serial} {scheme} {algorithm} ' + 'ee' * length, fields(serial, scheme, algorithm, length, findings))


verdict('hash2_64', 1, 2, 64)
for algorithm, lengths in ((2, (48, 12, 11)), (1, (11, 64, 12))):
    for length in lengths:
        verdict(f'hash{algorithm}_{length}', 1, algorithm, length, 'error ' + ('short-digest' if length < 12 else 'bad-digest-length') + '\n')
verdict('unknown_hash_floor', 1, 3, 12, 'info unknown-hash\ninfo unchecked-digest-length\n')
verdict('unknown_hash_short', 1, 3, 11, 'info unknown-hash\nerror short-digest\n')
add_case('hash_000', '1 1 000 ' + HEX, fields(algorithm=0, findings='error reserved-hash\n'))
verdict('hash_255', 1, 255, 16, 'error reserved-hash\n')
verdict('reserved_hash_short', 1, 0, 11, 'error reserved-hash\n')
for scheme in (0, 255):
    verdict(f'scheme_{scheme}', scheme, 1, 48, 'error reserved-scheme\n')
for scheme in (2, 239):
    verdict(f'scheme_{scheme}', scheme, 1, 48, 'info unknown-scheme\n')
for scheme in (240, 241, 254):
    verdict(f'scheme_{scheme}_clean', scheme, 1, 48, 'info private-scheme\n')
verdict('private_scheme_short_hash1', 241, 1, 20, 'info private-scheme\nerror bad-digest-length\n')
verdict('private_hash_16', 1, 240, 16, 'info private-hash\ninfo unchecked-digest-length\n')
verdict('private_hash_254', 1, 254, 16, 'info private-hash\ninfo unchecked-digest-length\n')
verdict('private_hash_short', 1, 240, 11, 'info private-hash\nerror short-digest\n')
verdict('both_reserved', 0, 0, 12, 'error reserved-scheme\nerror reserved-hash\n')
verdict('unknown_private_short', 2, 240, 10, 'info unknown-scheme\ninfo private-hash\nerror short-digest\n', 9)
verdict('hash_239', 1, 239, 12, 'info unknown-hash\ninfo unchecked-digest-length\n')
add_case('file_2048', '1 1 1 ' + 'a' * 2042, fields(length=1021, findings='error bad-digest-length\n'))

if __name__ == '__main__':
    unittest.main()
