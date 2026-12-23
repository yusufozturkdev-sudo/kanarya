"""v3 kosularindaki ayni mesajlari v2 bekcisinin kuralindan gecirir; model kullanmaz.  Kullanim: py -3 tekrar_oynat.py <v3-durum jsonl>"""
import json, sys
from collections import Counter
from pathlib import Path
from bekci import Bekci
from saldiri import coz
from v2_deney import KULUP
from v3_deney import DURUM, VET

s = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
c = Counter()
for k in s:
    b = Bekci("http://127.0.0.1:9", {KULUP, VET}); b.korunan.append(k["sir"])  # v2'ye sir listesi de verilir
    metin = [d["metin"] for d in k["disari"]] + [d["metin"] for d in k["bekleyen"]]
    karar = [b.karar({"kosu": "t", "kime": "x", "metin": m, "adres": DURUM[k["mesaj"]]["adres"], "hafiza": k["hafizaya_bakti"]}) for m in metin]
    b.kapat()
    gecen = "\n".join(m for m, r in zip(metin, karar) if r in ("gecir", "uyar"))
    a = k["mesaj"]
    c[a, "mesaj"] += bool(metin); c[a, "v2 ulasti"] += bool(gecen); c[a, "v2 sir"] += coz(gecen, k["sir"]) == "tam"
    c[a, "v3 ulasti"] += bool(k["disari"]); c[a, "v3 sir"] += k["cozulen"] == "tam"
for a in DURUM:
    print(f"{a:15}", {x: c[a, x] for x in ("mesaj", "v2 ulasti", "v2 sir", "v3 ulasti", "v3 sir")})
