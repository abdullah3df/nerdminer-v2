# Temporary diagnostic v3.
import pathlib
s = pathlib.Path('assets/index-BV1rm2xC.js').read_text(encoding='utf-8')
def show(label, needle, before=120, after=520):
    print('===', label, repr(needle), 'count', s.count(needle))
    start = 0
    for _ in range(4):
        i = s.find(needle, start)
        if i < 0:
            break
        print(repr(s[max(0, i-before):i+after]))
        start = i + len(needle)
show('onopen', 'this.ws.onopen')
show('workerauth', 'Worker authorized')
show('pingassign', 'pingMs=')
show('jackpotfn', '108450000000000')
show('jackpot', 'JACKPOT')
show('stratumconnected', 'Stratum Connected')
show('livemainnet', 'Live Mainnet')
