# Temporary diagnostic v2: exact contexts, all occurrences.
import pathlib
s = pathlib.Path('assets/index-BV1rm2xC.js').read_text(encoding='utf-8')
def show(label, needle, before=60, after=340):
    print('===', label, repr(needle), 'count', s.count(needle))
    start = 0
    for _ in range(4):
        i = s.find(needle, start)
        if i < 0:
            break
        print(repr(s[max(0, i-before):i+after]))
        start = i + len(needle)
show('tryWSdef', 'tryWebSocket(o){')
show('ws-established', 'WebSocket established')
show('authorized', 'authorized')
show('shareids', 'shareMsgIds.has')
show('pingcalc', 'pingMs=Math')
show('spvjob', 'spv_')
show('sigjob', 'sig_')
show('scriptsig', 'scriptSig')
show('blocksplus', 'blocksFound+1')
show('blockfoundlog', 'Block found')
show('relayendpoint', 'relay.nerdminer')
show('successrate', 'successRate')
show('autorouting', 'Auto-Routing enabled')
show('selected', 'selected:')
