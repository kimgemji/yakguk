#!/usr/bin/env python3
"""휴일·심야 약국 찾기 정적 사이트 생성기. 출처: 중앙응급의료센터 E-gen 심야약국 공개 CSV."""
import json, os, re, sys, html, datetime, urllib.parse, shutil, hashlib, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
import egen_pharm

BASE_URL = os.environ.get("SITE_URL", "https://kimgemji.github.io/yakguk").rstrip("/")
SITE = "휴일·심야 약국 찾기"; OUT = "docs"
SLUG = {"서울특별시":"seoul","부산광역시":"busan","대구광역시":"daegu","인천광역시":"incheon","광주광역시":"gwangju",
 "대전광역시":"daejeon","울산광역시":"ulsan","세종특별자치시":"sejong","경기도":"gyeonggi","강원특별자치도":"gangwon",
 "충청북도":"chungbuk","충청남도":"chungnam","전북특별자치도":"jeonbuk","전라남도":"jeonnam","전남광주통합특별시":"jeonnam-gwangju",
 "경상북도":"gyeongbuk","경상남도":"gyeongnam","제주특별자치도":"jeju"}
SHORT = {"서울특별시":"서울","부산광역시":"부산","대구광역시":"대구","인천광역시":"인천","광주광역시":"광주","대전광역시":"대전",
 "울산광역시":"울산","세종특별자치시":"세종","경기도":"경기","강원특별자치도":"강원","충청북도":"충북","충청남도":"충남",
 "전북특별자치도":"전북","전라남도":"전남","전남광주통합특별시":"전남광주","경상북도":"경북","경상남도":"경남","제주특별자치도":"제주"}
ORDER = list(SLUG)
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})~(\d{1,2}):(\d{2})$")
DOW = {"월요일":"Monday","화요일":"Tuesday","수요일":"Wednesday","목요일":"Thursday","금요일":"Friday","토요일":"Saturday","일요일":"Sunday"}

def esc(s): return html.escape(str(s or ""), quote=True)
def pid(r): return hashlib.sha1(f"{r['NAME']}|{r['TEL']}|{r['ADDR']}".encode()).hexdigest()[:10]
def nice(t):
    m = TIME_RE.match(t or "")
    if not m: return ""
    h2 = int(m.group(3))
    end = f"익일 {h2-24:02d}:{m.group(4)}" if h2 >= 24 and not (h2 == 24 and m.group(4) == "00") else f"{h2:02d}:{m.group(4)}"
    if h2 == 24 and m.group(4) == "00": end = "24:00"
    return f"{int(m.group(1)):02d}:{m.group(2)}~{end}"

