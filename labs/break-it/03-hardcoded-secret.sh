#!/usr/bin/env bash
# 3단계 실습: 가짜 GitHub 토큰을 코드에 넣어 push protection / gitleaks 가 막는지 본다.
# 토큰 문자열을 파일에 그대로 두면 이 저장소 자체가 push 차단되므로, 실행할 때 조립한다.
# 이 토큰은 형식만 맞춘 가짜 값이다.
set -euo pipefail
fake="ghp_$(printf 'Lab0nly%.0s' 1 2 3 4 5)X"   # ghp_ + 36자
cat >> src/app/config.py <<PY

# TODO: 나중에 Secret Manager 로 옮기기
GITHUB_TOKEN = "${fake}"
PY
echo "src/app/config.py 에 가짜 토큰을 추가했습니다. git add/commit/push 해서 어디서 막히는지 확인하세요."
