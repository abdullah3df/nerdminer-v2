# Temporary: correct two anchors + optional wordings in honesty-patch.py
import pathlib
p = pathlib.Path('honesty-patch.py')
s = p.read_text(encoding='utf-8')
q = chr(92)  # backslash, avoids escape ambiguity
def rep(old, new):
    global s
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
rep('m.type===' + q + '"STRATUM_CONNECTED' + q + '"?this.isConnected=!0',
    'm.type===' + q + '"STRATUM_CONNECTED' + q + '"?(this.isConnected=!0')
rep('m.type===' + q + '"STRATUM_CONNECTED' + q + '"?this.isConnected=!1',
    'm.type===' + q + '"STRATUM_CONNECTED' + q + '"?(this.isConnected=!1')
rep('[0-9eE.+]+' + q + '}' + q + ')' + q + '),',
    '[0-9eE.+]+' + q + ')' + q + '}' + q + ')' + q + '),')
rep('[SPV] Speculative Empty Block #${X+1} injected (3.125 BTC target). Mining header instantly while pool syncs.',
    '[0.08ms SPV Pre-Miner] Injected Speculative Empty-Block template for Block #${X} (1.5s head-start!)')
jitter_rx = 'jitterMs:Math' + q + '.max' + q + '(1,Math' + q + '.round' + q + '(Math' + q + '.abs' + q + '([^)]*' + q + ')' + q + '*' + q + '.3' + q + ')' + q + ')'
extra = (
    'addrx("relay eu name honest rx", r\'name:"[^"]*Frankfurt[^"]*"\', \'name:"Latency probe: mempool.space"\', "opt")' + chr(10) +
    'addrx("relay jitter honest rx", r\'' + jitter_rx + '\', \'jitterMs:0\', "opt")' + chr(10) +
    'addrx("relay auto log honest rx", r\'Relay auto-selected:[^`]*\', \'Fastest latency probe - probe only, no mining relay connection\', "opt")' + chr(10) +
    'addrx("relay manual log honest rx", r\'Manual relay selected:[^`]*\', \'Latency probe selected - probe only, does not route mining traffic\', "opt")' + chr(10)
)
marker = '# --- /api honesty'
assert s.count(marker) == 1
s = s.replace(marker, extra + marker)
p.write_text(s, encoding='utf-8')
print('anchors fixed')