def load(offline):
    cache = json.load(open("data.json", encoding="utf-8")) if os.path.exists("data.json") else None
    if not offline:
        try:
            rows, ext = egen_pharm.fetch()
            if len(rows) < 200: raise RuntimeError(f"too few rows {len(rows)}")
            json.dump(rows, open("data.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
            json.dump({"updated": datetime.date.today().isoformat(), "extracted": ext}, open("data_meta.json","w"), ensure_ascii=False)
            return rows
        except Exception as e:
            print("E-gen 수집 실패, data.json 사용:", repr(e))
    if not cache: raise SystemExit("data.json 없음")
    return cache

def region(addr):
    p = addr.split()
    sido = p[0]
    if sido == "세종특별자치시" or len(p) < 2: return sido, "세종시" if sido == "세종특별자치시" else sido
    sg = p[1]
    if sg.endswith("시") and len(p) > 2 and p[2].endswith("구"): sg += " " + p[2]
    return sido, sg

def summary(r):
    h = {x["day"]: nice(x["time"]) for x in r["HOURS"] if nice(x["time"])}
    wd = [h.get(d) for d in ["월요일","화요일","수요일","목요일","금요일"]]
    parts = []
    if all(wd) and len(set(wd)) == 1: parts.append(f"평일 {wd[0]}")
    else: parts += [f"{d[0]} {h[d]}" for d in ["월요일","화요일","수요일","목요일","금요일"] if h.get(d)]
    for d, lab in [("토요일","토"),("일요일","일"),("공휴일","공휴일")]:
        if h.get(d): parts.append(f"{lab} {h[d]}")
    return " · ".join(parts)

def flags(r):
    h = {x["day"]: x["time"] for x in r["HOURS"] if TIME_RE.match(x["time"] or "")}
    late = any(int(TIME_RE.match(v).group(3)) * 60 + int(TIME_RE.match(v).group(4)) >= 24*60 for v in h.values())
    return {"sun": "일요일" in h, "hol": "공휴일" in h, "late": late}

def page(title, desc, path, body, crumbs=None, jsonld=None):
    url = f"{BASE_URL}/{urllib.parse.quote(path)}"
    depth = path.count("/"); root = "../" * depth if depth else "./"
    ch = ('<nav class="crumb">' + " › ".join(f'<a href="{esc(u)}">{esc(t)}</a>' if u else esc(t) for t, u in crumbs) + "</nav>") if crumbs else ""
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    if crumbs:
        items = [{"@type":"ListItem","position":n,"name":t,"item":urllib.parse.urljoin(url,u) if u is not None else url} for n,(t,u) in enumerate(crumbs,1)]
        ld += '<script type="application/ld+json">' + json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":items}, ensure_ascii=False) + "</script>"
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="google-site-verification" content="bl_mXG3A8uHUiEOoLYOzm1Vi39jvPCLZHe239-JB5Bg" />
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{esc(url)}">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml"><meta name="theme-color" content="#0d2b26"><link rel="stylesheet" href="{root}style.css">{ld}
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6432452456853918" crossorigin="anonymous"></script>
</head><body><header><a class="logo" href="{root}">💊 {SITE}</a></header><main>
{ch}{body}
<p class="warn">⚠️ 영업시간은 약국 사정으로 바뀔 수 있습니다. 방문 전 꼭 전화로 확인하세요. 응급 상황은 바로 119.</p>
</main><footer>자료: 중앙응급의료센터(E-gen) 심야약국 목록 · 기준일 {TODAY} · <a href="{root}about.html">소개</a> · <a href="{root}privacy.html">개인정보처리방침</a> · <a href="https://kimgemji.github.io/">다른 도구</a></footer><script src="{root}app.js" defer></script></body></html>"""

def hjson(r): return esc(json.dumps([{"day":x["day"],"time":x["time"]} for x in r["HOURS"]], ensure_ascii=False, separators=(",",":")))
def card(r, root):
    f = r["F"]; tags = "".join(f'<span class="tag">{t}</span>' for t, k in [("자정 넘어",'late'),("일요일",'sun'),("공휴일",'hol')] if f[k])
    return f"""<li class="card" data-hours="{hjson(r)}"><a class="name" href="{root}p/{r['ID']}.html">{esc(r['NAME'])}</a> <span class="st"></span>
<div class="tags">{tags}</div><div>{esc(r['ADDR'])}</div><div class="today"></div><a class="tel" href="tel:{esc(r['TEL'])}">📞 {esc(r['TEL'])}</a></li>"""

def write(path, content):
    full = os.path.join(OUT, path) + ("index.html" if path.endswith("/") or path == "" else "")
    os.makedirs(os.path.dirname(full) or OUT, exist_ok=True); open(full, "w", encoding="utf-8").write(content)

def main():
    global TODAY
    rows = load("--offline" in sys.argv)
    meta = json.load(open("data_meta.json")) if os.path.exists("data_meta.json") else {"updated": datetime.date.today().isoformat()}
    TODAY = meta["updated"]
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    for f in ("style.css","app.js","favicon.svg"): shutil.copy(f, OUT)
    open(os.path.join(OUT,".nojekyll"),"w").close()
    seen = set(); clean = []
    for r in rows:
        r["ID"] = pid(r)
        if r["ID"] in seen or not r["ADDR"]: continue
        seen.add(r["ID"]); r["SIDO"], r["SGG"] = region(r["ADDR"]); r["F"] = flags(r)
        if r["SIDO"] not in SLUG: SLUG[r["SIDO"]] = "r" + hashlib.sha1(r["SIDO"].encode()).hexdigest()[:6]; SHORT[r["SIDO"]] = r["SIDO"][:2]; ORDER.append(r["SIDO"])
        clean.append(r)
    rows = clean; urls = []
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows: by[r["SIDO"]][r["SGG"]].append(r)

    for r in rows:
        sd, sg = r["SIDO"], r["SGG"]; summ = summary(r)
        q = urllib.parse.quote(r["NAME"] + " " + r["ADDR"].split(",")[0].split("(")[0])
        trs = "".join(f'<tr data-day="{x["day"]}"><th>{x["day"][:1] if x["day"]!="공휴일" else "공휴일"}</th><td>{esc(nice(x["time"]) or "등록된 영업시간 없음")}</td></tr>' for x in r["HOURS"])
        others = [o for o in by[sd][sg] if o is not r]
        oh = ("<h2>같은 지역 다른 심야약국</h2><ul class='list'>" + "".join(card(o, "../") for o in others[:20]) + "</ul>") if others else ""
        body = f"""<h1>{esc(r['NAME'])}</h1>
<p class="lead">{esc(sd)} {esc(sg)}에 있는 약국으로, E-gen 심야약국 목록에 올라 있습니다.{(' 등록된 영업시간은 ' + esc(summ) + '입니다.') if summ else ''}</p>
<div class="status" data-hours="{hjson(r)}"></div>
<table class="info"><tr><th>주소</th><td>{esc(r['ADDR'])}</td></tr><tr><th>지번</th><td>{esc(r['JIBUN'])}</td></tr><tr><th>전화</th><td><a href="tel:{esc(r['TEL'])}">{esc(r['TEL'])}</a></td></tr></table>
<h2>영업시간</h2><table class="hours">{trs}</table>
<p class="small">'익일 01:00'은 다음 날 새벽 1시까지라는 뜻입니다. 법정공휴일에는 '공휴일' 시간이 적용됩니다. 출처: 중앙응급의료센터 E-gen ({TODAY} 기준)</p>
<p class="btns"><a class="btn" href="tel:{esc(r['TEL'])}">📞 전화하기</a><a class="btn" href="https://map.kakao.com/?q={q}" rel="nofollow">카카오맵</a><a class="btn" href="https://map.naver.com/p/search/{q}" rel="nofollow">네이버지도</a></p>
<h2>방문 전 확인하세요</h2><ul class="tips"><li>늦은 시간에는 재고가 적을 수 있으니 필요한 약이 있는지 전화로 먼저 물어보세요.</li>
<li>처방전이 있다면 약국에 해당 약이 있는지 확인하세요. 처방약은 조제 가능 여부가 약국마다 다릅니다.</li>
<li>숨쉬기 힘듦, 의식 저하, 심한 통증은 약국이 아니라 119나 응급실로 가야 합니다.</li></ul>{oh}"""
        ld = {"@context":"https://schema.org","@type":"Pharmacy","name":r["NAME"],"telephone":r["TEL"],
              "address":{"@type":"PostalAddress","streetAddress":r["ADDR"],"addressRegion":sd,"addressCountry":"KR"}}
        spec = []
        for x in r["HOURS"]:
            m = TIME_RE.match(x["time"] or "")
            if not m or x["day"] not in DOW: continue
            c = f"{int(m.group(3)):02d}:{m.group(4)}"
            if int(m.group(3)) >= 24: c = f"{int(m.group(3))-24:02d}:{m.group(4)}" if c != "24:00" else "23:59"
            spec.append({"@type":"OpeningHoursSpecification","dayOfWeek":"https://schema.org/"+DOW[x["day"]],"opens":f"{int(m.group(1)):02d}:{m.group(2)}","closes":c})
        if spec: ld["openingHoursSpecification"] = spec
        p = f"p/{r['ID']}.html"
        write(p, page(f"{r['NAME']} 영업시간·전화번호 | {SHORT[sd]} {sg} 심야약국", (f"{SHORT[sd]} {sg} {r['NAME']} 영업시간({summ}), 전화 {r['TEL']}, 주소.")[:155], p, body,
                      [("홈","../"),(sd,f"../{SLUG[sd]}/"),(sg,f"../{SLUG[sd]}/{re.sub(chr(32),'-',sg)}/"),(r["NAME"],None)], ld))
        urls.append(p)

    for sd, sgs in by.items():
        sl = SLUG[sd]
        for sg, lst in sgs.items():
            p = f"{sl}/{sg.replace(' ','-')}/"
            ns = sum(1 for r in lst if r["F"]["sun"]); nl = sum(1 for r in lst if r["F"]["late"])
            body = f"<h1>{esc(sd)} {esc(sg)} 심야약국 {len(lst)}곳</h1><p class='lead'>{esc(sg)}에서 밤늦게 문을 여는 약국 {len(lst)}곳입니다. 이 중 일요일에도 여는 곳 {ns}곳, 자정 넘어서까지 여는 곳 {nl}곳이 E-gen에 등록돼 있습니다.</p>" \
                   f"<label class='chk'><input type='checkbox' class='openfilter'> 지금 영업중만 보기</label><ul class='list'>{''.join(card(r,'../../') for r in lst)}</ul><p><a href='../'>{esc(sd)} 전체 보기</a></p>"
            write(p, page(f"{SHORT[sd]} {sg} 심야약국 {len(lst)}곳 · 밤늦게·휴일 여는 약국 영업시간", f"{sd} {sg} 심야약국 {len(lst)}곳 영업시간과 전화번호. 일요일·공휴일 영업, 지금 영업중 표시.", p, body,
                          [("홈","../../"),(sd,"../"),(sg,None)]))
            urls.append(p)
        tot = sum(len(v) for v in sgs.values())
        links = "".join(f"<li><a href='{s.replace(' ','-')}/'>{esc(s)} <span>{len(v)}곳</span></a></li>" for s, v in sorted(sgs.items()))
        body = f"<h1>{esc(sd)} 심야약국 {tot}곳</h1><p class='lead'>{esc(sd)}에서 밤늦게 여는 약국을 시·군·구별로 정리했습니다.</p><h2>시·군·구별</h2><ul class='grid'>{links}</ul>" \
               f"<h2>전체 목록</h2><label class='chk'><input type='checkbox' class='openfilter'> 지금 영업중만 보기</label><ul class='list'>{''.join(card(r,'../') for v in sgs.values() for r in v)}</ul>"
        write(f"{sl}/", page(f"{SHORT[sd]} 심야약국 {tot}곳 | 밤늦게·일요일 여는 약국", f"{sd} 심야약국 {tot}곳의 영업시간, 주소, 전화번호를 시·군·구별로 정리했습니다.", f"{sl}/", body, [("홈","../"),(sd,None)]))
        urls.append(f"{sl}/")

    grid = "".join(f"<li><a href='{SLUG[s]}/'>{SHORT[s]} <span>{sum(len(v) for v in by[s].values())}곳</span></a></li>" for s in ORDER if s in by)
    sd_json = [{"n":r["NAME"],"a":r["ADDR"],"c":r["ID"],"t":r["TEL"],"s":SHORT[r["SIDO"]]+" "+r["SGG"],"h":[{"day":x["day"],"time":x["time"]} for x in r["HOURS"]]} for r in rows]
    json.dump(sd_json, open(os.path.join(OUT,"search.json"),"w",encoding="utf-8"), ensure_ascii=False, separators=(",",":"))
    ns = sum(1 for r in rows if r["F"]["sun"]); nh = sum(1 for r in rows if r["F"]["hol"]); nl = sum(1 for r in rows if r["F"]["late"])
    body = f"""<h1>휴일·심야 약국 찾기</h1>
<p class="lead">밤늦게, 일요일·공휴일에 문을 여는 전국 약국 {len(rows)}곳의 요일별 영업시간과 전화번호입니다. 일요일 영업 {ns}곳, 공휴일 영업 {nh}곳, 자정 넘어 영업 {nl}곳.</p>
<div class="searchbox"><input id="q" type="search" placeholder="동네·약국 이름 (예: 수원 영통)" autocomplete="off" aria-label="약국 검색"></div>
<label class="chk"><input type="checkbox" id="openonly"> 지금 영업중만 보기</label>
<p id="msg" class="small" aria-live="polite"></p><ul id="res" class="list"></ul>
<h2>지역 선택</h2><ul class="grid">{grid}</ul>
<h2>심야약국 이용 팁</h2>
<ul class="tips"><li>'지금 영업중'은 등록된 영업시간과 현재 한국 시간을 비교한 표시입니다. 임시 휴업은 반영되지 않으니 전화로 확인하세요.</li>
<li>보건복지부·지자체가 지정하는 '공공심야약국'은 보통 밤 10시~새벽 1시까지 운영합니다. 이 목록에는 공공심야약국 외에 늦게까지 여는 일반 약국도 함께 들어 있습니다.</li>
<li>해열제·소화제·감기약 같은 일부 상비약은 24시간 편의점에서도 살 수 있습니다(안전상비의약품).</li>
<li>아이가 아파 진료가 필요하면 야간·휴일 소아과인 <a href="https://kimgemji.github.io/dalbit/">달빛어린이병원 찾기</a>를 이용하세요.</li></ul>"""
    write("", page(f"휴일·심야 약국 찾기 · 지금 영업중인 전국 심야약국 {len(rows)}곳", "밤늦게·일요일·공휴일에 문 여는 전국 심야약국 영업시간과 전화번호. 지역별, 지금 영업중인 약국 바로 찾기.", "", body,
                   jsonld={"@context":"https://schema.org","@type":"WebSite","name":SITE,"url":BASE_URL+"/"}))
    urls.insert(0, "")
    about = f"""<h1>사이트 소개</h1><p>중앙응급의료센터 응급의료포털 E-gen이 공개하는 심야약국 목록을 매일 받아 지역별로 정리한 <b>비공식 안내 페이지</b>입니다. 정부·약국과 관계가 없으며, 정보를 임의로 만들거나 고치지 않습니다.</p>
<ul class="tips"><li>출처: E-gen 약국 찾기 심야약국 목록 (www.e-gen.or.kr/egen/search_pharmacy.do)</li><li>수록: {len(rows)}곳</li><li>기준일: {TODAY} (E-gen 추출 {esc(meta.get('extracted',''))})</li></ul>
<p>실제 영업 여부는 보장하지 않습니다. 오류는 GitHub 저장소 github.com/kimgemji/yakguk 의 Issues로 알려 주세요.</p>"""
    write("about.html", page("사이트 소개 | "+SITE, "휴일·심야 약국 찾기 사이트 소개와 데이터 출처.", "about.html", about, [("홈","./"),("소개",None)])); urls.append("about.html")
    priv = """<h1>개인정보처리방침</h1><p>시행일: 2026-11-29</p><h2>1. 수집하는 개인정보</h2><p>회원가입·문의 양식이 없으며 개인정보를 직접 수집하지 않습니다.</p>
<h2>2. 호스팅과 접속기록</h2><p>사이트는 GitHub Pages(GitHub, Inc.)에서 제공되며, GitHub는 보안 목적으로 방문자 IP 주소 등 접속기록을 처리할 수 있습니다.</p>
<h2>3. 쿠키와 광고</h2><p>이 사이트는 Google AdSense 광고를 게재합니다(또는 게재를 준비 중입니다). Google을 포함한 제3자 공급업체는 쿠키를 사용해 이용자의 이 사이트 및 다른 사이트 방문 기록을 바탕으로 광고를 게재합니다. Google은 광고 쿠키를 사용해 이용자의 사이트 방문 기록을 바탕으로 Google과 파트너가 광고를 게재할 수 있도록 합니다. 이용자는 <a href="https://adssettings.google.com/" rel="nofollow">Google 광고 설정</a>에서 맞춤 광고를 해제하거나, <a href="https://www.aboutads.info/" rel="nofollow">www.aboutads.info</a>에서 제3자 공급업체의 맞춤 광고 쿠키를 해제할 수 있습니다. 자세한 내용은 <a href="https://policies.google.com/technologies/ads?hl=ko" rel="nofollow">Google 광고 정책</a>을 참고하세요. 이 사이트는 별도의 분석 도구를 사용하지 않습니다.</p>
<h2>4. 문의</h2><p>github.com/kimgemji/yakguk 의 Issues를 이용해 주세요.</p>"""
    write("privacy.html", page("개인정보처리방침 | "+SITE, "휴일·심야 약국 찾기 개인정보처리방침.", "privacy.html", priv, [("홈","./"),("개인정보처리방침",None)])); urls.append("privacy.html")
    nf = page("페이지를 찾을 수 없습니다 | "+SITE, "요청한 페이지가 없습니다.", "404.html", '<h1>페이지를 찾을 수 없습니다</h1><p><a class="btn" href="/yakguk/">처음으로</a></p>')
    write("404.html", nf.replace('href="./','href="/yakguk/').replace('src="./','src="/yakguk/').replace("<head>",'<head><meta name="robots" content="noindex">',1))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(f"<url><loc>{BASE_URL}/{urllib.parse.quote(u)}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls) + "\n</urlset>")
    write("googlee165a3e51b8ea7f9.html", "google-site-verification: googlee165a3e51b8ea7f9.html")
    print(f"{len(rows)} pharmacies, {len(urls)} pages")

if __name__ == "__main__": main()
