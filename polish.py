# Temporary polish: EU relay endpoint string + SW revision.
import hashlib, pathlib, re
p = pathlib.Path('assets/index-BV1rm2xC.js')
s = p.read_text(encoding='utf-8')
print('eu endpoint count', s.count('wss://eu.publicpool.io:21496'))
s = s.replace('wss://eu.publicpool.io:21496', 'mempool.space/api/blocks/tip/height')
p.write_text(s, encoding='utf-8')
swp = pathlib.Path('sw.js')
sw = swp.read_text(encoding='utf-8')
md5 = hashlib.md5(s.encode('utf-8')).hexdigest()
sw, n = re.subn(r'(\{url:"assets/index-BV1rm2xC\.js",revision:")[^"]+(")', r'\g<1>' + md5 + r'\g<2>', sw)
print('sw revision', n)
swp.write_text(sw, encoding='utf-8')
