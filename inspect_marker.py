from pathlib import Path
text = Path('app.py').read_bytes().decode('utf-8')
marker = "\r\n\r\n\r\n@app.route('/attendance')"
print('marker exists?', marker in text)
if marker in text:
    idx = text.index(marker)
    print('marker idx', idx)
    print('before marker repr:', repr(text[idx-40:idx]))
else:
    print('marker not found?')
