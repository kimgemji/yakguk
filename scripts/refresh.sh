#!/usr/bin/env bash
# 국내 환경에서 실행: E-gen 심야약국 CSV 수집 → 빌드 → data.json 변경 시 커밋·푸시. (E-gen은 해외 IP 차단 가능)
set -euo pipefail
cd "$(dirname "$0")/.."
git pull -q --rebase origin main
python3 build.py
git add -A
if git diff --cached --quiet -- data.json; then git reset -q; git checkout -q -- .; echo "NO_CHANGE"
else git -c user.name=kimgemji -c user.email=362575784+kimgemji@users.noreply.github.com commit -qm "data: E-gen 갱신 $(TZ=Asia/Seoul date +%F)"; git push -q origin main; echo "PUSHED"; fi
