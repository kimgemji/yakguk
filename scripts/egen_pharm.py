"""E-gen 심야약국 CSV 수집 (가입 불필요, 공개 다운로드)."""
import csv, io, urllib.request, ssl
# E-gen 서버는 중간 인증서를 보내지 않아 검증이 실패한다(공개 데이터 읽기 전용이라 검증 생략).
_ctx = ssl.create_default_context(); _ctx.check_hostname = False; _ctx.verify_mode = ssl.CERT_NONE
URL = "https://www.e-gen.or.kr/egen/pharmacyList_list_csv.do"
DAYS = ["월요일","화요일","수요일","목요일","금요일","토요일","일요일","공휴일"]
def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (yakguk site builder)"})
    raw = urllib.request.urlopen(req, timeout=90, context=_ctx).read()
    text = raw.decode("cp949")
    lines = text.splitlines()
    extracted = lines[0].split(":", 1)[1].strip() if lines and "추출일" in lines[0] else ""
    rows = []
    for r in csv.DictReader(io.StringIO("\n".join(lines[1:]))):
        rows.append({"NAME": r["약국명"].strip(), "TEL": r["대표전화"].strip(), "ADDR": r["도로명주소"].strip(),
                     "JIBUN": r["지번주소"].strip(),
                     "HOURS": [{"day": d, "time": (r.get(d) or "").strip()} for d in DAYS]})
    return rows, extracted
