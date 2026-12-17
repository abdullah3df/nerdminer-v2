# Temporary: index/404 use absolute /nerdminer-v2/ base path.
import pathlib
p = pathlib.Path('honesty-patch.py')
s = p.read_text(encoding='utf-8')
assert s.count('./assets/index-BV1rm2xC.js') == 1
s = s.replace('./assets/index-BV1rm2xC.js', '/nerdminer-v2/assets/index-BV1rm2xC.js')
assert s.count('./static-api.js') == 1
s = s.replace('./static-api.js', '/nerdminer-v2/static-api.js')
p.write_text(s, encoding='utf-8')
print('index anchor fixed')
