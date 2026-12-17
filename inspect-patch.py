# Temporary diagnostic v4.
import pathlib
s = pathlib.Path('assets/index-BV1rm2xC.js').read_text(encoding='utf-8')
def show(label, needle, before=220, after=420):
    print('===', label, repr(needle), 'count', s.count(needle))
    start = 0
    for _ in range(4):
        i = s.find(needle, start)
        if i < 0:
            break
        print(repr(s[max(0, i-before):i+after]))
        start = i + len(needle)
show('bridge', 'STRATUM_CONNECTED')
show('blocksplus', 'blocksFound+1')
show('spv', 'Speculative Empty')
show('jackpotlog', 'JACKPOT] Block')
show('frankfurt', 'Frankfurt Edge')
show('jitter', 'jitterMs:Math.max')
show('autoselected', 'Relay auto-selected')
show('manual', 'Manual relay selected')
