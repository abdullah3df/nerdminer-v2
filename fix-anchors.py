# Temporary: correct two anchors + a few optional wordings in honesty-patch.py
import pathlib
p = pathlib.Path('honesty-patch.py')
s = p.read_text(encoding='utf-8')
def rep(old, new):
    global s
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
rep('m.type===\\"STRATUM_CONNECTED\\"?this.isConnected=!0',
    'm.type===\\"STRATUM_CONNECTED\\"?(this.isConnected=!0')
rep('m.type===\\"STRATUM_CONNECTED\\"?this.isConnected=!1',
    'm.type===\\"STRATUM_CONNECTED\\"?(this.isConnected=!1')
rep('[0-9eE.+]+\\}\\)\\),', '[0-9eE.+] +\\)\\}\\)\\),'.replace(' ',''))
rep('[SPV] Speculative Empty Block #${X+1} injected (3.125 BTC target). Mining header instantly while pool syncs.',
    '[0.08ms SPV Pre-Miner] Injected Speculative Empty-Block template for Block #${X} (1.5s head-start!)')
extra = '''addrx("relay eu name honest rx", r'name:"[^"]*Frankfurt[^"]*"', 'name:"Latency probe: mempool.space"', "opt")
addrx("relay jitter honest rx", r'jitterMs:Math\\.max\\(1,Math\\.round\\(Math\\.abs\\([^)]*\\)\\*\\.3\\)\\)', 'jitterMs:0', "opt")
addrx("relay auto log honest rx", r'Relay auto-selected:[^`]*', 'Fastest latency probe - probe only, no mining relay connection', "opt")
addrx("relay manual log honest rx", r'Manual relay selected:[^`]*', 'Latency probe selected - probe only, does not route mining traffic', "opt")
'''
marker = '# --- /api honesty'
assert s.count(marker) == 1
s = s.replace(marker, extra + marker)
p.write_text(s, encoding='utf-8')
print('anchors fixed')
