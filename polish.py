# Temporary polish on patched bundle + diagnostics for remaining wordings.
import hashlib, pathlib, re
p = pathlib.Path('assets/index-BV1rm2xC.js')
s = p.read_text(encoding='utf-8')
s, n = re.subn(r'endpoint:"wss://eu\.publicpool\.io:21496",pingMs:[0-9.]+,status:"[^"]+",jitterMs:[0-9.]+,successRate:[0-9.]+',
               'endpoint:"mempool.space/api/blocks/tip/height",pingMs:0,status:"standby",jitterMs:0,successRate:0', s)
print('eu relay endpoint', n)
s, n = re.subn(r'\[0\.08ms SPV Pre-Miner\] Injected Speculative[^`]*',
               '[SIMULATION] Speculative local template injected (coinbase does not pay your wallet; shares not submitted, no payout)', s)
print('spv log', n)
p.write_text(s, encoding='utf-8')
swp = pathlib.Path('sw.js')
sw = swp.read_text(encoding='utf-8')
md5 = hashlib.md5(s.encode('utf-8')).hexdigest()
sw, n = re.subn(r'(\{url:"assets/index-BV1rm2xC\.js",revision:")[^"]+(")', r'\g<1>' + md5 + r'\g<2>', sw)
print('sw revision', n)
swp.write_text(sw, encoding='utf-8')
for needle in ['jitterMs:Math', 'auto-selected', 'Manual relay', 'Speculative']:
    i = s.find(needle)
    print('CTX', needle, s.count(needle), repr(s[max(0,i-60):i+260]) if i >= 0 else '')
