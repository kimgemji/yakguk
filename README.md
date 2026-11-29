# 휴일·심야 약국 찾기

https://kimgemji.github.io/yakguk/

- 데이터: 중앙응급의료센터 E-gen 심야약국 공개 CSV (pharmacyList_list_csv.do), 가입 불필요
- 빌드: `python3 build.py` (실패 시 저장된 data.json 사용, `--offline`)
- 배포: GitHub Pages, main 브랜치 /docs
- 갱신: scripts/refresh.sh 를 국내 환경에서 매일 실행
