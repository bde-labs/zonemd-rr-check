"""Check the fields of one saved ZONEMD RDATA line."""

import sys


def read_file(path):
    with open(path, 'rb') as source:
        return source.read(2049)


def number(token, limit, maximum):
    if not 1 <= len(token) <= limit or any(c < '0' or c > '9' for c in token):
        return None
    value = int(token)
    return value if value <= maximum else None


def check_line(data):
    if len(data) > 2048:
        return ['error too-large']
    if b'\0' in data:
        return ['error bad-encoding']
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return ['error bad-encoding']
    if line.endswith('\r\n'):
        line = line[:-2]
    elif line.endswith(('\r', '\n')):
        line = line[:-1]
    if '\r' in line or '\n' in line:
        return ['error extra-line']
    tokens = line.replace('\t', ' ').split(' ')
    tokens = [token for token in tokens if token]
    if tokens and len(tokens[0]) == 6 and all('A' <= c <= 'Z' or 'a' <= c <= 'z' for c in tokens[0]) and tokens[0].lower() == 'zonemd':
        tokens.pop(0)
    values = []
    for index, (name, cap, maximum) in enumerate((('serial', 10, 4294967295), ('scheme', 3, 255), ('hash', 3, 255))):
        value = number(tokens[index], cap, maximum) if len(tokens) > index else None
        if value is None:
            return ['error bad-' + name]
        values.append(value)
    digest = ''.join(tokens[3:])
    if not digest or len(digest) % 2 or any(c not in '0123456789abcdefABCDEF' for c in digest):
        return ['error bad-digest']
    serial, scheme, algorithm = values
    length = len(digest) // 2
    result = [f'serial: {serial}', f'scheme: {scheme}', f'hash-algorithm: {algorithm}', f'digest-octets: {length}']
    if scheme in (0, 255):
        result.append('error reserved-scheme')
    elif 2 <= scheme <= 239:
        result.append('info unknown-scheme')
    elif 240 <= scheme <= 254:
        result.append('info private-scheme')
    if algorithm in (0, 255):
        result.append('error reserved-hash')
    else:
        if 3 <= algorithm <= 239:
            result.append('info unknown-hash')
        elif 240 <= algorithm <= 254:
            result.append('info private-hash')
        if length < 12:
            result.append('error short-digest')
        elif algorithm in (1, 2):
            if length != (48 if algorithm == 1 else 64):
                result.append('error bad-digest-length')
        else:
            result.append('info unchecked-digest-length')
    return result


def main(argv=None, opener=None):
    if argv is None:
        argv = sys.argv[1:]
    if opener is None:
        opener = read_file
    if len(argv) == 1 and argv[0] in ('-h', '--help'):
        print('usage: zonemd-rr-check <file>')
        return 0
    if len(argv) != 1 or not argv[0] or argv[0].startswith('-') or any(c in argv[0] for c in ('\n', '\r', '\0')):
        print('zonemd-rr-check: usage error', file=sys.stderr)
        return 2
    try:
        data = opener(argv[0])
    except (OSError, ValueError):
        print('zonemd-rr-check: unreadable', file=sys.stderr)
        return 2
    lines = check_line(data)
    print('\n'.join(lines))
    return int(any(line.startswith('error ') for line in lines))


if __name__ == '__main__':
    sys.exit(main())
