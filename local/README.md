# 로컬 대안 (7·8단계): kind + Kyverno + Falco

GCP 없이 "서명된 이미지만 실행된다"를 확인하는 경로입니다. Docker, kind, kubectl, helm 이 필요합니다.

| GCP 경로 | 로컬 대안 |
| --- | --- |
| Artifact Registry | GHCR (build-sign.yml 이 push) |
| Binary Authorization | Kyverno `verifyImages` (cosign keyless 서명 검증) |
| Cloud Run 보안 설정 | Pod Security Admission `restricted`, securityContext, NetworkPolicy |
| Security Command Center, SecOps | Falco 런타임 탐지 |

## 1. 클러스터와 Kyverno

```bash
kind create cluster --config local/kind-config.yaml
helm repo add kyverno https://kyverno.github.io/kyverno/ && helm repo update
helm install kyverno kyverno/kyverno -n kyverno --create-namespace --wait
```

## 2. 정책과 네임스페이스

`<OWNER>` 를 GitHub 사용자 이름(소문자)으로 바꿉니다.

```bash
OWNER=your-id
sed -i.bak "s/<OWNER>/${OWNER}/g" local/kyverno/verify-image-signature.yaml local/k8s/deployment.yaml
kubectl apply -f local/k8s/namespace.yaml
kubectl apply -f local/kyverno/verify-image-signature.yaml
kubectl apply -f local/k8s/networkpolicy.yaml
kubectl -n mst create secret generic mst-secrets --from-env-file=.env
```

GHCR 패키지가 private 이면 imagePullSecret 이 필요합니다. 실습은 패키지를 public 으로 바꾸는 편이 간단합니다.

## 3. 서명된 이미지 배포

```bash
DIGEST=$(docker buildx imagetools inspect ghcr.io/${OWNER}/mini-soc-ticket:main --format '{{json .Manifest.Digest}}' | tr -d '"')
sed -i.bak "s/sha256:<DIGEST>/${DIGEST}/" local/k8s/deployment.yaml
kubectl apply -f local/k8s/deployment.yaml
kubectl -n mst rollout status deploy/mst
curl -H "Authorization: Bearer dev-analyst" localhost:8080/tickets  # gitleaks:allow (.env.example 의 실습용 더미 토큰)
```

## 4. 막히는지 확인 (핵심)

```bash
# (a) 다른 레지스트리 이미지 → restrict-mst-image-registry 가 거부
kubectl -n mst run nginx --image=nginx:1.27

# (b) 서명 없는 같은 이름 이미지 → verify-mst-image-signature 가 거부
docker pull python:3.11-slim && docker tag python:3.11-slim ghcr.io/${OWNER}/mini-soc-ticket:unsigned
docker push ghcr.io/${OWNER}/mini-soc-ticket:unsigned
kubectl -n mst run unsigned --image=ghcr.io/${OWNER}/mini-soc-ticket:unsigned

# (c) root 로 실행하려는 Pod → Pod Security Admission 이 거부
kubectl -n mst run root --image=ghcr.io/${OWNER}/mini-soc-ticket@${DIGEST} \
  --overrides='{"spec":{"securityContext":{"runAsUser":0}}}'
```

## 5. Falco 런타임 탐지 (8단계)

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts && helm repo update
helm install falco falcosecurity/falco -n falco --create-namespace \
  --set driver.kind=modern_ebpf \
  --set-file 'customRules.mst-rules\.yaml=ops/falco/mst-rules.yaml' --wait

# distroless 라 셸이 없다. debug 컨테이너로 셸을 띄우면 Falco 가 경보를 낸다.
kubectl -n mst debug -it deploy/mst --image=busybox:1.37 --profile=restricted -- sh
kubectl -n falco logs -l app.kubernetes.io/name=falco | grep "mst 컨테이너"
```

생각해 볼 점: (c)처럼 정책이 막는 것과, debug 컨테이너처럼 정책을 비켜 가는 경로를 구분해 보세요. 예방 통제가 놓친 것을 탐지 통제가 잡는 구조입니다.

## 참고

- NetworkPolicy 는 클러스터 CNI 가 지원해야 실제로 적용됩니다.
- Kyverno 버전에 따라 `ClusterPolicy` 필드 이름이 바뀔 수 있습니다. 적용 오류가 나면 설치한 버전의 문서를 확인하세요.
