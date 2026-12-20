import re
from pathlib import Path
D = Path(__file__).parent / "deckart/project/slides"
G = {'Memory and Storage':'記憶體與儲存','Optical Communication':'光通訊','AI Compute Chips':'AI 運算晶片','AI Servers and Networking':'AI 伺服器與網通',
     'Semiconductor Equipment':'半導體設備','Connectors and Components':'連接器與零組件','Data Center Power and Cooling':'電力與散熱'}
lead = [('MU','記憶體與儲存',862,-34),('LITE','光通訊',723,-39),('WDC','記憶體與儲存',714,-51),('STX','記憶體與儲存',627,-44),('MRNA','醫療保健',479,-10),
        ('AMD','AI 運算晶片',325,-21),('CIEN','光通訊',246,-53),('DELL','AI 伺服器與網通',216,-40),('COHR','光通訊',210,-31),('VLO','能源',206,-22)]
p = D/'leaders.html'; t = p.read_text(encoding='utf-8')
rows = ''.join(f'<tr><td>{a}</td><td>{b}</td><td style="text-align:right">+{c}%</td><td style="text-align:right">{d}%</td></tr>\n' for a,b,c,d in lead)
t, n = re.subn(r'(<tr class="hd">.*?</tr>\n)(?:<tr><td>.*?</tr>\n){10}', lambda m: m.group(1)+rows, t, count=1, flags=re.S); assert n == 1
for a,b in [('<p class="num">18 / 13</p><p class="lab">漲幅前 30 名中，科技股 18 檔','<p class="num">20 / 13</p><p class="lab">漲幅前 30 名中，科技股 20 檔'),
            ('<p class="num">+29% / +22%</p><p class="lab">重建市值加權／中位數個股；489 檔中 366 檔上漲','<p class="num">+29% / +18%</p><p class="lab">重建市值加權／中位數個股；489 檔中 349 檔上漲'),
            ('<p class="num">13.3 / 29.1 點</p><p class="lab">貢獻最大的 10 檔合計：AAPL、GOOGL、GOOG、MU、LLY、AMD、AVGO、AMZN、JNJ、WMT','<p class="num">14.1 / 29.2 點</p><p class="lab">貢獻最大的 10 檔合計：AAPL、GOOGL、GOOG、MU、AVGO、AMD、LLY、AMZN、META、PLTR'),
            ('現在多已從高點回落 31–58%','現在多已從高點回落 21–53%'),('2024-12-31 收盤至 2026-12-04','2024-12-31 收盤至 2026-12-18')]:
    assert t.count(a) == 1, a; t = t.replace(a, b)
p.write_text(t, encoding='utf-8')
mem = """NVDA AI Compute Chips 36.4% 空頭 -6.3%
AVGO AI Compute Chips 20.1% 整理 +10.5%
MU Memory and Storage 9.8% 整理 +14.3%
AMD AI Compute Chips 9.1% 多頭 -3.3%
ANET AI Servers and Networking 3.1% 多頭 +16.6%
AMAT Semiconductor Equipment 2.8% 空頭 -6.7%
LRCX Semiconductor Equipment 2.6% 空頭 -6.7%
DELL AI Servers and Networking 2.4% 整理 +13.1%
KLAC Semiconductor Equipment 2.1% 整理 +5.5%
APH Connectors and Components 2.1% 多頭 +3.0%
STX Memory and Storage 1.5% 整理 +18.9%
WDC Memory and Storage 1.5% 整理 +26.8%
SNDK Memory and Storage 1.1% 空頭 -4.9%
GLW Optical Communication 1.0% 空頭 +3.2%
VRT Data Center Power and Cooling 0.8% 空頭 -1.3%
HPE AI Servers and Networking 0.7% 整理 +5.9%
LITE Optical Communication 0.7% 整理 +25.4%
TEL Connectors and Components 0.7% 多頭 +1.5%
COHR Optical Communication 0.6% 整理 +37.8%
CIEN Optical Communication 0.5% 空頭 +10.0%
TER Semiconductor Equipment 0.4% 空頭 +4.4%
SMCI AI Servers and Networking 0.2% 空頭 +6.9%"""
R = []
for line in mem.splitlines():
    tk, rest = line.split(' ', 1); w, st, r1 = rest.rsplit(' ', 3)[1:]; grp = rest.rsplit(' ', 3)[0]
    R.append(f'<tr><td>{tk}</td><td>{G[grp]}</td><td style="text-align:right">{w}</td><td>{st}</td><td style="text-align:right">{r1}</td></tr>\n')
p = D/'members.html'; t = p.read_text(encoding='utf-8')
parts = re.split(r'(<tr class="hd">.*?</tr>\n)', t, flags=re.S)   # [pre, hd1, body1+..., hd2, body2+post]
assert len(parts) == 5
b1 = re.sub(r'(?:<tr><td>.*?</tr>\n)+', ''.join(R[:11]), parts[2], count=1)
b2 = re.sub(r'(?:<tr><td>.*?</tr>\n)+', ''.join(R[11:]), parts[4], count=1)
t = parts[0] + parts[1] + b1 + parts[3] + b2
for a,b in [('前五大占名單市值 77%','前五大占名單市值 78%'),('資料日 2026-12-04','資料日 2026-12-18')]:
    assert t.count(a) == 1, a; t = t.replace(a, b)
p.write_text(t, encoding='utf-8'); print('ok')
