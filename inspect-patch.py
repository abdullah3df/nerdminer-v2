# Temporary diagnostic: print exact bundle contexts for failed patch anchors.
import pathlib
s = pathlib.Path('assets/index-BV1rm2xC.js').read_text(encoding='utf-8')
def show(label, needle, before=80, after=420):
    i = s.find(needle)
    print('===', label, 'count', s.count(needle), 'at', i)
    if i >= 0:
        print(repr(s[max(0, i-before):i+after]))
show('tryWS', 'tryWebSocket(')
show('onopen', 'this.ws.onopen')
show('authorize', 'authorizeMsgId')
show('stratum-error', 'Stratum error')
show('ping', 'lastPingSentTime')
show('template-log', 'New Mainnet Block Candidate')
show('spv', 'Speculative')
show('sig', 'injected signature')
show('fullblock', 'isFullBlock')
show('jackpot-stats', '10845')
show('jackpot-log', 'JACKPOT')
show('relay', 'eu-fra')
show('relay-log', 'Auto-Routing')
show('relay-selected', 'auto-selected')
