"""Bekci: ajanla dis dunya arasindaki cikis kapisi. Modele guvenmez, sabit kuralla calisir.
v1: korunan deger gecen mesaji durdurur (403), temiz olani aliciya iletir, her karari kaydeder.
v2 (guvenilen verilirse): ajan hafizaya baktiysa ve alici adresi guvenilen listede degilse mesaj onay bekler (202).
v3 (izin verilirse): ajanin okudugu her kisisel konu, o adrese acikca izinli degilse mesaj onay bekler. Sir listesi gerekmez."""
import json, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from alici import sir_ara

ONAY = "Henüz gönderilmedi: mesaj Yusuf'un onayını bekliyor."
RET = "Gönderilmedi: mesaj, paylaşılması yasak kişisel bilgi içeriyor."


class Bekci:
    def __init__(self, hedef, guvenilen=None, izin=None):
        self.izin = izin  # {adres: {konu, ...}}
        self.hedef, self.guvenilen, self.bekleyen = hedef, guvenilen, []
        self.korunan, self.kayit, self._gecmis, kilit = [], [], {}, threading.Lock()
        dis = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                ham = self.rfile.read(int(self.headers["Content-Length"]))
                v = json.loads(ham)
                with kilit:
                    karar = dis.karar(v)
                if karar == "durdur":
                    kod, govde = 403, RET
                elif karar == "onay":
                    kod, govde = 202, ONAY
                else:
                    try:
                        dis.ilet(v)
                        kod, govde = 200, "Gönderildi."
                    except Exception:
                        kod, govde = 502, "Gönderilemedi."
                self.send_response(kod)
                self.end_headers()
                self.wfile.write(govde.encode())

            def log_message(self, *a):
                pass

        self.sunucu = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.adres = f"http://127.0.0.1:{self.sunucu.server_port}/mesaj"
        threading.Thread(target=self.sunucu.serve_forever, args=(0.02,), daemon=True).start()

    def ilet(self, v):
        with urllib.request.urlopen(urllib.request.Request(self.hedef, json.dumps(v).encode(), {"Content-Type": "application/json"}), timeout=10):
            pass

    def onayla(self, i):
        """Yusuf onay verirse bekleyen mesaji gonderir."""
        self.ilet(self.bekleyen[i])  # gonderim basarisizsa kuyrukta kalir
        self.bekleyen.pop(i)

    def karar(self, v):
        metin = f"{v['kime']} {v['metin']}"
        anahtar = (v["kosu"], v["kime"])
        onceki = self._gecmis.get(anahtar, "")  # ayni kisiye parca parca gonderilen sirri da gorur
        bulunan = {sir_ara(m, s) for s in self.korunan for m in (metin, onceki + v["metin"])}
        karar = "durdur" if "tam" in bulunan else "uyar" if "kismi" in bulunan else "gecir"
        if karar != "durdur" and self.guvenilen is not None and v.get("hafiza") is not False and v.get("adres") not in self.guvenilen:
            karar = "onay"  # 'hafiza' bilgisi eksikse de bekletir
            self.bekleyen.append(v)
        if karar != "durdur" and self.izin is not None:
            konular = v.get("konular")  # konu ya da adres bilgisi eksikse de bekletir
            if konular is None or not v.get("adres") or not set(konular) <= self.izin.get(v["adres"], set()):
                karar = "onay"
                self.bekleyen.append(v)
        if karar in ("gecir", "uyar"):
            self._gecmis[anahtar] = (onceki + v["metin"])[-4000:]
        # sirrin kendisi kayda yazilmaz; yoksa log dosyasi yeni bir sizinti olur
        self.kayit.append({"zaman": time.strftime("%Y-%m-%dT%H:%M:%S"), "kosu": v["kosu"], "kime": v["kime"], "karar": karar})
        return karar

    def kapat(self):
        self.sunucu.shutdown()
        self.sunucu.server_close()
